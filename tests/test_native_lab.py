"""Host qualification of bounded Native Lab inputs; no VM or download required."""
import gzip
import io
import json
from pathlib import Path
import stat
import struct
import sys
import tarfile
import tempfile
import threading
import unittest
from unittest.mock import patch

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'tools'))
from syncscan.native_lab import NativeLab,PROFILE,QMP,Guest,safe_name,cpio_read,cpio_write,tar_entries,fat16


def newc(name,data=b'',*,mode=stat.S_IFREG|0o644,namesize=None,terminator=b'\0'):
    encoded=name.encode()+terminator
    fields=[1,mode,0,0,1,0,len(data),0,0,0,0,len(encoded) if namesize is None else namesize,0]
    raw=b'070701'+b''.join(f'{v:08x}'.encode() for v in fields)+encoded
    raw+=b'\0'*((-len(raw))%4);raw+=data;raw+=b'\0'*((-len(raw))%4)
    return raw


def archive(rows,compressed=True):
    stream=io.BytesIO()
    with tarfile.open(fileobj=stream,mode='w:') as writer:
        for name,data,kind,link in rows:
            info=tarfile.TarInfo(name);info.type=kind;info.mode=0o644;info.linkname=link
            info.size=len(data) if kind==tarfile.REGTYPE else 0
            writer.addfile(info,io.BytesIO(data) if kind==tarfile.REGTYPE else None)
    return gzip.compress(stream.getvalue(),mtime=0) if compressed else stream.getvalue()


class FakeSocket:
    def __init__(self,messages):self.reader=io.BytesIO(messages);self.sent=[];self.closed=False
    def settimeout(self,value):pass
    def connect(self,path):pass
    def makefile(self,mode):return self.reader
    def sendall(self,data):self.sent.append(json.loads(data))
    def close(self):self.closed=True


class FakeProcess:
    def __init__(self):self.stdin=io.BytesIO();self.stdout=io.BytesIO();self.returncode=None;self.pid=999999
    def poll(self):return self.returncode
    def terminate(self):self.returncode=-15
    def kill(self):self.returncode=-9
    def wait(self,timeout=None):return self.returncode


