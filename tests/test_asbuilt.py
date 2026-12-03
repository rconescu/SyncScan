from pathlib import Path
import sys
import tempfile
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))
from syncscan.asbuilt import parse, compare

# Authored XML fixture, no real vehicle data; not a validated Ford checksum.
VIN = "1FTFW1ET0GFA00000"
XML = f'<AS_BUILT_DATA><VEHICLE><VIN>{VIN}</VIN><BCE_MODULE><DATA LABEL="7D0-01-01"><CODE>0000</CODE><CODE>0000</CODE><CODE>0000</CODE></DATA></BCE_MODULE></VEHICLE></AS_BUILT_DATA>'


class AsBuiltTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.file = Path(self.tmp.name) / "fixture.ab"
        self.file.write_text(XML)

    def tearDown(self):
        self.tmp.cleanup()

    def test_strict_subset(self):
        result = parse(self.file, VIN)
        self.assertEqual(result["blocks"]["7D0-01-01"], "000000000000")
        self.assertFalse(result["restoration_available"])

    def test_vin_mismatch(self):
        with self.assertRaisesRegex(ValueError, "VIN"):
            parse(self.file, "1FTFW1ET0GFA00001")

    def test_duplicate_blocks(self):
        self.file.write_text(XML.replace('</BCE_MODULE>', '<DATA LABEL="7D0-01-01"><CODE>0000</CODE></DATA></BCE_MODULE>'))
        with self.assertRaisesRegex(ValueError, "duplicate"):
            parse(self.file, VIN)

    def test_invalid_xml(self):
        self.file.write_text(XML[:-10])
        with self.assertRaises(ValueError):
            parse(self.file, VIN)

    def test_entity_rejected(self):
        self.file.write_text('<!DOCTYPE x [<!ENTITY a SYSTEM "file:///etc/passwd">]>' + XML)
        with self.assertRaises(ValueError):
            parse(self.file, VIN)

    def test_utf16_rejected(self):
        self.file.write_bytes(XML.encode("utf-16"))
        with self.assertRaises(ValueError):
            parse(self.file, VIN)

    def test_source_error_rejected(self):
        self.file.write_text(XML.replace('</VEHICLE>', '<ERROR><ERRORCODE>612</ERRORCODE></ERROR></VEHICLE>'))
        with self.assertRaises(ValueError):
            parse(self.file, VIN)

    def test_compare(self):
        second = self.file.with_name("changed.ab")
        second.write_text(XML.replace("<CODE>0000</CODE>", "<CODE>0001</CODE>", 1))
        result = compare(self.file, second, VIN, self.file.with_suffix(".json"))
        self.assertTrue(result["blocks"][0]["different"])
        self.assertFalse(result["restoration_available"])


if __name__ == "__main__":
    unittest.main()
