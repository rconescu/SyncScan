import hashlib
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'tools'))
from syncscan.manager import Manager
from syncscan.manager_disks import DiskError
from syncscan.integrity import cksum
from syncscan.recovery import rescue_payload
from test_manager import FakeDisks

class ManagerAssuranceTests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory();self.addCleanup(self.tmp.cleanup);self.root=Path(self.tmp.name).resolve()
        self.disks=FakeDisks(self.root/'USB');self.manager=Manager(self.root/'home',disks=self.disks)
        self.manager.save_profile('Test vehicle','Synthetic Ford reference')
        self.addCleanup(self.manager.store.close);self.profile=self.manager.profiles()[0]['id']
    def prepare(self):
        plan=self.manager.plan('disk99',self.profile,housekeeping_authorized=True,kind='rescue-audit')
        result=self.manager.prepare(plan['id'],housekeeping_authorized=True);self.assertTrue(result['ready']);self.disks.ejected=False
        return result
    def result(self):
        folder=self.disks.root/'SyncMyMod/Rescue-results';folder.mkdir()
        text=b'SyncScan Rescue: restoration unavailable; target compatibility and independent executor are not qualified.\n'
        (folder/'result.txt').write_bytes(text);(folder/'cksum.txt').write_text(f'{cksum(text)} {len(text)} /fs/usb0/SyncMyMod/Rescue-results/result.txt\n');return folder
    def test_explicit_housekeeping_required_at_backend(self):
        with self.assertRaises(DiskError):self.manager.plan('disk99',self.profile)
        plan=self.manager.plan('disk99',self.profile,housekeeping_authorized=True)
        with self.assertRaises(DiskError):self.manager.prepare(plan['id'])
        self.assertEqual(self.disks.calls,[])
    def test_rescue_preparation_verifies_ejects_and_imports_without_claiming_restore(self):
        result=self.prepare();self.assertEqual(result['package_kind'],'rescue-audit');self.assertIn('flush',self.disks.calls);self.assertIn('eject',self.disks.calls)
        folder=self.result()
        with self.assertRaises(DiskError):self.manager.protect_results(self.disks.snapshot('disk99'))
        imported=self.manager.auto_import();self.assertEqual(imported[0]['state'],'restoration-unavailable');self.assertFalse(imported[0]['hardware_validated'])
        self.assertTrue((folder/'result.txt').exists());self.manager.protect_results(self.disks.snapshot('disk99'))
        again=self.manager.auto_import();self.assertEqual(again[0]['id'],imported[0]['id']);self.assertEqual(len(self.manager.store.rows('reviews')),1)
    def test_unimported_second_rescue_session_is_protected(self):
        self.prepare();folder=self.result();self.manager.import_rescue(folder)
        # Identical result contents on another collection must not reuse its archive authority.
        manifest=folder.parent/'SyncScan-package.json';data=json.loads(manifest.read_text());import uuid
        data['collection_id']=str(uuid.uuid4());manifest.write_text(json.dumps(data))
        with self.assertRaises(DiskError):self.manager.protect_rescue(folder)
    def test_corrupt_rescue_result_never_promoted_or_erased(self):
        self.prepare();folder=self.result();(folder/'result.txt').write_text('restored')
        self.assertEqual(self.manager.auto_import()[0]['state'],'needs-review')
        with self.assertRaises(DiskError):self.manager.protect_results(self.disks.snapshot('disk99'))
    def test_archive_corruption_protects_original_recovery_results(self):
        self.prepare();folder=self.result();summary=self.manager.import_rescue(folder)
        (self.manager.home/'recovery-archives'/summary['id']/'result.txt').write_text('corrupt')
        with self.assertRaises(DiskError):self.manager.protect_rescue(folder)
    def test_rescue_symlink_path_is_rejected(self):
        self.prepare();folder=self.result();(folder/'result.txt').unlink();(folder/'result.txt').symlink_to(self.root/'private')
        with self.assertRaises((ValueError,OSError)):self.manager.import_rescue(folder)
    def test_native_report_never_substitutes_fixture_storage_for_imported_facts(self):
        report=self.manager.assurance_report();self.assertEqual(report['storage']['partitions'],[])
        self.assertIn('No qualified',report['audio']['status']);self.assertTrue(all(r['measured_recoverable_bytes'] is None for r in report['optimization']))
        plan=self.manager.rescue_plan(self.profile);self.assertFalse(plan['physical_restore_enabled']);self.assertTrue(Path(plan['package']).is_dir())
    def test_standalone_rescue_audit_is_idempotent_and_has_no_mutation_executor(self):
        self.prepare();base=self.disks.root/'SyncMyMod';script=base/'autoinstall.sh'
        bins=self.root/'bin';bins.mkdir();(bins/'uname').write_text('#!/bin/sh\necho QNX\n');(bins/'uname').chmod(0o755)
        script.write_text(script.read_text().replace('/fs/usb[0-9]/SyncMyMod)',f'"{base}")'))
        import os
        environment={**os.environ,'PATH':str(bins)+':/bin:/usr/bin'}
        subprocess.run(['sh',str(script)],env=environment,check=True,timeout=10)
        original=(base/'Rescue-results/result.txt').stat().st_mtime_ns
        subprocess.run(['sh',str(script)],env=environment,check=True,timeout=10)
        self.assertEqual((base/'Rescue-results/result.txt').stat().st_mtime_ns,original)
        self.assertEqual(self.manager.import_rescue(base/'Rescue-results')['state'],'restoration-unavailable')
