"""APIM-only authored contracts use production C policies without virtual ECUs."""
import ctypes as C
import json
from pathlib import Path
import sys
import tempfile
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'tools'))
from syncscan.apim_simulation import APIMSimulator, SCENARIOS


class APIMOnlyTests(unittest.TestCase):
    def setUp(self):
        self.temporary = tempfile.TemporaryDirectory()
        self.addCleanup(self.temporary.cleanup)
        self.root = Path(self.temporary.name)
        self.sim = APIMSimulator(storage=self.root / 'radio', environment='homebrew')
        self.addCleanup(self.sim.close)

    def assert_no_vehicle_exchange(self, snapshot):
        app = snapshot['production_application']
        self.assertTrue(snapshot['apim_only'])
        self.assertFalse(app['external_ecus_simulated'])
        self.assertEqual(app['modules'], [])
        self.assertEqual(app['dtcs'], [])
        self.assertEqual(app['config_values'], [])
        self.assertEqual(app['provider_exchanges'], 0)
        self.assertEqual(app['virtual_bus_exchanges'], [0, 0, 0, 0])
        self.assertEqual(app['recorded_samples'], 0)
        self.assertEqual(app['configuration_mask'], 0)
        self.assertEqual(app['pid_mask'], 0)
        self.assertFalse(app['sensors']['available'])
        self.assertTrue(all(value is None for key, value in app['sensors'].items() if key not in ('available', 'reason')))
        self.assertFalse(snapshot['hardware_validated'])
        self.assertFalse(snapshot['live_execution'])

    def test_all_operating_scenarios_remain_ecu_free(self):
        for scenario in SCENARIOS:
            with self.subTest(scenario=scenario):
                self.sim.set_scenario(scenario)
                self.assert_no_vehicle_exchange(self.sim.step(3))
        self.assertIn('not QNX/factory/FMods execution', self.sim.state()['fidelity'])

    def test_stock_and_homebrew_are_permission_models(self):
        stock = APIMSimulator(environment='stock')
        self.addCleanup(stock.close)
        self.assertEqual(stock.state()['production_application']['environment'], 'stock-restrictions-model')
        with self.assertRaises(ValueError):
            stock.application.homebrew_permission()
        with self.assertRaises(ValueError):
            stock.assurance.execute('install')
        self.assertEqual(stock.application.ledger.records, [])
        self.sim.application.homebrew_permission()
        report = self.sim.assurance.execute('install')
        self.assertEqual(report['installation']['state'], 'completed')
        self.assertFalse(report['physical_execution'])
        self.assertEqual(self.sim.state()['production_application']['environment'], 'homebrew-enabled-model')
        self.assert_no_vehicle_exchange(self.sim.state())

    def test_backend_rejects_external_module_operations(self):
        app = self.sim.application
        for activity in ('configuration', 'active-diagnostics', 'routine'):
            with self.subTest(activity=activity), self.assertRaises(ValueError):
                app.require(activity)
        with self.assertRaises(ValueError):
            app.backup()
        with self.assertRaises(ValueError):
            app.service('virtual-indicator-check', True)
        with self.assertRaises(ValueError):
            app.receive(0, 0x7e8, b'\x41\x0c\x00\x00', 1)
        # Bypass Python's facade: the production C prepare entry point still refuses.
        values = (C.c_int * 16)(*[0] * 16)
        self.assertEqual(app.lib.ss_app_prepare(app.handle, 1, values, 16, 1), 0)
        self.assertEqual(app.ledger.records, [])
        self.assert_no_vehicle_exchange(self.sim.state())

    def test_facade_excludes_vehicle_and_replay_endpoints(self):
        for endpoint in ('backup', 'prepare', 'commit', 'reconcile', 'save_layouts', 'replay', 'simulate_service', 'set_profile', 'undo', 'save_audio_preset', 'apply_audio_preset'):
            with self.subTest(endpoint=endpoint), self.assertRaisesRegex(ValueError, 'excluded'):
                getattr(self.sim, endpoint)()

    def test_radio_installation_lockout_cannot_be_bypassed(self):
        for scenario in ('driving', 'low-voltage', 'ignition-off', 'disconnect', 'timeout', 'malformed', 'reverse', 'unknown-gear', 'stale-gear', 'contradictory-gear', 'factory-call'):
            with self.subTest(scenario=scenario):
                self.sim.set_scenario(scenario)
                with self.assertRaises(ValueError):
                    self.sim.application.homebrew_permission()
                with self.assertRaises(ValueError):
                    self.sim.assurance.execute('install')
                self.assertEqual(self.sim.application.ledger.records, [])
        self.sim.set_scenario('parked')
        self.assertEqual(self.sim.assurance.execute('install')['installation']['state'], 'completed')

    def test_each_mutation_rechecks_state_and_factory_priority(self):
        self.sim.assurance.execute('install')
        records = len(self.sim.application.ledger.records)
        self.sim.set_scenario('driving')
        with self.assertRaises(ValueError):
            self.sim.assurance.execute('restore')
        self.assertEqual(len(self.sim.application.ledger.records), records)
        reverse = self.sim.set_scenario('reverse')['production_application']['vehicle_state']
        self.assertEqual(reverse['surface'], 2)
        self.assertNotEqual(reverse['factory_priority'], 0)
        self.assertFalse(reverse['fresh_park'])
        call = self.sim.set_scenario('factory-call')['production_application']['vehicle_state']
        self.assertEqual(call['surface'], 2)
        self.sim.set_scenario('parked')
        self.sim.assurance.execute('restore')
        self.assertEqual(self.sim.application.ledger.records[-1]['state'], 'completed')

    def test_installation_failure_recovery_and_repeated_rescue(self):
        for fault in ('storage-exhaustion', 'interrupted-replacement', 'readback', 'reboot', 'startup', 'factory-interface', 'dependency', 'new-dtc'):
            with self.subTest(fault=fault):
                radio = APIMSimulator(storage=self.root / fault, environment='homebrew')
                try:
                    radio.assurance.execute('install')
                    original = json.loads(radio.assurance.deployment.active.read_text())
                    radio.assurance.scenario(fault)
                    failed = radio.assurance.execute('install')
                    self.assertEqual(failed['installation']['state'], 'indeterminate')
                    radio.assurance.execute('restore')
                    self.assertEqual(json.loads(radio.assurance.deployment.active.read_text()), original)
                    count = len(radio.application.ledger.records)
                    radio.assurance.execute('restore')
                    self.assertEqual(len(radio.application.ledger.records), count)
                    self.assert_no_vehicle_exchange(radio.state())
                finally:
                    radio.close()

    def test_partition_capacity_and_usb_loss_prevent_new_installation(self):
        for scenario in ('low-rwdata', 'full-images', 'extraction-full', 'usb-removed'):
            with self.subTest(scenario=scenario):
                self.sim.assurance.scenario(scenario)
                with self.assertRaises(ValueError):
                    self.sim.assurance.execute('install')
                self.assertFalse(self.sim.assurance.deployment.active.exists())
        self.sim.assurance.scenario('normal')
        self.assertEqual(self.sim.assurance.execute('install')['installation']['state'], 'completed')

    def test_cleanup_active_file_protection_and_interrupted_reconciliation(self):
        self.sim.assurance.scenario('active-log')
        with self.assertRaises(ValueError):
            self.sim.assurance.execute('cleanup')
        path = self.sim.assurance.files.root / 'syncscan-temp-fixture'
        self.assertTrue(path.exists())
        self.sim.assurance.scenario('interrupted-cleanup')
        with self.assertRaisesRegex(OSError, 'Injected interruption'):
            self.sim.assurance.execute('cleanup')
        self.assertEqual(self.sim.application.ledger.records[-1]['state'], 'indeterminate')
        self.sim.assurance.execute('restore')
        self.assertEqual(self.sim.application.ledger.records[-1]['state'], 'reconciled')
        self.assertFalse(any(row['state'] in ('executing', 'verifying', 'indeterminate', 'recovering') for row in self.sim.application.ledger.records))

    def test_warning_dismissal_has_no_ecu_side_effect(self):
        self.sim.set_scenario('driving')
        before = self.sim.state()['production_application']
        self.assertTrue(self.sim.application.warning(1))
        self.assertFalse(self.sim.application.warning(1))
        self.assertTrue(self.sim.application.dismiss_warning(1))
        after = self.sim.state()['production_application']
        self.assertEqual(before['config_values'], after['config_values'])
        self.assertEqual(before['provider_exchanges'], after['provider_exchanges'])
        self.assertEqual(before['service'], after['service'])
        self.assertEqual(after['warnings'][0]['dismissed'], True)

    def test_apim_audio_reconciliation_uses_scoped_readback_without_ecus(self):
        app = self.sim.application
        app.audio_hardware(3)
        app.audio_apply(app.snapshot()['audio']['frequencies'], [0] * 3, [1] * 3, 0)
        row = app.last_transaction
        row['state'] = 'indeterminate'
        app.ledger._write(app.ledger.records)
        self.sim.set_scenario('driving')
        with self.assertRaises(ValueError):
            app.reconcile()
        self.assertEqual(row['state'], 'indeterminate')
        self.sim.set_scenario('parked')
        app.reconcile()
        self.assertEqual(row['state'], 'reconciled')
        self.assertIn('packed_controls', row['verification']['reconciled_values'])
        self.assert_no_vehicle_exchange(self.sim.state())

    def test_direct_c_reconciliation_rechecks_motion_not_scenario_label(self):
        class Motion(C.Structure):
            _fields_ = [(name, C.c_int) for name in ('automatic', 'gear', 'integrity', 'ignition', 'engine', 'parking_brake', 'priority')] + [('speed', C.c_double)] + [(name, C.c_uint64) for name in ('observed_ms', 'now_ms', 'max_age_ms')]
        app = self.sim.application
        app.lib.ss_app_motion.argtypes = [C.c_void_p, C.POINTER(Motion)]
        app.lib.ss_app_motion.restype = C.c_int
        motion = Motion(1, 2, 1, 1, 1, 0, 0, 40, 0, 0, 1500)
        self.assertEqual(app.lib.ss_app_motion(app.handle, C.byref(motion)), 1)
        self.assertEqual(app.snapshot()['scenario'], 'parked')
        self.assertFalse(app.snapshot()['vehicle_state']['fresh_park'])
        self.assertNotEqual(app.lib.ss_app_reconcile(app.handle), 1)
        self.assert_no_vehicle_exchange(self.sim.state())

    def test_restart_retains_isolated_transaction_archive(self):
        self.sim.assurance.execute('install')
        expected = [row['id'] for row in self.sim.application.ledger.records]
        self.sim.close()
        resumed = APIMSimulator(storage=self.root / 'radio', environment='homebrew')
        self.addCleanup(resumed.close)
        self.assertEqual([row['id'] for row in resumed.application.ledger.records], expected)
        self.assert_no_vehicle_exchange(resumed.state())

    def test_invalid_scenarios_and_tick_counts_are_bounded(self):
        for value in ('new-scenario', '', None):
            with self.assertRaises(ValueError):
                self.sim.set_scenario(value)
        for value in (0, 121, -1, True, 1.5):
            with self.assertRaises(ValueError):
                self.sim.step(value)
        with self.assertRaises(ValueError):
            APIMSimulator(environment='unqualified-physical')
