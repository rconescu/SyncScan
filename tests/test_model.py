import copy
import json
from pathlib import Path
import sys
import tempfile
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))
from syncscan.model import Simulator


class ModelTests(unittest.TestCase):
    def setUp(self):
        self.s = Simulator()

    def prepare(self, **changes):
        self.s.backup()
        return self.s.prepare(changes)

    def test_core_decode(self):
        self.assertEqual(self.s.sensors()["rpm"], 780)
        self.s.step(3)
        self.assertEqual(self.s.sensors()["rpm"], 816)

    def test_all_scenarios_render(self):
        for name in self.s.state()["scenarios"]:
            self.s.set_scenario(name)
            self.assertEqual(self.s.state()["mode"], "SIMULATED")
            self.assertIs(self.s.state()["live_execution"], False)

    def test_backup_required(self):
        with self.assertRaisesRegex(ValueError, "backup"):
            self.s.prepare({"welcome_lighting": False})

    def test_explicit_authorization(self):
        p = self.prepare(welcome_lighting=False)
        with self.assertRaises(ValueError):
            self.s.commit(p["token"], False)
        self.assertTrue(self.s.config["welcome_lighting"])

    def test_verified_transaction_and_one_use_token(self):
        p = self.prepare(welcome_lighting=False)
        tx = self.s.commit(p["token"], True)
        self.assertEqual(tx["status"], "verified")
        self.assertFalse(self.s.config["welcome_lighting"])
        with self.assertRaises(ValueError):
            self.s.commit(p["token"], True)

    def test_fresh_backup_required_each_revision(self):
        p = self.prepare(welcome_lighting=False)
        self.s.commit(p["token"], True)
        with self.assertRaisesRegex(ValueError, "backup"):
            self.s.prepare({"welcome_lighting": True})

    def test_all_unsafe_scenarios_block(self):
        for scenario in ("driving", "low-voltage", "ignition-off", "disconnect", "timeout", "malformed"):
            with self.subTest(scenario=scenario):
                self.s = Simulator()
                p = self.prepare(welcome_lighting=False)
                self.s.set_scenario(scenario)
                with self.assertRaises(ValueError):
                    self.s.commit(p["token"], True)
                with self.assertRaises(ValueError):
                    self.s.prepare({"welcome_lighting": False})

    def test_changed_identity(self):
        p = self.prepare(welcome_lighting=False)
        self.s.profile = "different vehicle"
        with self.assertRaisesRegex(ValueError, "changed"):
            self.s.commit(p["token"], True)

    def test_ambiguous_write_requires_reconciliation(self):
        self.s.set_scenario("interrupted-write")
        p = self.prepare(welcome_lighting=False)
        self.assertEqual(self.s.commit(p["token"], True)["status"], "unknown")
        self.s.set_scenario("parked")
        self.s.backup()
        with self.assertRaisesRegex(ValueError, "reconciliation"):
            self.s.prepare({"welcome_lighting": True})
        self.assertEqual(self.s.reconcile()[0]["status"], "reconciled-applied")
        self.assertEqual(len(self.s.journal), 1)

    def test_readback_failure(self):
        self.s.set_scenario("readback-mismatch")
        p = self.prepare(welcome_lighting=False)
        self.assertEqual(self.s.commit(p["token"], True)["status"], "verification-failed")

    def test_invalid_features_and_ranges(self):
        for changes in ({}, {"raw_can": "000"}, {"courtesy_seconds": 100}, {"courtesy_seconds": True},
                        {"welcome_lighting": 1}, {"lock_feedback": "invalid"}):
            with self.assertRaises(ValueError):
                self.s.prepare(changes)

    def test_deterministic_replay(self):
        self.s.set_scenario("driving")
        self.s.step(10)
        self.s.set_scenario("timeout")
        self.s.step(2)
        recording = {"schema_version": 1, "kind": "sanitized-simulation-events", "events": copy.deepcopy(self.s.trace)}
        other = Simulator()
        other.replay(recording)
        self.assertEqual(self.s.state(), other.state())

    def test_replay_cannot_execute_commands(self):
        before = self.s.state()
        for action in ("commit", "uds", "service", "can", "shell"):
            with self.assertRaises(ValueError):
                self.s.replay({"schema_version": 1, "kind": "sanitized-simulation-events", "events": [{"event": action, "count": 1}]})
        self.assertEqual(before, self.s.state())

    def test_layout_editing_stationary_only(self):
        self.s.set_scenario("driving")
        with self.assertRaisesRegex(ValueError, "Park"):
            self.s.save_layouts([{"name": "Road", "pids": ["speed"]}])
        self.s.set_scenario("parked")
        self.s.save_layouts([{"name": "Road", "pids": ["speed"]}])
        self.assertEqual(self.s.layouts[0]["pids"], ["speed"])

    def test_bad_layouts(self):
        for value in ([], [{"name": "X", "pids": ["unvalidated"]}], [{"name": "X", "pids": ["rpm", "rpm"]}]):
            with self.assertRaises(ValueError):
                self.s.save_layouts(value)

    def test_restart_persists_state(self):
        with tempfile.TemporaryDirectory() as t:
            path = Path(t) / "state.json"
            s = Simulator(path)
            s.backup()
            p = s.prepare({"welcome_lighting": False})
            s.commit(p["token"], True)
            recovered = Simulator(path)
            self.assertEqual(recovered.config, s.config)
            self.assertEqual(recovered.journal, s.journal)
            self.assertEqual(recovered.pending, {})

    def test_preview_expiry(self):
        p = self.prepare(welcome_lighting=False)
        self.s.step(31)
        with self.assertRaises(ValueError):
            self.s.commit(p["token"], True)

    def test_profile_switch_invalidates_preview(self):
        p = self.prepare(welcome_lighting=False)
        self.s.set_profile("sim-explorer-2017")
        self.assertIn("Explorer", self.s.profile)
        with self.assertRaises(ValueError):
            self.s.commit(p["token"], True)

    def test_recording_bounded_and_reset(self):
        self.s.trace = [{"event": "step", "count": 1}] * 4096
        with self.assertRaisesRegex(ValueError, "full"):
            self.s.step()
        self.assertEqual(self.s.tick, 0)
        self.s.reset_recording()
        self.s.step()
        self.assertEqual(self.s.tick, 1)

    def test_prepare_invalidates_older_preview(self):
        p = self.prepare(welcome_lighting=False)
        self.s.prepare({"lock_feedback": "both"})
        with self.assertRaises(ValueError):
            self.s.commit(p["token"], True)


if __name__ == "__main__":
    unittest.main()
