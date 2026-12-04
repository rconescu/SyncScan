"""Regression coverage for the observed GUI failures and strict first-pass gate."""
import json,os,signal,subprocess,sys,tempfile,time,unittest,uuid
from pathlib import Path
from unittest.mock import patch
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'tools'))
from syncscan.assurance import private_root
from syncscan.manager_package import payload
from syncscan.manager import Manager
from syncscan.manager_disks import guard,MacDisks,DiskError
from test_manager import FakeDisks
ROOT=Path(__file__).resolve().parents[1]

class CorrectiveTests(unittest.TestCase):
    def test_private_root_does_not_generate_its_own_attribute_refresh_loop(self):
        with tempfile.TemporaryDirectory() as t:
            p=Path(t)/'inbox';private_root(p)
            with patch.object(Path,'chmod',autospec=True) as chmod:
                for _ in range(4):private_root(p)
                chmod.assert_not_called()
            p.chmod(0o755);private_root(p);self.assertEqual(p.stat().st_mode&0o777,0o700)
    def test_fixed_usb_media_does_not_need_removable_flag(self):
        with tempfile.TemporaryDirectory() as t:
            d=FakeDisks(Path(t)).disk;d['removable']=False
            self.assertTrue(guard(d))
    def test_completed_privileged_format_cannot_trigger_a_second_erase(self):
        with tempfile.TemporaryDirectory() as t:
            root=Path(t).resolve();disks=FakeDisks(root/'usb',filesystem='unformatted');m=Manager(root/'manager',disks=disks)
            try:
                m.save_profile('Test vehicle','Synthetic Ford reference')
                plan=m.plan('disk99',m.profiles()[0]['id'],True)
                with self.assertRaises(DiskError):m.prepare(plan['id'],True,already_formatted=True,housekeeping_authorized=True)
                self.assertNotIn('format',disks.calls)
            finally:m.store.close()
    def test_restarted_serialized_worker_recovers_interrupted_preparation(self):
        import sqlite3
        with tempfile.TemporaryDirectory() as t:
            root=Path(t).resolve();m=Manager(root/'manager',disks=FakeDisks(root/'usb'));identity=str(uuid.uuid4())
            m.save_profile('Test vehicle','Synthetic Ford reference')
            with m.store.db:m.store.db.execute('INSERT INTO preparations VALUES(?,?,?,?,?,?,?,?)',(identity,m.profiles()[0]['id'],str(uuid.uuid4()),'disk99','fixture','preparing','fixture','{}'))
            m.store.close()
            p=subprocess.run([sys.executable,str(ROOT/'tools/manager_worker.py'),'--home',str(root/'manager')],input='{"action":"handoff"}',text=True,capture_output=True,timeout=10)
            self.assertTrue(json.loads(p.stdout)['ok'])
            d=sqlite3.connect(root/'manager/manager.sqlite3')
            try:self.assertEqual(d.execute('SELECT state FROM preparations WHERE id=?',(identity,)).fetchone()[0],'interrupted')
            finally:d.close()
    def test_disk_timeout_is_actionable_not_empty_json(self):
        with patch('subprocess.run',side_effect=subprocess.TimeoutExpired('diskutil',30)):
            with self.assertRaisesRegex(DiskError,'macOS did not finish'):MacDisks().run(['/usr/sbin/diskutil','info'])
    def test_qualification_uses_os_temp_root_without_shell_tmpdir(self):
        from syncscan.qualification_disks import private_temporary_root
        with patch('os.confstr',return_value='/tmp') as confstr:
            self.assertEqual(private_temporary_root(),Path('/tmp').resolve());confstr.assert_called_once_with(65537)
        # Linux reports an unsupported Darwin confstr constant as EINVAL,
        # rather than the ValueError emitted by some Python implementations.
        with patch('os.confstr',side_effect=OSError(22,'Invalid argument')):
            self.assertEqual(private_temporary_root(),Path(tempfile.gettempdir()).resolve())
    def test_owned_qualification_adapter_cannot_select_owner_home_or_physical_media(self):
        from syncscan.qualification_disks import QualificationDisks
        with tempfile.TemporaryDirectory() as t:
            with self.assertRaises(DiskError):QualificationDisks(t)
    def test_owned_worker_finishes_normally_while_parent_pipe_remains_open(self):
        with tempfile.TemporaryDirectory() as t:
            p=subprocess.Popen([sys.executable,str(ROOT/'tools/manager_worker.py'),'--home',t],stdin=subprocess.PIPE,stdout=subprocess.PIPE,stderr=subprocess.PIPE,env={**os.environ,'SYNCSCAN_OWNED_REQUEST':'1'})
            try:
                p.stdin.write(b'{"action":"handoff"}\n');p.stdin.flush();p.wait(timeout=5)
                self.assertEqual(p.returncode,0,p.stderr.read());self.assertTrue(json.loads(p.stdout.read())['ok'])
            finally:
                if p.poll() is None:p.kill();p.wait()
                p.stdin.close();p.stdout.close();p.stderr.close()
    def test_owner_request_pipe_stops_worker_blocked_on_coordinator(self):
        import fcntl
        with tempfile.TemporaryDirectory() as t:
            with (Path(t)/'operation.lock').open('a+') as lock:
                fcntl.flock(lock,fcntl.LOCK_EX)
                proc=subprocess.Popen([sys.executable,str(ROOT/'tools/manager_worker.py'),'--home',t],stdin=subprocess.PIPE,stdout=subprocess.PIPE,stderr=subprocess.PIPE,env={**os.environ,'SYNCSCAN_OWNED_REQUEST':'1'})
                try:
                    proc.stdin.write(b'{"action":"refresh"}\n');proc.stdin.flush();time.sleep(.1)
                    proc.stdin.close();proc.wait(timeout=5);self.assertNotEqual(proc.returncode,0)
                finally:
                    if proc.poll() is None:proc.kill();proc.wait()
                    proc.stdout.close();proc.stderr.close()
    def test_simulator_parent_death_pipe_stops_real_bundled_server(self):
        with tempfile.TemporaryDirectory() as t:
            proc=subprocess.Popen([sys.executable,str(ROOT/'tools/manager_worker.py'),'--home',t,'--simulator'],stdin=subprocess.PIPE,stdout=subprocess.PIPE,stderr=subprocess.PIPE,env={**os.environ,'SYNCSCAN_OWNED_SESSION':'1'})
            try:
                line=proc.stdout.readline();self.assertTrue(json.loads(line)['url'].startswith('http://127.0.0.1:'))
                proc.stdin.close();proc.wait(timeout=5);self.assertEqual(proc.returncode,0,proc.stderr.read())
            finally:
                if proc.poll() is None:proc.kill();proc.wait()
                proc.stdout.close();proc.stderr.close()

