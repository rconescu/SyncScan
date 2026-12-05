import copy
import ctypes as C
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import os
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))
from syncscan.application import Application
from syncscan.model import Simulator
from syncscan.package import ROOT
from generate_catalog import definitions, generate


class SharedApplicationTests(unittest.TestCase):
    def setUp(self):
        self.app = Application()
        self.addCleanup(self.app.close)

    def test_three_products_use_same_application_contract(self):
        args = ["--scenario", "driving", "--steps", "10", "--menu", "Gauges"]
        target = json.loads(subprocess.check_output([str(ROOT / "build/syncscan_app"), "--simulate", *args]))
        simulator = json.loads(subprocess.check_output([str(ROOT / "build/syncscan_simulator"), *args]))
        self.assertEqual(target, simulator)
        model = Simulator(); model.set_scenario("driving"); model.application.navigate(4); model.step(10)
        self.assertEqual(model.state()["production_application"], target)

    def test_physical_default_never_becomes_live_or_claims_identity(self):
        state = json.loads(subprocess.check_output([str(ROOT / "build/syncscan_app")]))
        self.assertFalse(state["simulated"]); self.assertFalse(state["live_execution"])
        self.assertFalse(state["hardware_validated"]); self.assertEqual(state["profile_id"], "unidentified")
        self.assertEqual(state["provider_exchanges"], 0); self.assertEqual(state["modules"], [])

    def test_fixture_scenarios_cannot_mutate_physical_mode(self):
        physical = Application(mode=2)
        self.addCleanup(physical.close)
        before = physical.snapshot()
        for scenario in range(14):
            with self.assertRaises(ValueError): physical.scenario(scenario)
        self.assertEqual(physical.snapshot(), before)
        result = subprocess.run([str(ROOT / "build/syncscan_app"), "--scenario", "parked"], capture_output=True)
        self.assertEqual(result.returncode, 77)

    def test_real_services_and_unknown_actions_are_not_executable(self):
        for identifier in ("battery-monitoring", "transmission-relearn", "shell"):
            with self.assertRaises(ValueError): self.app.service(identifier, True)
        result = subprocess.run([str(ROOT / "build/syncscan_app"), "--service", "virtual-indicator-check"], capture_output=True)
        self.assertEqual(result.returncode, 77)

    def test_virtual_hs_and_ms_can_have_actual_separate_exchanges(self):
        state = self.app.snapshot()
        self.assertGreater(state["virtual_bus_exchanges"][0], 0)
        self.assertGreater(state["virtual_bus_exchanges"][3], 0)
        self.assertEqual(state["sensors"]["voltage"], 13.8)
        exchanges = state["provider_exchanges"]
        self.app.scenario(4); self.app.step(10)
        self.assertEqual(self.app.snapshot()["provider_exchanges"], exchanges)

    def test_profile_specific_capabilities_change_without_engine_changes(self):
        self.app.select_profile("sim-lincoln-generic")
        state = self.app.snapshot()
        self.assertEqual(len(state["modules"]), 2); self.assertIsNone(state["sensors"]["coolant"])
        self.app.backup()
        with self.assertRaises(ValueError): self.app.prepare({"courtesy_seconds": 30}, True)
        model = Simulator(); model.set_profile("sim-lincoln-generic")
        self.assertEqual([d["id"] for d in model.state()["definitions"]], ["welcome_lighting"])

    def test_service_progress_and_failure_share_production_state(self):
        self.app.service("virtual-indicator-check", True)
        self.assertEqual(self.app.snapshot()["service"]["completed"], 0)
        self.app.step(2); self.assertEqual(self.app.snapshot()["service"]["completed"], 2)
        self.app.step(1); self.assertEqual(self.app.snapshot()["service"]["result"], 1)
        self.app.service("virtual-indicator-check", True); self.app.scenario(2); self.app.step(1)
        self.assertEqual(self.app.snapshot()["service"]["result"], -1)

    def test_recording_is_bounded_and_accepts_no_requests(self):
        for stamp in range(100): self.app.receive(3, 0x7e8, [0x41, 0x0d, 0], stamp)
        state = self.app.snapshot()
        self.assertEqual(state["recorded_samples"], 100); self.assertEqual(state["retained_samples"], 64)
        for payload in ([0x09, 0x02], [0x2e, 0, 0], [0x31, 0, 0], [0x41, 0x0c]):
            with self.assertRaises(ValueError): self.app.receive(0, 1, payload, 100)

    def test_transaction_authority_is_inside_native_core(self):
        with self.assertRaises(ValueError): self.app.prepare({"welcome_lighting": False}, True)
        self.app.backup(); token = self.app.prepare({"welcome_lighting": False}, True)
        self.app.commit(token, True); self.assertFalse(self.app.config()["welcome_lighting"])
        with self.assertRaises(ValueError): self.app.commit(token, True)

    def test_blocked_transaction_recovery_cannot_be_bypassed_by_profile_change(self):
        self.app.scenario(7); self.app.backup(); token = self.app.prepare({"welcome_lighting": False}, True)
        self.app.commit(token, True)
        with self.assertRaises(ValueError): self.app.select_profile("sim-explorer-2017")
        self.app.scenario(0); self.app.reconcile(); self.app.select_profile("sim-explorer-2017")

    def test_malformed_catalog_does_not_generate_native_sources(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary); (root / "data").mkdir()
            for name in ("knowledge.json", "application.json"):
                (root / "data" / name).write_bytes((ROOT / "data" / name).read_bytes())
            data = json.loads((root / "data/application.json").read_text())
            data["profile_capabilities"]["sim-f150-2016"]["modules"] = []
            (root / "data/application.json").write_text(json.dumps(data))
            with self.assertRaises(ValueError): generate(root / "catalog.c", root)
            self.assertFalse((root / "catalog.c").exists())

    def test_snapshot_capacity_and_menu_validation(self):
        self.app.navigate(4); self.assertEqual(self.app.snapshot()["menu"], "Gauges")
        with self.assertRaises(ValueError): self.app.navigate(6)
        buffer = C.create_string_buffer(2)
        self.assertEqual(self.app.lib.ss_app_snapshot(self.app.handle, buffer, 2), 0)

    def test_host_compiler_cannot_be_mislabeled_as_qnx(self):
        with tempfile.TemporaryDirectory() as temporary:
            result = subprocess.run(["cmake", "-S", str(ROOT), "-B", temporary, "-DCMAKE_TOOLCHAIN_FILE=" + str(ROOT / "cmake/qnx.cmake"), "-DSYNCSCAN_QNX_VARIANT=gcc_ntoarmv7le"], env={**os.environ, "CC": "/usr/bin/cc", "QNX_HOST": temporary, "QNX_TARGET": temporary}, capture_output=True, text=True, timeout=20)
            self.assertNotEqual(result.returncode, 0)
            self.assertIn("licensed qcc", result.stdout + result.stderr)


if __name__ == "__main__": unittest.main()
