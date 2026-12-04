import json
from pathlib import Path
import sys
import tempfile
import unittest

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'tools'))
from syncscan.apim_simulation import APIMSimulator
from syncscan.model import Simulator
from syncscan.manager_disks import MacDisks,DiskError
import test_ford_scan as ford_tests
from test_ford_recovery import returned_log


class SavedRadioContextTests(unittest.TestCase):
    setUp=ford_tests.FordScanTests.setUp
    def test_saved_context_drives_shared_storage_without_private_settings_or_live_authority(self):
        p=self.root/'returned.xml';p.write_bytes(returned_log())
        result=self.m.interrogator_import(p,self.profile)
        context=self.m.simulation_context(self.profile)
        self.assertNotIn('1FTFW1ET0GFA00000',json.dumps(context))
        self.assertNotIn('SIM-SERIAL-001',json.dumps(context))
        self.assertNotIn('02:00:00:00:00:01',json.dumps(context))
        self.assertNotIn('private_current_settings',context)
        for model in (APIMSimulator(target_context=context),Simulator(target_context=context)):
            try:
                state=model.step(1);storage=state['production_application']['storage_policy']
                self.assertEqual(storage['total'],2*1024**3)
                self.assertEqual(storage['available'],1024**3)
                self.assertTrue(storage['fixture_only']);self.assertFalse(state['live_execution'])
                self.assertEqual(state['assurance']['capacity_origin'],'saved Ford scan')
                model.assurance.scenario('low-rwdata')
                self.assertEqual(model.application.snapshot()['storage_policy']['available'],0)
                model.assurance.scenario('normal')
                self.assertEqual(model.application.snapshot()['storage_policy']['available'],1024**3)
            finally:model.close()
        path=(self.m.home/result['import']['report_path']).with_name('assessment.json')
        assessment=json.loads(path.read_text())
        self.assertNotIn('SIM-SERIAL-001',json.dumps(assessment))
        private=json.loads(path.with_name('private-identifiers.json').read_text())
        self.assertEqual(private['reported_fields']['F141'],'SIM-SERIAL-001')
        self.assertFalse(assessment['physical_deployment_allowed']);self.assertFalse(assessment['factory_settings_retrieved'])
        self.assertEqual(assessment['shared_mounts'],['/fs/sd/MAP'])

    def test_rebuilding_twin_uses_ford_data_and_keeps_second_vehicle_independent(self):
        p=self.root/'returned.xml';p.write_bytes(returned_log())
        result=self.m.interrogator_import(p,self.profile)
        twin=self.m.digital_twin_build(self.profile)
        self.assertEqual(twin['source_id'],result['import']['id'])
        self.assertEqual(twin['system']['reported_ram_bytes'],536870912)
        self.assertEqual(len(twin['facts']['partition_observations']),3)
        self.m.save_profile('Other','Different vehicle');second=self.m.profiles()[-1]['id']
        self.assertIsNone(self.m.simulation_context(second))
        other=self.m.digital_twin_build(second)
        self.assertEqual(other['facts']['partitions'],[]);self.assertEqual(other['facts']['packages'],[])

    def test_derived_assessment_recovers_without_the_usb(self):
        p=self.root/'returned.xml';p.write_bytes(returned_log());r=self.m.interrogator_import(p,self.profile)
        path=(self.m.home/r['import']['report_path']).with_name('assessment.json');path.unlink()
        self.disks.ejected=True;self.m.auto_import()
        self.assertTrue(path.is_file())
        self.assertTrue((self.m.home/'vehicles'/self.profile/'current-radio.json').is_file())


class NativeUSBEnumerationTests(unittest.TestCase):
    def test_native_whole_usb_inventory_does_not_depend_on_global_diskutil_rows(self):
        with tempfile.TemporaryDirectory() as folder:
            helper=Path(folder)/'inventory';helper.write_text('fixture')
            class NativeInventory(MacDisks):
                @property
                def inventory_helper(self):return helper
                def run(self,args,timeout=30):
                    if args==[str(helper),'list']:return b'{"devices":["disk90","disk91"]}'
                    raise AssertionError('No global diskutil inventory permitted')
            self.assertEqual(NativeInventory().external_devices(),['disk90','disk91'])
            class Invalid(NativeInventory):
                def run(self,args,timeout=30):return b'{"devices":["/dev/disk0"]}'
            with self.assertRaises(DiskError):Invalid().external_devices()
