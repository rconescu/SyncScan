import copy
from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))
from syncscan.capture import replay
from syncscan.integrity import read_json
from syncscan.package import ROOT


class CaptureTests(unittest.TestCase):
    def setUp(self):
        self.recording = read_json(ROOT / "tests/fixtures/receive-capture.json")

    def test_deterministic_receive_replay(self):
        output = replay(self.recording)
        self.assertEqual(output, replay(self.recording))
        self.assertEqual([s["value"] for s in output["samples"]], [1726, 50, 50])
        self.assertEqual(output["vehicle_requests"], 0)
        self.assertFalse(output["hardware_validated"])

    def test_no_requests_vin_or_state_change_payloads(self):
        for payload in ("04", "0902", "490201", "2E123401", "31010001", "410C1A", "410C1AF800"):
            self.recording["frames"][0]["payload"] = payload
            with self.assertRaises(ValueError):
                replay(self.recording)

    def test_timestamp_order_and_invalid_metadata(self):
        for field, value in (("time_ms", -1), ("time_ms", True), ("source", -1), ("source", 0x20000000), ("network", "unqualified-wire")):
            recording = copy.deepcopy(self.recording)
            recording["frames"][0][field] = value
            with self.assertRaises(ValueError):
                replay(recording)
        self.recording["frames"][1]["time_ms"] = 500
        with self.assertRaises(ValueError):
            replay(self.recording)

    def test_event_limit(self):
        self.recording["frames"] = self.recording["frames"] * 4096
        with self.assertRaises(ValueError):
            replay(self.recording)


if __name__ == "__main__":
    unittest.main()
