"""Inert acquisition/cache failure qualification; networking stays on localhost."""
import base64
import copy
import hashlib
import gzip
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import io
import json
import os
from pathlib import Path
import socket
import stat
import struct
import subprocess
import sys
import tarfile
import tempfile
import threading
import time
import unittest
from unittest.mock import patch
import zipfile

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'tools'))
from syncscan.packages import PackageCache, Providers, inspect_archive, digest_file, verify_signature

BODY=b'inert package data\n'*512

def sha(data):return hashlib.sha256(data).hexdigest()
def catalog(url,body=BODY):
    return {'schema_version':1,'revision':'synthetic-test-v1','providers':[{'id':'test','hosts':['127.0.0.1'],'download_enabled':True}],
            'packages':[{'id':'payload','part_number':'TEST-PART','version':'1.0','provider':'test','kind':'fixture','url':url,'bytes':len(body),'sha256':sha(body),'license':'MIT','entitlement':'open-source','dependencies':[]}]}

class Handler(BaseHTTPRequestHandler):
    def log_message(self,*args):pass
    def do_GET(self):
        owner=self.server.owner;owner.requests.append((self.path,dict(self.headers)))
        mode=owner.mode
        if mode=='redirect':
            self.send_response(302);self.send_header('Location',owner.redirect);self.end_headers();return
        offset=int(self.headers.get('Range','bytes=0-')[6:-1]) if self.headers.get('Range') else 0
        data=owner.body[offset:];status=206 if self.headers.get('Range') else 200
        if mode=='ignore-range':offset=0;data=owner.body;status=200
        self.send_response(status)
        if status==206:self.send_header('Content-Range',f'bytes {offset if mode!="bad-range" else 0}-{len(owner.body)-1}/{len(owner.body)}')
        self.send_header('ETag','"new"' if mode=='changed-etag' else '"fixture"')
        if mode!='no-length':self.send_header('Content-Length',str(len(data)+(1 if mode=='bad-length' else 0)))
        if mode=='encoded':self.send_header('Content-Encoding','gzip')
        self.end_headers()
        if mode=='disconnect':data=data[:1024]
        if mode=='slow':time.sleep(.05)
        try:self.wfile.write(data);self.wfile.flush()
        except (BrokenPipeError,ConnectionResetError):pass

class PackageTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.server=ThreadingHTTPServer(('127.0.0.1',0),Handler);cls.server.daemon_threads=True
        cls.thread=threading.Thread(target=cls.server.serve_forever,daemon=True);cls.thread.start()
    @classmethod
    def tearDownClass(cls):cls.server.shutdown();cls.server.server_close();cls.thread.join()
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory();self.addCleanup(self.tmp.cleanup);self.root=Path(self.tmp.name).resolve()
        self.mode='normal';self.body=BODY;self.requests=[];self.server.owner=self
        self.url=f'http://127.0.0.1:{self.server.server_port}/payload'
        self.data=catalog(self.url);self.providers=Providers(self.data,testing=True)
        self.cache=PackageCache(self.root/'cache',self.providers,quota=1024*1024,reserve=0);self.addCleanup(self.cache.close)
    def partial(self,body=None,etag='"fixture"'):
        p=self.cache.root/'partial'/(sha(BODY)+'.part');p.write_bytes(BODY[:1024] if body is None else body)
        p.with_suffix('.json').write_text(json.dumps({'sha256':sha(BODY),'url':self.url,'etag':etag}));return p
    def test_acquire_integrity_progress_and_offline_reuse(self):
        seen=[];r=self.cache.acquire('payload','profile',lambda *a:seen.append(a))
        self.assertEqual(r['state'],'acquired-integrity-verified');self.assertFalse(r['executed']);self.assertFalse(r['issuer_signature_verified'])
        self.assertTrue(self.cache.verified(sha(BODY)));self.assertEqual(seen[-1],(len(BODY),len(BODY),'payload'))
        count=len(self.requests);self.assertEqual(self.cache.acquire('payload','profile')['state'],'offline-reused');self.assertEqual(len(self.requests),count)
        self.assertEqual(self.cache.inventory()['items'][0]['reference_count'],1)
        self.assertEqual(stat.S_IMODE(self.cache.path(sha(BODY)).stat().st_mode),0o444)
    def test_resume_valid_range_and_if_range(self):
        p=self.partial();self.cache.acquire('payload');self.assertFalse(p.exists())
        self.assertEqual(self.requests[0][1]['Range'],'bytes=1024-');self.assertEqual(self.requests[0][1]['If-Range'],'"fixture"')
    def test_server_ignoring_range_restarts_safely(self):
        self.partial();self.mode='ignore-range';self.cache.acquire('payload');self.assertTrue(self.cache.verified(sha(BODY)))
    def test_complete_partial_finalizes_without_request(self):
        self.partial(BODY);self.assertEqual(self.cache.acquire('payload')['state'],'resumed-complete-verified');self.assertEqual(self.requests,[])
    def test_complete_corrupt_partial_restarts(self):
        self.partial(b'x'*len(BODY));self.cache.acquire('payload');self.assertTrue(self.cache.verified(sha(BODY)))
    def test_bad_resume_range_or_revision_preserves_partial(self):
        for mode in ('bad-range','changed-etag'):
            with self.subTest(mode=mode):
                p=self.partial();self.mode=mode
                with self.assertRaises(ValueError):self.cache.acquire('payload')
                self.assertEqual(p.read_bytes(),BODY[:1024]);self.assertFalse(self.cache.verified(sha(BODY)))
    def test_partial_metadata_identity_cannot_change(self):
        p=self.partial();p.with_suffix('.json').write_text(json.dumps({'sha256':sha(BODY),'url':'https://elsewhere.invalid'}))
        with self.assertRaises(ValueError):self.cache.acquire('payload')
        self.assertEqual(self.requests,[])
    def test_disconnect_retains_resumable_prefix_then_recovers(self):
        self.mode='disconnect'
        with self.assertRaises(ValueError):self.cache.acquire('payload')
        self.assertEqual((self.cache.root/'partial'/(sha(BODY)+'.part')).read_bytes(),BODY[:1024])
        self.mode='normal';self.cache.acquire('payload');self.assertEqual(self.requests[-1][1]['Range'],'bytes=1024-')
    def test_corrupted_response_never_becomes_verified(self):
        self.body=b'x'*len(BODY)
        with self.assertRaisesRegex(ValueError,'SHA-256'):self.cache.acquire('payload')
        self.assertFalse(self.cache.verified(sha(BODY)));self.assertEqual(self.cache.inventory()['objects'],0)
    def test_bad_length_encoding_or_oversized_response(self):
        for mode in ('bad-length','encoded'):
            with self.subTest(mode=mode):
                self.mode=mode
                with self.assertRaises(ValueError):self.cache.acquire('payload')
        self.mode='no-length';self.body=BODY+b'x'
        with self.assertRaisesRegex(ValueError,'exceeded'):self.cache.acquire('payload')
    def test_missing_length_is_bounded_by_pinned_size(self):
        self.mode='no-length';self.cache.acquire('payload');self.assertTrue(self.cache.verified(sha(BODY)))
    def test_cross_origin_redirect_refused(self):
        self.mode='redirect';self.redirect='http://localhost:%s/payload'%self.server.server_port
        with self.assertRaisesRegex(ValueError,'redirect'):self.cache.acquire('payload')
        self.assertEqual(len(self.requests),1)
    def test_same_origin_redirect_works(self):
        # Redirect only the first URL, then allow the pinned digest to authenticate bytes.
        self.mode='redirect';self.redirect=self.url+'?redirected'
        original=Handler.do_GET
        def once(handler):
            if '?' in handler.path:self.mode='normal'
            return original(handler)
        with patch.object(Handler,'do_GET',once):self.cache.acquire('payload')
        self.assertEqual(len(self.requests),2)
    def test_invalid_duration_and_profile_rejected_before_network(self):
        for duration in (0,-1,float('nan'),float('inf'),1801,True):
            with self.subTest(duration=duration),self.assertRaises(ValueError):self.cache.acquire('payload',max_seconds=duration)
        with self.assertRaises(ValueError):self.cache.acquire('payload',profile='../profile')
        self.assertFalse(self.requests)
    def test_elapsed_duration_cancels_without_publishing(self):
        self.mode='slow'
        with self.assertRaises((OSError,TimeoutError)):self.cache.acquire('payload',max_seconds=.01)
        self.assertFalse(self.cache.verified(sha(BODY)))
    def test_invalid_partial_metadata_and_oversized_prefix_refused(self):
        p=self.partial()
        for metadata in ([],{'etag':'unsafe\nInjected: yes'}):
            p.with_suffix('.json').write_text(json.dumps(metadata))
            with self.assertRaises(ValueError):self.cache.acquire('payload')
        p.write_bytes(BODY+b'overflow')
        with self.assertRaises(ValueError):self.cache.acquire('payload')
        self.assertFalse(self.requests)
    def test_complete_partial_still_checks_secondary_digest(self):
        self.partial(BODY);self.providers.packages['payload']['md5']='0'*32
        with self.assertRaisesRegex(ValueError,'MD5'):self.cache.acquire('payload')
        self.assertFalse(self.cache.verified(sha(BODY)));self.assertFalse(self.requests)
    def test_md5_secondary_check(self):
        self.providers.packages['payload']['md5']='0'*32
        with self.assertRaisesRegex(ValueError,'MD5'):self.cache.acquire('payload')
        self.assertFalse(self.cache.verified(sha(BODY)))
    def test_quota_and_host_capacity_refused_before_network(self):
        self.cache.quota=len(BODY)
        self.assertFalse(self.cache.forecast([self.providers.packages['payload']])['allowed'])
        with self.assertRaises(ValueError):self.cache.acquire('payload')
        self.cache.quota=1024*1024
        disk=type('Disk',(),{'total':1024**3,'free':1})()
        with patch('syncscan.packages.shutil.disk_usage',return_value=disk),self.assertRaises(ValueError):self.cache.acquire('payload')
        self.assertFalse(self.requests)
    def test_symlink_hardlink_and_fifo_partial_protected(self):
        outside=self.root/'precious';outside.write_bytes(b'preserve')
        p=self.cache.root/'partial'/(sha(BODY)+'.part')
        for kind in ('symlink','hardlink','fifo'):
            with self.subTest(kind=kind):
                if kind=='symlink':p.symlink_to(outside)
                elif kind=='hardlink':os.link(outside,p)
                else:os.mkfifo(p)
                with self.assertRaises(ValueError):self.cache.acquire('payload')
                p.unlink();self.assertEqual(outside.read_bytes(),b'preserve')
    def test_corrupted_immutable_object_preserved_and_refused(self):
        self.cache.acquire('payload');p=self.cache.path(sha(BODY));p.chmod(0o600);p.write_bytes(b'x'*len(BODY))
        self.assertFalse(self.cache.verified(sha(BODY)))
        with self.assertRaisesRegex(ValueError,'immutable artifact corrupt'):self.cache.acquire('payload')
        self.assertEqual(p.read_bytes(),b'x'*len(BODY))
    def test_references_survive_gc_and_recovery_cannot_release(self):
        self.cache.acquire('payload','vehicle');self.cache.reference('checkpoint',sha(BODY),'recovery')
        self.cache.db.execute('UPDATE objects SET created=0');self.cache.db.commit()
        self.cache.release('vehicle','environment');self.assertEqual(self.cache.collect_garbage(older_than=3600)['removed'],[])
        with self.assertRaises(ValueError):self.cache.release('checkpoint','recovery')
        self.assertTrue(self.cache.verified(sha(BODY)))
    def test_unreferenced_gc_and_partial_aging_are_conservative(self):
        self.cache.acquire('payload','vehicle');self.cache.release('vehicle','environment')
        self.cache.db.execute('UPDATE objects SET created=0');self.cache.db.commit()
        partial=self.partial();meta=partial.with_suffix('.json');os.utime(partial,(0,0));os.utime(meta,(0,0))
        unknown=partial.parent/'owner-note.txt';unknown.write_text('preserve');os.utime(unknown,(0,0))
        result=self.cache.collect_garbage(older_than=3600)
        self.assertEqual(result['removed'],[sha(BODY)]);self.assertFalse(partial.exists());self.assertTrue(unknown.exists())
    def test_restart_automatically_retires_only_abandoned_partials(self):
        stale=self.partial();meta=stale.with_suffix('.json');os.utime(stale,(0,0));os.utime(meta,(0,0))
        recent=stale.parent/('b'*64+'.part');recent.write_bytes(b'resumable')
        other=PackageCache(self.cache.root,self.providers,reserve=0);self.addCleanup(other.close)
        self.assertEqual(len(other.partial_cleanup),2);self.assertTrue(recent.exists())
    def test_recent_metadata_protects_old_partial_from_cleanup(self):
        p=self.partial();os.utime(p,(0,0));self.cache.collect_garbage(older_than=3600);self.assertTrue(p.exists())
    def test_local_authorization_and_untrusted_provenance(self):
        source=self.root/'local.sh';source.write_bytes(b'#!/bin/sh\ntouch SHOULD-NEVER-EXECUTE\n')
        with self.assertRaises(ValueError):self.cache.import_local(source)
        result=self.cache.import_local(source,authorized=True)
        self.assertFalse(result['executed']);self.assertEqual(result['state'],'indexed-untrusted-local');self.assertFalse((self.root/'SHOULD-NEVER-EXECUTE').exists())
        item=self.cache.inventory()['items'][0];self.assertFalse(item['provenance']['trusted'])
        self.cache.quota=1
        self.assertTrue(self.cache.import_local(source,authorized=True)['offline_reused'])
    def test_local_symlink_and_staging_hardlink_refused(self):
        source=self.root/'local';source.write_bytes(BODY);link=self.root/'link';link.symlink_to(source)
        with self.assertRaises(ValueError):self.cache.import_local(link,authorized=True)
        stage=self.cache.root/'partial'/(sha(BODY)+'.part');os.link(source,stage)
        with self.assertRaises(ValueError):self.cache.import_local(source,authorized=True)
        self.assertEqual(source.read_bytes(),BODY)

