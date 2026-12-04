import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'tools'))
from syncscan.qualification import QualificationCenter
from syncscan.manager import Manager

class QualificationTests(unittest.TestCase):
    def test_native_center_reports_gaps_without_starting_vm_or_network(self):
        with tempfile.TemporaryDirectory() as temp:
            center=QualificationCenter(Path(temp))
            try:
                with patch.object(center.lab,'qualify',side_effect=AssertionError('No VM on inspection')),patch('urllib.request.urlopen',side_effect=AssertionError('No network')):
                    report=center.report()
                self.assertFalse(report['deployment_ready']);self.assertFalse(report['physical_execution'])
                self.assertTrue(any(s['kind']=='QNX guest' and s['status']=='blocked' for s in report['stages']))
            finally:center.close()
    def test_worker_offline_categories_and_unknown_profile_rejected(self):
        worker=Path(__file__).resolve().parents[1]/'tools/manager_worker.py'
        with tempfile.TemporaryDirectory() as temp:
            manager=Manager(Path(temp));manager.save_profile('Test vehicle','Synthetic Ford reference');profile=manager.store.rows('profiles')[0]['id'];manager.store.close()
            for category in ('application','vehicle-profile','factory-asbuilt','knowledge','diagnostics','services','gauges','recovery'):
                run=subprocess.run([sys.executable,str(worker),'--home',temp],input=json.dumps({'action':'offline-plan','profile':profile,'category':category}),capture_output=True,text=True,timeout=15)
                self.assertEqual(run.returncode,0,run.stdout)
                value=json.loads(run.stdout)['result'];self.assertFalse(value['physical_execution']);self.assertFalse(value['deployment_ready'])
            run=subprocess.run([sys.executable,str(worker),'--home',temp],input=json.dumps({'action':'offline-plan','profile':'invalid','category':'application'}),capture_output=True,text=True,timeout=15)
            self.assertNotEqual(run.returncode,0)
    def test_production_build_cannot_enable_radio_internet_flag(self):
        import shutil
        cc=shutil.which('cc')
        if not cc:self.skipTest('No C compiler')
        root=Path(__file__).resolve().parents[1]
        with tempfile.TemporaryDirectory() as temp:
            output=Path(temp)/'boundary.o'
            run=subprocess.run([cc,'-std=c99','-DSYNCSCAN_RADIO_INTERNET=1','-I',str(root/'core/include'),'-x','c','-c','-o',str(output),'-'],input='#include "syncscan/runtime.h"\n',text=True,capture_output=True,timeout=15)
            self.assertNotEqual(run.returncode,0);self.assertIn('Radio internet requires',run.stderr)