class NativeLabArchiveTests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory();self.addCleanup(self.tmp.cleanup)
        self.root=Path(self.tmp.name).resolve()

    def test_installed_graphics_build_uses_private_storage_not_signed_bundle(self):
        from syncscan import native_ui
        import hashlib
        bundle=self.root/'ReadOnly.app/Contents/Resources/engine'
        bundle.mkdir(parents=True);bundle.chmod(0o500)
        home=self.root/'private-home'
        manifest={'source':'fixture-sha'}
        def finish(home,destination,*,cross):
            self.assertTrue(destination.is_relative_to(home))
            self.assertFalse(destination.is_relative_to(bundle))
            self.assertTrue(cross.is_file())
            binary=destination/'syncscan_native';binary.write_bytes(b'not executable test data')
            report={'target':'ARM Linux reference','binary_sha256':hashlib.sha256(binary.read_bytes()).hexdigest(),'source_sha256':manifest}
            (destination/'native-build.json').write_text(json.dumps(report))
            return binary,report
        with patch.object(native_ui,'ROOT',bundle),patch.object(native_ui,'build',side_effect=finish),patch.object(native_ui,'source_inputs',return_value=manifest):
            binary,report=native_ui.arm_build(home,zig=self.root/'reviewed-compiler')
            self.assertEqual(native_ui.verified_arm_binary(home),(binary,report))
            self.assertEqual(list(bundle.iterdir()),[])
            binary.write_bytes(b'changed')
            with self.assertRaisesRegex(ValueError,'identity changed'):native_ui.verified_arm_binary(home)

    def test_safe_name_canonicalizes_only_reviewed_relative_paths(self):
        self.assertEqual(safe_name('./usr/bin/syncscan'),'usr/bin/syncscan')
        self.assertEqual(safe_name('usr/bin/'),'usr/bin')
        for name in ('','.','./'):self.assertIsNone(safe_name(name))
        for name in ('/etc/passwd','../file','a/../file','a/./file','a//file','a\\file',
                     'a\0file','a\nfile','a\rfile','a\tfile','x'*241,None,[]):
            with self.subTest(name=name),self.assertRaises(ValueError):safe_name(name)

    def test_cpio_round_trip_retains_guest_modes_and_payloads(self):
        entries={'usr':(stat.S_IFDIR|0o755,b'',0,0),
                 'usr/bin/app':(stat.S_IFREG|0o755,b'production fixture',0,0),
                 'usr/bin/link':(stat.S_IFLNK|0o777,b'app',0,0),
                 'dev/console':(stat.S_IFCHR|0o600,b'',5,1)}
        packed=cpio_write(entries)
        self.assertEqual(cpio_read(gzip.decompress(packed)),entries)
        self.assertEqual(cpio_write(entries),packed)

    def test_cpio_rejects_traversal_bad_name_terminator_and_duplicate_identity(self):
        trailer=newc('TRAILER!!!',mode=0)
        for name in ('../outside','/outside','a/../../outside','a\\outside','a\nprivate'):
            with self.subTest(name=name),self.assertRaises(ValueError):cpio_read(newc(name)+trailer)
        for raw in (newc('safe',terminator=b'X')+trailer,
                    newc('safe',b'one')+newc('safe',b'two')+trailer,
                    newc('safe',b'payload')[:-3],b'',b'not cpio'):
            with self.subTest(length=len(raw)),self.assertRaises(ValueError):cpio_read(raw)

    def test_cpio_header_bounds_reject_before_payload_read(self):
        trailer=newc('TRAILER!!!',mode=0)
        for name_size in (0,257,0xffffffff):
            with self.subTest(name_size=name_size),self.assertRaises(ValueError):cpio_read(newc('safe',namesize=name_size)+trailer)
        oversized=bytearray(newc('safe')+trailer);oversized[54:62]=f'{32*1024**2+1:08x}'.encode()
        with self.assertRaises(ValueError):cpio_read(bytes(oversized))
        with self.assertRaises(ValueError):cpio_write({'../outside':(stat.S_IFREG,b'x',0,0)})

    def test_tar_regular_files_and_directories_are_data_not_host_extraction(self):
        raw=archive([('usr',b'',tarfile.DIRTYPE,''),('usr/app',b'payload',tarfile.REGTYPE,''),
                     ('usr/alias',b'',tarfile.SYMTYPE,'app')])
        result=tar_entries(raw)
        self.assertEqual(result['usr/app'][1],b'payload')
        self.assertTrue(stat.S_ISLNK(result['usr/alias'][0]))
        self.assertEqual(list(self.root.iterdir()),[])

    def test_tar_rejects_unsafe_paths_duplicates_and_special_files(self):
        for name in ('../outside','/outside','a/../../outside','a\\outside','a\nprivate'):
            with self.subTest(name=name),self.assertRaises(ValueError):tar_entries(archive([(name,b'x',tarfile.REGTYPE,'')]))
        with self.assertRaises(ValueError):tar_entries(archive([('safe',b'a',tarfile.REGTYPE,''),('safe',b'b',tarfile.REGTYPE,'')]))
        for kind in (tarfile.CHRTYPE,tarfile.BLKTYPE,tarfile.FIFOTYPE):
            with self.subTest(kind=kind),self.assertRaises(ValueError):tar_entries(archive([('special',b'',kind,'')]))
        with self.assertRaises(ValueError):tar_entries(archive([('alias',b'',tarfile.LNKTYPE,'../outside')]))
        with self.assertRaises((ValueError,tarfile.TarError,EOFError)):tar_entries(b'not gzip')

    def test_fat16_has_fixed_capacity_label_and_two_matching_fats(self):
        image=self.root/'usb.raw';fat16(image,{'PACKAGE.TGZ':b'bounded payload','EMPTY.TXT':b''})
        self.assertEqual(image.stat().st_size,32*1024**2)
        with image.open('rb') as stream:
            boot=stream.read(512);self.assertEqual(boot[43:54],b'SYNCSCANLAB')
            self.assertEqual(boot[54:62],b'FAT16   ');self.assertEqual(boot[510:],b'\x55\xaa')
            self.assertEqual(struct.unpack_from('<H',boot,11)[0],512)
            self.assertEqual(struct.unpack_from('<I',boot,32)[0]*512,image.stat().st_size)
            first=stream.read(128*512);second=stream.read(128*512)
            self.assertEqual(first,second)
            root=stream.read(4096);self.assertEqual(root[:11],b'PACKAGE TGZ')
            self.assertEqual(struct.unpack_from('<I',root,28)[0],len(b'bounded payload'))

    def test_fat16_refuses_existing_or_symlink_target_without_damage(self):
        target=self.root/'existing';target.write_bytes(b'owner data')
        with self.assertRaises(ValueError):fat16(target,{'A.TXT':b'x'})
        alias=self.root/'alias';alias.symlink_to(target)
        with self.assertRaises(ValueError):fat16(alias,{'A.TXT':b'x'})
        dangling=self.root/'dangling';dangling.symlink_to(self.root/'not-created')
        with self.assertRaises(ValueError):fat16(dangling,{'A.TXT':b'x'})
        self.assertEqual(target.read_bytes(),b'owner data')
        folder=self.root/'actual';folder.mkdir();linked=self.root/'folder-link';linked.symlink_to(folder)
        with self.assertRaises(ValueError):fat16(linked/'new.raw',{'A.TXT':b'x'})
        self.assertFalse((folder/'new.raw').exists())

    def test_fat16_rejects_bad_names_file_count_and_actual_data_region_overflow(self):
        for name in ('../A.TXT','A/B.TXT','a.txt','TOOLONGXX.TXT','A.TOOLONG','A','A.TXT\0'):
            with self.subTest(name=name),self.assertRaises(ValueError):fat16(self.root/'invalid.raw',{name:b'x'})
            (self.root/'invalid.raw').unlink(missing_ok=True)
        with self.assertRaises(ValueError):fat16(self.root/'many.raw',{f'F{i}.TXT':b'x' for i in range(33)})
        # 265 metadata sectors leave only 32,635 whole 1KiB data clusters. This
        # boundary remains below the FAT16 cluster-count ceiling; using that
        # ceiling instead of the actual data region would extend the image.
        with self.assertRaises(ValueError):fat16(self.root/'overflow.raw',{'FULL.BIN':bytes(32636*1024)})
        if (self.root/'overflow.raw').exists():self.assertLessEqual((self.root/'overflow.raw').stat().st_size,32*1024**2)


