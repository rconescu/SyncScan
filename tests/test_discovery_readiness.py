import copy
import hashlib
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'tools'))
from syncscan.discovery import ingest, validate_run, executable_header
from syncscan.manager import Manager
from syncscan.manager_package import payload
from syncscan.post_discovery import analyze
from test_manager import FakeDisks, fixture_v2
from test_discovery_storage import resign

PART = 'ABCD-14G381-AAA'

class DiscoveryReadinessTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.temporary = tempfile.TemporaryDirectory()
        cls.base = Path(cls.temporary.name)
        def reference_format(script):
            (cls.base/'Version.inf').write_text('Ford Part Number = '+PART+'\nVersion Number = SYNCGen3.0_3.4.21020_PRODUCT\nType = Application\nVIN=PRIVATE-NOT-COLLECTED\n')
            return script.replace('sleeper=$!', 'sleeper=$!; printf \'%s\\n\' "$sleeper" >> "$RAM/observed-sleeper-pids"').replace('deadline=$!', 'deadline=$!; printf \'%s\\n\' "$deadline" >> "$RAM/observed-sleeper-pids"')
        cls.fixture, cls.package, _ = fixture_v2(cls.base, inventory=True, transform=reference_format, shell='/bin/ksh' if Path('/bin/ksh').exists() else 'sh')
        cls.report = ingest(cls.fixture, cls.base/'report.json')
        cls.remaining=[]
        for pid in set((cls.base/'RAM/observed-sleeper-pids').read_text().splitlines()):
            try:os.kill(int(pid),0);cls.remaining.append(pid)
            except ProcessLookupError:pass
    @classmethod
    def tearDownClass(cls): cls.temporary.cleanup()
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory(); self.root = Path(self.tmp.name).resolve()
    def tearDown(self): self.tmp.cleanup()
    def test_reference_version_format_survives_strict_filter_and_drives_replication(self):
        f=self.report['replication_inputs']
        self.assertEqual(f['apim']['sync_version'], '3.4.21020')
        self.assertEqual(f['apim']['sync_package'], PART)
        self.assertIsNone(f['apim']['part_number'])
        self.assertNotIn('PRIVATE', (self.fixture/'probes/firmware.txt').read_text())
        self.assertEqual(f['packages'][0]['part_number'], PART)
        self.assertTrue({'boot_executables','homebrew_tools','graphics','integration'} <= set(self.report['interface_inventory']))
    def test_discovery_patch_preserves_all_storage_and_execution_bounds(self):
        files,m=payload(self.package['profile_id'])
        self.assertEqual(m['version'], '0.5.3')
        self.assertEqual(m['storage_policy']['max_seconds'],180)
        self.assertEqual(m['storage_policy']['max_output_bytes'],1048576)
        self.assertEqual(m['storage_policy']['internal_deletion_rules'],[])
        for path in ('/apps/usr/lib','/fs/mp/fordhmi/lib','/apps/usr/sbin'):
            self.assertIn(path,files['SyncMyMod/collector.sh'].decode())
    def test_korn_shell_timers_are_terminated_and_reaped_before_final_notice(self):
        pids=(self.base/'RAM/observed-sleeper-pids').read_text().splitlines()
        self.assertTrue(pids)
        self.assertEqual(self.remaining,[])
    def test_full_header_adds_observed_flags_without_claiming_qnx_abi(self):
        raw=bytearray(64);raw[:7]=b'\x7fELF\x01\x01\x01';raw[18:20]=(40).to_bytes(2,'little');raw[36:40]=(0x05000400).to_bytes(4,'little')
        r=executable_header(raw.hex().encode())
        self.assertEqual(r['arm_eabi_version'],5);self.assertEqual(r['header_bytes'],64)
        self.assertFalse(r['complete_abi_qualified'])
    def test_previous_inventory_envelope_still_imports(self):
        run=self.root/'run';shutil.copytree(self.fixture,run)
        p=run/'manifest.json';r=json.loads(p.read_text());r['package_version']='0.5.0';p.write_text(json.dumps(r));resign(run)
        self.assertEqual(validate_run(run)[1]['package_version'],'0.5.0')
    def test_bounded_appledouble_metadata_is_ignored_but_unknown_data_remains_rejected(self):
        run=self.root/'run';shutil.copytree(self.fixture,run)
        sidecar=run/'._manifest.json';sidecar.write_bytes(bytes.fromhex('0005160700020000')+b'\0'*18)
        self.assertEqual(validate_run(run)[1]['package_version'],'0.5.1')
        for raw in (b'NOT-MAC-METADATA',bytes.fromhex('0005160700020000')+b'X'*65536):
            sidecar.write_bytes(raw)
            with self.assertRaises(ValueError):validate_run(run)
        sidecar.unlink();(run/'._unknown').write_bytes(bytes.fromhex('0005160700020000')+b'\0'*18)
        with self.assertRaises(ValueError):validate_run(run)
    def test_post_import_plan_is_durable_and_has_no_execution_authority(self):
        profile=self.package['profile_id'];summary={'id':'a'*64,'profile':profile,'state':'partial'}
        a=analyze(self.root,summary,self.report)
        self.assertTrue((self.root/'vehicles'/profile/'current-environment.json').exists())
        self.assertEqual(a,analyze(self.root,summary,self.report))
        self.assertEqual(len(a['tasks']),7)
        self.assertFalse(a['live_transmit_enabled']);self.assertTrue(all(t['physical_execution_authorized'] is False for t in a['tasks']))
        self.assertIn('Exact APIM hardware part number',a['missing_evidence'])
    def test_exact_package_match_is_not_installed_content_or_execution_qualification(self):
        body=b'inert synthetic fixture';sha=hashlib.sha256(body).hexdigest()
        folder=self.root/'reports/packages';folder.mkdir(parents=True)
        blob=self.root/'package-cache/objects'/sha;blob.parent.mkdir(parents=True);blob.write_bytes(body)
        (folder/(sha+'.json')).write_text(json.dumps({'sha256':sha,'bytes':len(body),'analysis':{'part_number':PART,'version':'SYNCGen3.0_3.4.21020_PRODUCT'}}))
        a=analyze(self.root,{'id':'a'*64,'profile':None,'state':'partial'},self.report,[{'sha256':sha}])
        self.assertEqual(a['package_reconciliation'][0]['status'],'exact-identifier-and-version-reference')
        self.assertFalse(a['package_reconciliation'][0]['installed_content_hash_verified'])
        blob.unlink()
        a=analyze(self.root,{'id':'a'*64,'profile':None,'state':'partial'},self.report,[{'sha256':sha}])
        self.assertEqual(a['package_reconciliation'][0]['status'],'missing-local-reference')
    def test_reinserting_old_collection_cannot_regress_current_profile_or_handoff(self):
        m=Manager(self.root/'support', disks=FakeDisks(self.root/'USB'))
        try:
            m.save_profile('Test vehicle','Synthetic Ford reference')
            profile=m.profiles()[0]['id'];summaries=[]
            for n in ('a','b'):
                summary={'id':n*64,'profile':profile,'state':'partial','next_milestone':'old','report_path':'unused'}
                with m.store.db:m.store.db.execute('INSERT INTO imports VALUES(?,?,?,?,?,?)',(summary['id'],n,profile,'partial','fixture',json.dumps(summary)))
                m.handoff(summary,self.report);summaries.append(summary)
            m.handoff(summaries[0],self.report)
            self.assertEqual(json.loads((m.home/'development-handoff.json').read_text())['import']['id'],'b'*64)
            self.assertEqual(json.loads((m.home/'vehicles'/profile/'current-environment.json').read_text())['source_import'],'b'*64)
        finally:m.store.close()
    def test_popup_failure_falls_back_to_ram_installer_surface(self):
        for name,body in (('utserviceutility','exit 1'),('instutility','cp "'+str(self.root/'status')+'" "'+str(self.root/'shown')+'"')):
            p=self.root/name;p.write_text('#!/bin/sh\n'+body+'\n');p.chmod(0o755)
        source=(Path(__file__).resolve().parents[1]/'discovery/manager/SyncMyMod/finish.sh').read_text().replace('/fs/tmpfs/status',str(self.root/'status'))
        p=self.root/'finish.sh';p.write_text(source)
        subprocess.run(['sh',str(p),'999999999','999999998',str(self.root),'partial','instutility'],env={**os.environ,'PATH':str(self.root)+':/usr/bin:/bin'},check=True,timeout=5)
        self.assertIn('Safe to remove USB',(self.root/'shown').read_text())
    def test_real_write_error_never_produces_safe_removal_or_complete_receipt(self):
        run,_,ram=fixture_v2(self.root/'write-error',expected_code=1,transform=lambda s:s.replace("printf 'USB write verified",'mkdir "$OUT/usb-write-check.txt"\nprintf \'USB write verified'))
        self.assertFalse((run/'COMPLETE.txt').exists())
        self.assertNotIn('Safe to remove USB',(ram/'observed-notification.txt').read_text())
    def test_explicit_synthetic_complete_branch_is_not_physical_qualification(self):
        header='7f454c4601010100000000000000000002002800'
        def transform(s):
            return s.replace('probe storage_mounts mount', "probe storage_mounts printf '%s\\n' '/dev/fixture on /fs/rwdata type qnx6'").replace('outcome=partial','outcome=complete').replace('probe executable_abi od -An -t x1 -N64 /proc/boot/procnto',"probe executable_abi printf '%s\\n' '"+header+"'")
        run,_,ram=fixture_v2(self.root/'complete-branch',inventory=True,transform=transform)
        import csv
        rows=list(csv.DictReader((run/'index.tsv').read_text().splitlines(),delimiter='\t'))
        self.assertEqual([(r['name'],r['exit_code']) for r in rows if r['exit_code']!='0'],[])
        manifest=validate_run(run)[1]
        self.assertEqual(manifest['completion'],'complete');self.assertFalse(manifest['hardware_validated'])
        self.assertIn('SyncScan Discovery Complete\n',(ram/'observed-notification.txt').read_text())

if __name__=='__main__':unittest.main()