class PrerequisiteGateTests(unittest.TestCase):
    def run_gate(self,case):
        tmp=tempfile.TemporaryDirectory();self.addCleanup(tmp.cleanup);root=Path(tmp.name).resolve()
        usb=root/'USB/SyncMyMod';usb.mkdir(parents=True);bins=root/'bin';bins.mkdir()
        files,manifest=payload(str(uuid.uuid4()))
        for name,raw in files.items():
            p=usb.parent/name;p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes(raw)
        # Preserve regression qualification of the previous fail-closed gate.
        # 0.5.3 deliberately tests entry execution without invoking that gate.
        from syncscan.integrity import cksum
        legacy=(ROOT/'discovery/manager/SyncMyMod/autoinstall.sh').read_text()
        raw=files['SyncMyMod/prerequisites.sh']
        check='set -- $(cksum "$BASE/prerequisites.sh")\n[ "$1:$2" = "'+str(cksum(raw))+':'+str(len(raw))+'" ] || bootstrap_failure\n'
        (usb/'autoinstall.sh').write_text(legacy.replace('. "$BASE/prerequisites.sh"',check+'. "$BASE/prerequisites.sh"'))
        script=usb/'autoinstall.sh'
        script.write_text(script.read_text().replace('/fs/usb[0-9]/SyncMyMod)',f'"{usb}")').replace('PATH=/proc/boot:/bin:/usr/bin:/sbin:/usr/sbin:/fs/rwdata/dev',f'PATH="{bins}:/usr/bin:/bin"'))
        # Only observation fixtures vary. The production gate/policy is unchanged.
        for name,body in {'uname':f'echo {"Linux" if case=="stock" else "QNX"}', 'id':f'echo {501 if case=="privileges" else 0}',
                          'df':f'echo usb 65536 1000 {0 if case=="low-storage" else 16000} {usb.parent}',
                          'sync':'exit 0'}.items():
            p=bins/name;p.write_text('#!/bin/sh\n'+body+'\n');p.chmod(0o755)
        protected=root/'protected';protected.mkdir();sentinel=protected/'factory';sentinel.write_text('unchanged')
        if case=='corrupted-package':(usb/'prerequisites.sh').write_text('exit 0\n')
        if case=='usb-write-failure':(usb/'SyncScan-results').symlink_to(protected,target_is_directory=True)
        if case=='usb-removal':
            import shutil;shutil.rmtree(usb);return
        completed=subprocess.run(['sh',str(script)],capture_output=True,timeout=40)
        self.assertNotEqual(completed.returncode,0,(case,completed.stderr))
        self.assertEqual(sentinel.read_text(),'unchanged')
        self.assertFalse(any(root.glob('syncscan-*')))
        run=usb/'SyncScan-results/run-001'
        self.assertFalse((run/'COMPLETE.txt').exists());self.assertFalse((run/'completion.json').exists())
        if (run/'prerequisite.json').exists():
            receipt=json.loads((run/'prerequisite.json').read_text());self.assertFalse(receipt['comprehensive_collection_started']);self.assertFalse(receipt['persistent_changes']);self.assertEqual(receipt['vehicle_requests'],0)
            self.assertFalse(receipt['safe_removal_confirmed'])
            m=Manager(root/'manager',disks=FakeDisks(root/'other-usb'))
            try:
                q=m.quarantine(run,'Incomplete Manager discovery collection');self.assertEqual(q['state'],'needs-review')
                self.assertTrue(m.quarantine(run,'Incomplete Manager discovery collection')['duplicate']);self.assertEqual(m.store.rows('imports'),[])
                self.assertTrue((m.home/'prerequisite-review.json').exists())
            finally:m.store.close()
    def test_unknown_missing_contradictory_environments_never_start_collection(self):
        for case in ('stock','missing-installer','stopped-installer','missing-tools','unsupported-installer','privileges','unknown-qnx','unknown-version','low-storage','missing-notification','corrupted-package','usb-write-failure','usb-removal'):
            with self.subTest(case=case):self.run_gate(case)
    def test_malformed_prerequisite_document_is_archived_without_interpretation(self):
        with tempfile.TemporaryDirectory() as t:
            root=Path(t).resolve();run=root/'run';run.mkdir();(run/'prerequisite.json').write_text('[]')
            m=Manager(root/'manager',disks=FakeDisks(root/'usb'))
            try:
                self.assertEqual(m.quarantine(run,'Invalid prerequisite data')['state'],'needs-review')
                self.assertFalse((m.home/'prerequisite-review.json').exists())
            finally:m.store.close()
    def test_package_gate_has_no_runtime_bypass_or_modification_commands(self):
        files,m=payload(str(uuid.uuid4()));self.assertEqual(m['version'],'0.5.3');self.assertFalse(m['comprehensive_collection_enabled'])
        s=files['SyncMyMod/prerequisites.sh'].decode()
        for forbidden in ('rm ','reboot','mount -','slay ','CANShadow','curl ','wget ','ALLOW_','BYPASS_'):
            self.assertNotIn(forbidden,s)
        self.assertIn('exit 78',s);self.assertNotIn('. "$BASE/prerequisites.sh"',files['SyncMyMod/autoinstall.sh'].decode())
