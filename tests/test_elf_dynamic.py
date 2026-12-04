"""Authored, section-stripped ELF fixtures; no proprietary runtime in tests."""
from pathlib import Path
import struct
import sys
import tempfile
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'tools'))
from syncscan.elf_dynamic import dynamic_view, observed_symbols, linker_section_view, observed_relocations
from syncscan.compatibility_analysis import inspect_symbols


def fixture():
    b = bytearray(4096)
    b[:16] = b'\x7fELF\x01\x01\x01' + bytes(9)
    struct.pack_into('<HHIIIIIHHHHHH', b, 16, 3, 40, 1, 0x10700, 52, 0, 0x5000002, 52, 32, 3, 0, 0, 0)
    struct.pack_into('<IIIIIIII', b, 52, 1, 0, 0x10000, 0x10000, 2048, 2048, 5, 4096)
    struct.pack_into('<IIIIIIII', b, 84, 1, 2048, 0x11800, 0x11800, 2048, 2304, 6, 4096)
    tags = [(4, 0x10600), (5, 0x10400), (6, 0x10500), (10, 64), (11, 16), (0, 0)]
    struct.pack_into('<IIIIIIII', b, 116, 2, 2304, 0x11900, 0x11900, len(tags) * 8, len(tags) * 8, 6, 4)
    for n, pair in enumerate(tags): struct.pack_into('<II', b, 2304 + n * 8, *pair)
    strings = b'\0observed_function\0required_function\0weak_function\0'
    b[1024:1024 + len(strings)] = strings
    symbols = [(0, 0, 0, 0, 0, 0), (1, 0x10700, 4, 0x12, 0, 31),
               (strings.index(b'required'), 0, 0, 0x12, 0, 0),
               (strings.index(b'weak'), 0, 0, 0x22, 0, 0)]
    for n, s in enumerate(symbols): struct.pack_into('<IIIBBH', b, 1280 + n * 16, *s)
    struct.pack_into('<IIIIIII', b, 1536, 1, 4, 1, 0, 2, 3, 0)
    return b


class DynamicTests(unittest.TestCase):
    def inspect(self, raw):
        with tempfile.TemporaryDirectory() as t:
            p = Path(t) / 'authored.elf'; p.write_bytes(raw)
            return inspect_symbols(p)

    def test_stripped_real_load_tables_observed_without_section_numbers(self):
        r = self.inspect(fixture())
        self.assertEqual(r['exports'], ['observed_function'])
        self.assertEqual(r['imports'], ['required_function'])
        self.assertEqual(r['weak_imports'], ['weak_function'])
        self.assertEqual(r['symbols_observed'], 4)
        self.assertEqual(r['status'], 'observed-from-program-headers')
        self.assertFalse(r['executed']); self.assertFalse(r['runtime_qualified'])

    def test_linker_view_preserves_mapped_bytes_and_actual_symbols(self):
        raw = bytes(fixture()); derived = linker_section_view(raw)
        self.assertGreater(len(derived), len(raw))
        # Only the ELF section-table header fields change in the input prefix.
        restored = bytearray(derived[:len(raw)])
        restored[32:36] = raw[32:36]; restored[46:52] = raw[46:52]
        self.assertEqual(bytes(restored), raw)
        self.assertEqual(self.inspect(derived)['exports'], ['observed_function'])
        self.assertEqual(dynamic_view(derived)['raw_symbols'], dynamic_view(raw)['raw_symbols'])

    def test_malformed_tables_fail_closed(self):
        variants = []
        b = fixture(); struct.pack_into('<I', b, 2304 + 4, 0xfffffff0); variants.append(b)
        b = fixture(); struct.pack_into('<I', b, 1540, 250001); variants.append(b)
        b = fixture(); struct.pack_into('<I', b, 1544, 4); variants.append(b)
        b = fixture(); struct.pack_into('<I', b, 1280 + 16, 65); variants.append(b)
        b = fixture(); struct.pack_into('<I', b, 2304 + 4 * 8 + 4, 24); variants.append(b)
        b = fixture(); struct.pack_into('<II', b, 2304 + 5 * 8, 6, 0x10500); variants.append(b)
        b = fixture(); struct.pack_into('<I', b, 2304 + 3 * 8 + 4, 17 * 1024**2); variants.append(b)
        b = fixture(); struct.pack_into('<I', b, 52 + 16, len(b) + 1); variants.append(b)
        for n, b in enumerate(variants):
            with self.subTest(n=n), self.assertRaises(ValueError): dynamic_view(bytes(b))

    def test_ambiguous_segment_and_symbol_address_refused(self):
        b = fixture(); struct.pack_into('<I', b, 84 + 8, 0x10000)
        with self.assertRaises(ValueError): dynamic_view(bytes(b))
        b = fixture(); struct.pack_into('<I', b, 1280 + 16 + 4, 0x90000000)
        self.assertEqual(observed_symbols(dynamic_view(bytes(b)))['invalid_symbol_addresses'], 1)
        with self.assertRaises(ValueError): linker_section_view(bytes(b))

    def test_tls_view_requires_real_layout(self):
        b = fixture(); b[1280 + 16 + 12] = 0x16
        with self.assertRaises(ValueError): linker_section_view(bytes(b))

    def test_note_file_data_does_not_require_a_load_memory_allocation(self):
        b=fixture();struct.pack_into('<H',b,44,4)
        struct.pack_into('<IIIIIIII',b,148,4,3000,0,0,16,0,4,4)
        self.assertEqual(len(dynamic_view(bytes(b))['symbols']),4)

    def test_relocations_in_stripped_objects_and_legacy_loader_risk(self):
        b = fixture()
        tags = [(4, 0x10600), (5, 0x10400), (6, 0x10500), (10, 64), (11, 16),
                (17, 0x11b00), (18, 16), (19, 8), (0, 0)]
        struct.pack_into('<I', b, 116 + 16, len(tags)*8)
        for n, pair in enumerate(tags): struct.pack_into('<II', b, 2304+n*8, *pair)
        struct.pack_into('<IIII', b, 2816, 0x11c00, (2 << 8) | 22, 0x11c04, (1 << 8) | 3)
        result = observed_relocations(bytes(b))
        self.assertEqual(result['count'], 2)
        self.assertEqual(result['types'], {'22':1, '3':1})
        self.assertTrue(result['R_ARM_REL32_present'])
        self.assertFalse(result['loader_support_qualified'])
        for offset, value in ((2816, 0x90000000), (2820, 4 << 8 | 22),
                              (2304+6*8+4, 15), (2304+7*8+4, 12),
                              (2304+5*8+4, 0x90000000)):
            damaged = bytearray(b); struct.pack_into('<I', damaged, offset, value)
            with self.subTest(offset=offset), self.assertRaises(ValueError): observed_relocations(bytes(damaged))
        self.assertEqual(observed_relocations(bytes(fixture()))['count'], 0)

    def test_unsupported_architecture_and_input_bounds(self):
        for raw in (b'', bytes(60), bytes(fixture()).replace(b'\x7fELF\x01', b'\x7fELF\x02', 1)):
            with self.assertRaises(ValueError): dynamic_view(raw)


if __name__ == '__main__': unittest.main()
