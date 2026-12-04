"""Installed radio product must not silently select a synthetic runtime."""
import json
from pathlib import Path
import subprocess
import unittest
ROOT=Path(__file__).resolve().parents[1]
class RadioProductTests(unittest.TestCase):
    def test_native_shell_has_no_test_harness_or_browser_entry(self):
        source=(ROOT/'manager/Sources/SyncScanSimulator/App.swift').read_text()
        for old in ('import ManagerShared','WebKit','SimulatorView','EmulatorMode','Reference fixtures','QualificationCenter','NativeApplicationSession'):
            self.assertNotIn(old,source)
        self.assertIn('Unable to boot SYNC 3.',source)
        self.assertTrue((ROOT/'manager/Sources/SyncScanEngineeringHarness/App.swift').is_file())
    def test_native_entry_uses_actual_core_and_reports_unknown_radio(self):
        p=ROOT/'build/syncscan_radio_entry_check'
        if not p.is_file():self.skipTest('Host entry acceptance requires the normal CMake build')
        r=subprocess.run([p],check=True,capture_output=True,text=True,timeout=10)
        state=json.loads(r.stdout)
        self.assertEqual(state['engine'],'shared-C99')
        for key in ('hardware_validated','live_execution','simulated'):self.assertFalse(state[key])
        self.assertEqual(state['profile_id'],'unidentified')
        self.assertEqual(len(state['menus']),6)
        self.assertEqual(subprocess.run([p,'--unsupported'],timeout=10,capture_output=True).returncode,64)