class ProviderTests(unittest.TestCase):
    def setUp(self):self.data=catalog('http://127.0.0.1:8080/test')
    def test_nonrepository_catalog_and_http_without_testing_not_authorized(self):
        with self.assertRaises(ValueError):Providers(self.data)
        p=Providers(self.data,testing=True);p.testing=False
        with self.assertRaises(ValueError):p.authorize(p.packages['payload'])
    def test_disabled_entitlement_origins_and_changed_descriptor_refused(self):
        for change in ({'entitlement':'unverified'},{'kind':'firmware'},{'license':'proprietary'}, {'url':'file:///etc/passwd'}, {'url':'http://localhost/a'}, {'url':'https://127.0.0.1:8443/a'}, {'url':'http://user:pass@127.0.0.1/a'}, {'url':'http://127.0.0.1/a#fragment'}):
            with self.subTest(change=change):
                data=copy.deepcopy(self.data);data['packages'][0].update(change);p=Providers(data,testing=True)
                with self.assertRaises(ValueError):p.authorize(p.packages['payload'])
        p=Providers(self.data,testing=True);fake=copy.deepcopy(p.packages['payload']);fake['sha256']='0'*64
        with self.assertRaises(ValueError):p.authorize(fake)
    def test_catalog_is_copied_and_resolution_cannot_mutate_authority(self):
        p=Providers(self.data,testing=True);self.data['packages'][0]['url']='file:///etc/passwd'
        found=p.resolve('TEST-PART','1.0');found['package']['url']='file:///etc/passwd'
        self.assertEqual(p.packages['payload']['url'],'http://127.0.0.1:8080/test')
        self.assertEqual(p.resolve('TEST-PART','2.0')['state'],'version-unverified');self.assertEqual(p.resolve('UNKNOWN','1.0')['state'],'unavailable')
    def test_dependency_order_cycles_missing_and_duplicate_definitions(self):
        dep=copy.deepcopy(self.data['packages'][0]);dep['id']='dependency';self.data['packages'].append(dep);self.data['packages'][0]['dependencies']=['dependency']
        p=Providers(self.data,testing=True);self.assertEqual([x['id'] for x in p.plan(['payload','dependency'])],['dependency','payload'])
        p.packages['dependency']['dependencies']=['payload']
        with self.assertRaises(ValueError):p.plan(['payload'])
        p.packages['dependency']['dependencies']=['missing']
        with self.assertRaises(ValueError):p.plan(['payload'])
        self.data['packages'].append(dep)
        with self.assertRaises(ValueError):Providers(self.data,testing=True)
    def test_descriptor_and_request_bounds(self):
        for field,value in (('dependencies',[{}]),('sha256','xyz'),('bytes',-1),('bytes',True),('url','https://127.0.0.1/a\nInjected:yes'),('md5','x')):
            with self.subTest(field=field):
                data=copy.deepcopy(self.data);data['packages'][0][field]=value
                with self.assertRaises(ValueError):Providers(data,testing=True)
        p=Providers(self.data,testing=True)
        for request in (None,[{}],['../x'],['x']*129):
            with self.assertRaises(ValueError):p.plan(request)

