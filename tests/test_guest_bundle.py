import struct
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'tools'))
from syncscan.guest_bundle import HEADER, PROGRAM, bundle


def kernel():
    b = bytearray(4096 + 4)
    HEADER.pack_into(b, 0, b'\x7fELF\x01\x01\x01' + bytes(9), 2, 40, 1,
                     0x80000000, 52, 0, 0x5000200, 52, 32, 1, 0, 0, 0)
    PROGRAM.pack_into(b, 52, 1, 4096, 0x80000000, 0x80000000, 4, 8192, 7, 4096)
    b[-4:] = b'ARM!'
    return b


class GuestBundleTests(unittest.TestCase):
    def test_preserves_entry_flags_kernel_bss_and_exact_raw_payload(self):
        out = bundle(kernel(), [(0x82000000, b'raw reviewed bytes')])
        h = HEADER.unpack_from(out)
        self.assertEqual((h[4], h[7], h[10]), (0x80000000, 0x5000200, 2))
        for i, expected in enumerate((b'ARM!', b'raw reviewed bytes')):
            p = PROGRAM.unpack_from(out, 52 + i * 32)
            self.assertEqual(out[p[1]:p[1] + p[4]], expected)
            self.assertEqual((p[1] - p[2]) % p[7], 0)
        self.assertEqual(PROGRAM.unpack_from(out, 52)[5], 8192)
        self.assertEqual(PROGRAM.unpack_from(out, 84)[6], 4)

    def test_payload_range_overlap_and_count_refuse(self):
        cases = [[(0x80001000, b'x')], [(0x7fffffff, b'x')],
                 [(0x90000000, b'x')], [(0x82000000, b'xx'), (0x82000001, b'x')],
                 [(0x82000000, b'')], [(0x82000000, bytearray(b'x'))],
                 [(0x82000000 + i * 4096, b'x') for i in range(11)]]
        for payload in cases:
            with self.subTest(payload_count=len(payload)), self.assertRaises(ValueError):
                bundle(kernel(), payload)

    def test_malformed_kernel_refuses(self):
        for field, value in [(0, 0), (18, 3), (28, 0xffffff00), (42, 31),
                             (44, 0), (24, 0x80001000), (52, 3),
                             (68, 9000), (72, 2), (76, 8), (80, 3)]:
            b = kernel()
            fmt = '<H' if field in (18, 42, 44) else '<I'
            struct.pack_into(fmt, b, field, value)
            with self.subTest(field=field), self.assertRaises(ValueError):
                bundle(b, [])
        with self.assertRaises(ValueError):
            bundle(kernel(), [(0x82000000, bytes(32 * 1024 * 1024))])


if __name__ == '__main__':
    unittest.main()