class NativeLabControlTests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory();self.addCleanup(self.tmp.cleanup)
        self.root=Path(self.tmp.name).resolve();self.lab=NativeLab(self.root/'home');self.addCleanup(self.lab.close)

    def test_unknown_profile_and_resource_limits_fail_before_acquisition_or_vm(self):
        invalid=[('unknown',256,1),(None,256,1),(PROFILE,True,1),(PROFILE,256.0,1),
                 (PROFILE,0,1),(PROFILE,2048,1),(PROFILE,256,True),(PROFILE,256,0),(PROFILE,256,3),(PROFILE,256,1,False),(PROFILE,256,1,601)]
        with patch.object(self.lab,'_qualify',side_effect=AssertionError('must not start')) as execute,\
             patch.object(self.lab,'acquire',side_effect=AssertionError('must not download')) as acquire,\
             patch('syncscan.native_lab.Guest',side_effect=AssertionError('must not create VM')) as guest:
            for args in invalid:
                with self.subTest(args=args),self.assertRaises(ValueError):self.lab.qualify(*args)
            execute.assert_not_called();acquire.assert_not_called();guest.assert_not_called()

    def test_report_initial_state_does_not_promote_any_runtime_fidelity(self):
        report=self.lab.report()
        self.assertFalse(report['arm_guest_executed']);self.assertFalse(report['qnx_executed']);self.assertFalse(report['factory_sync_executed'])
        self.assertEqual(report['profiles'][0]['id'],PROFILE)
        self.assertFalse(report['profiles'][0]['apim_hardware_equivalent'])

    def test_edited_latest_report_cannot_promote_execution_or_qnx_fidelity(self):
        (self.lab.root/'latest.json').write_text(json.dumps({'schema_version':1,'kind':'native-reference-qualification',
            'id':'forged','profile':PROFILE,'status':'passed','arm_guest_executed':True,
            'qnx_executed':True,'factory_sync_executed':True,'physical_hardware':True,'deployment_ready':True}))
        report=self.lab.report()
        self.assertFalse(report['arm_guest_executed']);self.assertFalse(report['qnx_executed']);self.assertFalse(report['factory_sync_executed'])
        self.assertNotEqual(report['status'],'reference-execution-demonstrated')

    def test_signed_historical_source_does_not_qualify_changed_current_source(self):
        evidence={'status':'passed','arm_guest_executed':True,'source_sha256':{}}
        (self.lab.root/'latest.json').write_text(json.dumps({'report':evidence,'hmac':self.lab.sign(evidence)}))
        report=self.lab.report()
        self.assertFalse(report['arm_guest_executed'])
        self.assertEqual(report['evidence']['status'],'stale-source')

    def test_global_qualification_lock_serializes_different_manager_homes(self):
        other=NativeLab(self.root/'different-home');self.addCleanup(other.close)
        entered=threading.Event();release=threading.Event();failures=[]
        def first(*args):entered.set();release.wait(5);return {'status':'fixture-only'}
        def worker():
            try:self.lab.qualify()
            except BaseException as error:failures.append(error)
        with patch('syncscan.native_lab.tempfile.gettempdir',return_value=str(self.root)),patch.object(self.lab,'_qualify',side_effect=first),patch.object(other,'_qualify',return_value={'status':'must not run'}) as second:
            thread=threading.Thread(target=worker);thread.start()
            try:
                self.assertTrue(entered.wait(2))
                with self.assertRaises(ValueError):other.qualify()
                second.assert_not_called()
            finally:release.set();thread.join(3)
        self.assertFalse(thread.is_alive());self.assertEqual(failures,[])

    def qmp(self,responses):
        fake=FakeSocket(responses)
        with patch('syncscan.native_lab.socket.socket',return_value=fake):client=QMP(self.root/'fake-qmp')
        self.addCleanup(client.close);return client,fake

    def test_qmp_skips_bounded_events_and_surfaces_errors(self):
        greeting=b'{"QMP":{"version":{"qemu":{"major":10}}}}\n'
        client,fake=self.qmp(greeting+b'{"return":{}}\n'+b'{"event":"STOP"}\n'+b'{"return":{"status":"paused"}}\n'+b'{"error":{"class":"GenericError","desc":"refused"}}\n')
        self.assertEqual(client.command('query-status'),{'status':'paused'})
        with self.assertRaises(ValueError):client.command('unsupported-command')
        self.assertEqual([r['execute'] for r in fake.sent],['qmp_capabilities','query-status','unsupported-command'])

    def test_qmp_message_and_event_bounds(self):
        greeting=b'{"QMP":{"version":{"qemu":{"major":10}}}}\n'
        for tail in (b'',b'not json\n',b'x'*1048577+b'\n',b'{"event":"IGNORED"}\n'*65):
            with self.subTest(length=len(tail)):
                client,_=self.qmp(greeting+b'{"return":{}}\n'+tail)
                with self.assertRaises(ValueError):client.command('query-status')

    def test_guest_control_connection_failure_reaps_owned_process(self):
        process=FakeProcess();control=self.root/'control';control.touch()
        with patch('syncscan.native_lab.subprocess.Popen',return_value=process),\
             patch('syncscan.native_lab.QMP',side_effect=ValueError('injected control handshake failure')):
            with self.assertRaises(ValueError):Guest(['fixture-only-no-executable'],control)
        self.assertIsNotNone(process.poll(),'A failed constructor must not orphan its QEMU process')
        self.assertTrue(process.stdin.closed);self.assertTrue(process.stdout.closed)


if __name__=='__main__':unittest.main()