class ArchiveTests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory();self.addCleanup(self.tmp.cleanup);self.root=Path(self.tmp.name).resolve()
    def zip(self,members):
        p=self.root/'package.zip'
        with zipfile.ZipFile(p,'w') as z:
            for name,raw in members:z.writestr(name,raw)
        return p
    def test_valid_zip_and_compressed_tar_are_metadata_only(self):
        p=self.zip([('dir/',b''),('dir/file.sh',b'exit 99')]);r=inspect_archive(p);self.assertEqual(r['entries'],2);self.assertFalse(r['issuer_authenticated']);self.assertFalse((self.root/'dir').exists())
        for mode in ('w','w:gz','w:bz2','w:xz'):
            with self.subTest(mode=mode):
                p=self.root/'pkg.tar'
                with tarfile.open(p,mode) as t:
                    entry=tarfile.TarInfo('file');entry.size=3;t.addfile(entry,io.BytesIO(b'abc'))
                self.assertEqual(inspect_archive(p)['expanded_bytes'],3)
    def test_archive_path_and_file_directory_conflicts(self):
        for names in (['../escape'],['/absolute'],['C:/escape'],['a\\b'],['a/./b'],['a//b'],['file','file/'],['a','a/b'],['a/b','a']):
            with self.subTest(names=names),self.assertRaises(ValueError):inspect_archive(self.zip([(n,b'content') for n in names]))
    def test_symlink_hardlink_fifo_and_expansion_limits(self):
        for kind in (tarfile.SYMTYPE,tarfile.LNKTYPE,tarfile.FIFOTYPE):
            p=self.root/'pkg.tar'
            with tarfile.open(p,'w') as t:
                item=tarfile.TarInfo('link');item.type=kind;item.linkname='target';t.addfile(item)
            with self.assertRaises(ValueError):inspect_archive(p)
        info=zipfile.ZipInfo('link');info.create_system=3;info.external_attr=(stat.S_IFLNK|0o777)<<16
        with self.assertRaises(ValueError):inspect_archive(self.zip([(info,b'target')]))
        with self.assertRaises(ValueError):inspect_archive(self.zip([('large',b'x'*1024)]),max_expanded=512)
    def test_huge_tar_metadata_rejected_before_allocation(self):
        p=self.root/'hostile.tar';header=tarfile.TarInfo('pax');header.type=tarfile.XHDTYPE;header.size=2**30
        p.write_bytes(header.tobuf()+b'\x00'*1024)
        with self.assertRaises((ValueError,tarfile.ReadError)):inspect_archive(p,max_expanded=1024)
    def test_compressed_pax_metadata_is_bounded_before_parsing(self):
        p=self.root/'hostile.tar.gz';header=tarfile.TarInfo('pax');header.type=tarfile.XHDTYPE;header.size=2**30
        with gzip.open(p,'wb') as stream:stream.write(header.tobuf()+b'\x00'*(5*1024**2))
        with self.assertRaisesRegex(ValueError,'budget'):inspect_archive(p,max_expanded=1024)
    def test_hash_and_archive_reject_symlink_and_special_file(self):
        real=self.zip([('file',b'inert')]);link=self.root/'link';link.symlink_to(real)
        with self.assertRaises(OSError):inspect_archive(link)
        fifo=self.root/'fifo';os.mkfifo(fifo)
        with self.assertRaises(ValueError):digest_file(fifo)

class SignatureTests(unittest.TestCase):
    def test_key_mismatch_and_malformed_signature_fail_before_external_verifier(self):
        with patch('syncscan.packages.subprocess.run') as run:
            with self.assertRaises(ValueError):verify_signature('/unused','YQ==',b'key','0'*64)
            with self.assertRaises(ValueError):verify_signature('/unused','not-base64',b'key',sha(b'key'))
            run.assert_not_called()
    def test_pinned_rsa_signature_valid_and_tampered_bytes_rejected(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp);key=root/'private';pub=root/'public';data=root/'data';sig=root/'signature';data.write_bytes(b'inert signed fixture')
            subprocess.run(['openssl','genpkey','-algorithm','RSA','-pkeyopt','rsa_keygen_bits:2048','-out',str(key)],check=True,capture_output=True)
            subprocess.run(['openssl','pkey','-in',str(key),'-pubout','-out',str(pub)],check=True,capture_output=True)
            subprocess.run(['openssl','dgst','-sha256','-sign',str(key),'-out',str(sig),str(data)],check=True,capture_output=True)
            public=pub.read_bytes();signature=base64.b64encode(sig.read_bytes()).decode()
            self.assertTrue(verify_signature(data,signature,public,sha(public)))
            data.write_bytes(b'tampered fixture')
            with self.assertRaises(ValueError):verify_signature(data,signature,public,sha(public))

if __name__=='__main__':unittest.main()
