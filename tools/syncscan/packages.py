"""Authorized, inert package acquisition and shared content-addressed storage.

Trusted provider policy is repository-owned. Imported catalogs/URLs cannot grant
network, entitlement or execution rights. Downloaded bytes are never executed.
"""
from contextlib import contextmanager
import base64
import copy
import math
import fcntl
import hashlib
import json
import os
from pathlib import Path
import re
import shutil
import sqlite3
import stat
import subprocess
import tempfile
import time
import urllib.error
import urllib.parse
import urllib.request
import zipfile
import tarfile
import gzip
import bz2
import lzma

from .assurance import Policies, private_root, bounded_read
from .integrity import atomic_json, read_json, sync_directory
from .package import ROOT

HEX=re.compile(r'[a-f0-9]{64}')
ID=re.compile(r'[A-Za-z0-9_.-]{1,128}')
MAX_ARTIFACT=8*1024**3

def digest_file(path,algorithm='sha256'):
    h=hashlib.new(algorithm);fd=os.open(path,os.O_RDONLY|os.O_NOFOLLOW|os.O_NONBLOCK)
    with os.fdopen(fd,'rb') as f:
        info=os.fstat(f.fileno())
        if not stat.S_ISREG(info.st_mode) or info.st_size>MAX_ARTIFACT:raise ValueError('Invalid package file type/size')
        seen=0
        for block in iter(lambda:f.read(65536),b''):
            seen+=len(block)
            if seen>MAX_ARTIFACT:raise ValueError('Package grew beyond size bound')
            h.update(block)
        after=os.fstat(f.fileno())
        if seen!=info.st_size or (after.st_size,after.st_mtime_ns,after.st_ctime_ns)!=(info.st_size,info.st_mtime_ns,info.st_ctime_ns):raise ValueError('Package changed while hashing')
    return h.hexdigest()

class Providers:
    def __init__(self,catalog=None,*,testing=False):
        if catalog is not None and not testing:raise ValueError('Unreviewed provider catalogs cannot become authorization')
        self.data=copy.deepcopy(catalog) if catalog is not None else read_json(ROOT/'data/providers.json')
        if not isinstance(self.data,dict) or self.data.get('schema_version')!=1 or not isinstance(self.data.get('revision'),str):raise ValueError('Unsupported provider catalog')
        if not isinstance(self.data.get('providers'),list) or not 1<=len(self.data['providers'])<=128 or not isinstance(self.data.get('packages'),list) or len(self.data['packages'])>4096:raise ValueError('Invalid provider catalog bounds')
        for provider in self.data['providers']:
            if not isinstance(provider,dict) or not isinstance(provider.get('id'),str) or not ID.fullmatch(provider['id']) or not isinstance(provider.get('hosts'),list) or len(provider['hosts'])>64 or any(not isinstance(host,str) or not re.fullmatch(r'[a-z0-9.-]{1,253}',host) for host in provider['hosts']):raise ValueError('Invalid provider definition')
        if any(not isinstance(p,dict) or not isinstance(p.get('id'),str) for p in self.data['packages']):raise ValueError('Invalid package definition')
        self.providers={p['id']:p for p in self.data['providers']};self.packages={p['id']:p for p in self.data['packages']};self.testing=testing
        if len(self.providers)!=len(self.data['providers']) or len(self.packages)!=len(self.data['packages']) or len(self.packages)>4096:raise ValueError('Duplicate/excessive package catalog')
        for p in self.packages.values():
            if not {'id','version','sha256','bytes','provider','dependencies','url'}<=p.keys() or not isinstance(p['provider'],str):raise ValueError('Incomplete package descriptor')
            if not ID.fullmatch(p['id']) or not isinstance(p['version'],str) or len(p['version'])>128 or not isinstance(p['sha256'],str) or not HEX.fullmatch(p['sha256']) or type(p['bytes']) is not int or not 0<=p['bytes']<=MAX_ARTIFACT:raise ValueError('Invalid exact package descriptor')
            if p['provider'] not in self.providers or not isinstance(p['dependencies'],list) or len(p['dependencies'])>64 or any(not isinstance(d,str) or not ID.fullmatch(d) for d in p['dependencies']):raise ValueError('Invalid dependency/provider')
            if p.get('md5') is not None and (not isinstance(p['md5'],str) or not re.fullmatch(r'[a-f0-9]{32}',p['md5'])):raise ValueError('Invalid catalog MD5')
            if not isinstance(p.get('url'),str) or len(p['url'])>4096 or any(ord(c)<33 for c in p['url']):raise ValueError('Invalid package URL')
    def resolve(self,part_number,version=None):
        matches=[p for p in self.packages.values() if p.get('part_number')==part_number and part_number is not None]
        exact=[p for p in matches if version is not None and p['version']==version]
        if len(exact)==1:return {'state':'exact','package':copy.deepcopy(exact[0])}
        return {'state':'unavailable' if not matches else 'version-unverified','requested':{'part_number':part_number,'version':version},'candidates':[{'id':p['id'],'version':p['version']} for p in matches],'substitution_selected':False}
    def plan(self,ids):
        ordered=[];visiting=set();done=set()
        def visit(identifier):
            if identifier in visiting:raise ValueError('Package dependency cycle')
            if identifier in done:return
            if identifier not in self.packages:raise ValueError('Unverified dependency: '+str(identifier))
            if len(visiting)>=64:raise ValueError('Dependency depth exceeded')
            visiting.add(identifier)
            for dependency in self.packages[identifier]['dependencies']:visit(dependency)
            visiting.remove(identifier);done.add(identifier);ordered.append(self.packages[identifier])
        if not isinstance(ids,list) or len(ids)>128:raise ValueError('Package request bound exceeded')
        for identifier in ids:
            if not isinstance(identifier,str) or not ID.fullmatch(identifier):raise ValueError('Invalid package request')
            visit(identifier)
        return copy.deepcopy(ordered)
    def authorize(self,p):
        if not isinstance(p,dict) or p.get('id') not in self.packages or p!=self.packages[p['id']]:raise ValueError('Unreviewed exact package descriptor')
        provider=self.providers[p['provider']]
        permitted=(p.get('kind') in ('source','fixture') and p.get('license') in ('MIT','BSD-2-Clause','BSD-3-Clause','CC0-1.0','Zlib')) or (p['provider']=='alpine-reference' and p.get('kind')=='reference-guest' and p.get('license')=='Alpine-per-package-licenses') or (p['provider']=='zig-toolchain' and p.get('kind')=='cross-compiler' and p.get('license')=='Zig-MIT-and-components')
        if provider.get('download_enabled') is not True or not permitted or p.get('entitlement')!='open-source':
            raise ValueError('Provider/license/entitlement authorization unavailable')
        u=urllib.parse.urlsplit(p['url'])
        if u.username or u.password or u.fragment or u.hostname not in provider['hosts'] or ((u.scheme!='https' or u.port not in (None,443)) and not (self.testing and u.scheme=='http' and u.hostname=='127.0.0.1')):raise ValueError('Unapproved package origin')
        return provider

class OriginRedirect(urllib.request.HTTPRedirectHandler):
    def __init__(self,origin):self.origin=origin
    def redirect_request(self,req,fp,code,msg,headers,newurl):
        old,new=urllib.parse.urlsplit(self.origin),urllib.parse.urlsplit(newurl)
        if (new.scheme,new.hostname,new.port)!=(old.scheme,old.hostname,old.port) or new.username or new.password or new.fragment:raise ValueError('Cross-origin package redirect refused')
        return super().redirect_request(req,fp,code,msg,headers,newurl)

class PackageCache:
    def __init__(self,home,providers=None,*,quota=8*1024**3,reserve=64*1024**2):
        self.root=private_root(home);self.providers=providers or Providers();self.quota=quota;self.reserve=reserve
        if type(quota) is not int or not 4096<=quota<=128*1024**3 or type(reserve) is not int or reserve<0:raise ValueError('Invalid cache budget')
        for name in ('objects','partial','inspection','overlays'):private_root(self.root/name)
        if any((self.root/n).is_symlink() for n in ('index.sqlite3','index.sqlite3-wal','index.sqlite3-shm')):raise ValueError('Unsafe cache index')
        self.db=sqlite3.connect(self.root/'index.sqlite3',timeout=30);self.db.row_factory=sqlite3.Row
        self.db.executescript('PRAGMA journal_mode=WAL; PRAGMA synchronous=FULL; PRAGMA foreign_keys=ON; PRAGMA wal_autocheckpoint=64; PRAGMA journal_size_limit=1048576; CREATE TABLE IF NOT EXISTS objects(sha TEXT PRIMARY KEY,size INTEGER NOT NULL,created REAL NOT NULL,provenance TEXT NOT NULL); CREATE TABLE IF NOT EXISTS refs(profile TEXT NOT NULL,sha TEXT NOT NULL,purpose TEXT NOT NULL,PRIMARY KEY(profile,sha,purpose),FOREIGN KEY(sha) REFERENCES objects(sha));')
        with self.lock():self.partial_cleanup=self._cleanup_partials(30*86400)
    def close(self):self.db.close()
    @contextmanager
    def lock(self):
        fd=os.open(self.root/'cache.lock',os.O_CREAT|os.O_RDWR|os.O_NOFOLLOW,0o600)
        try:fcntl.flock(fd,fcntl.LOCK_EX);yield
        finally:fcntl.flock(fd,fcntl.LOCK_UN);os.close(fd)
    def path(self,sha):
        if not isinstance(sha,str) or not HEX.fullmatch(sha):raise ValueError('Invalid content identity')
        return self.root/'objects'/sha
    def verified(self,sha):
        path=self.path(sha);row=self.db.execute('SELECT size FROM objects WHERE sha=?',(sha,)).fetchone()
        return bool(row and path.exists() and not path.is_symlink() and path.stat().st_size==row['size'] and digest_file(path)==sha)
    def usage(self):
        total=0;files=0;seen=set()
        def scan(folder,depth=0):
            nonlocal total,files
            if depth>4:raise ValueError('Cache directory depth exceeded')
            with os.scandir(folder) as entries:
                for entry in entries:
                    files+=1
                    if files>16384 or entry.is_symlink():raise ValueError('Unsafe or excessive cache tree')
                    if entry.is_dir(follow_symlinks=False):scan(Path(entry.path),depth+1)
                    elif entry.is_file(follow_symlinks=False):
                        info=entry.stat(follow_symlinks=False);identity=(info.st_dev,info.st_ino)
                        if identity not in seen:total+=info.st_size;seen.add(identity)
                    else:raise ValueError('Special cache file rejected')
        for scope in ('objects','partial','inspection','overlays'):scan(self.root/scope)
        return total
    def forecast(self,packages):
        needed={p['sha256']:p['bytes'] for p in packages if not self.verified(p['sha256'])}
        remaining=0
        for sha,size in needed.items():
            partial=self.root/'partial'/(sha+'.part')
            held=partial.stat().st_size if partial.exists() and not partial.is_symlink() else 0
            remaining+=max(0,size-held)
        usage=self.usage();disk=shutil.disk_usage(self.root)
        metadata_budget=8192*len(needed)
        policy=Policies().storage({'total':disk.total,'available':disk.free,'minimum_free':self.reserve,'recovery_reserve':4*1024**2,'writable':1,'policy_qualified':1},{'installed':remaining+metadata_budget,'journal':1024**2})
        return {'used_bytes':usage,'additional_download_bytes':remaining,'unique_missing_objects':len(needed),'quota_bytes':self.quota,'metadata_reserve_bytes':metadata_budget,'allowed':usage+remaining+metadata_budget<=self.quota and policy['allowed'],'host_capacity':policy}
    def _reference(self,profile,sha,purpose='environment'):
        if not isinstance(profile,str) or not ID.fullmatch(profile) or purpose not in ('environment','recovery','build'):raise ValueError('Invalid package reference')
        if not self.verified(sha):raise ValueError('Referenced artifact missing or corrupt')
        with self.db:self.db.execute('INSERT OR IGNORE INTO refs VALUES(?,?,?)',(profile,sha,purpose))
    def reference(self,profile,sha,purpose='environment'):
        with self.lock():self._reference(profile,sha,purpose)
    def release(self,profile,purpose):
        if purpose not in ('environment','build'):raise ValueError('Recovery references require explicit checkpoint disposition')
        with self.lock(),self.db:self.db.execute('DELETE FROM refs WHERE profile=? AND purpose=?',(profile,purpose))
    def _publish(self,part,sha,size,provenance):
        if part.stat().st_size!=size or digest_file(part)!=sha:raise ValueError('Package SHA-256/size mismatch')
        target=self.path(sha)
        if target.exists():
            if target.is_symlink() or digest_file(target)!=sha:raise ValueError('Existing immutable artifact corrupt; preserve for review')
            part.unlink()
        else:os.replace(part,target);target.chmod(0o444);sync_directory(target.parent)
        with self.db:self.db.execute('INSERT OR IGNORE INTO objects VALUES(?,?,?,?)',(sha,size,time.time(),json.dumps(provenance,sort_keys=True)))
        return target
    def acquire(self,identifier,profile='research',progress=lambda *_:None,*,max_seconds=1800):
        if not isinstance(identifier,str) or identifier not in self.providers.packages:raise ValueError('Unknown exact package')
        if type(max_seconds) not in (int,float) or not math.isfinite(max_seconds) or not 0<max_seconds<=1800:raise ValueError('Invalid acquisition duration')
        if not isinstance(profile,str) or not ID.fullmatch(profile):raise ValueError('Invalid package reference')
        p=self.providers.packages[identifier];self.providers.authorize(p)
        with self.lock():
            if self.verified(p['sha256']):self._reference(profile,p['sha256']);return {'id':identifier,'sha256':p['sha256'],'state':'offline-reused','executed':False}
            if not self.forecast([p])['allowed']:raise ValueError('Package cache quota or peak storage budget refused')
            part=self.root/'partial'/(p['sha256']+'.part');metadata=part.with_suffix('.json')
            if part.is_symlink() or metadata.is_symlink():raise ValueError('Unsafe partial download')
            size=self._partial_size(part)
            if size>p['bytes']:raise ValueError('Partial exceeds declared artifact size')
            if size==p['bytes'] and part.exists():
                if digest_file(part)==p['sha256']:
                    if p.get('md5') and digest_file(part,'md5')!=p['md5']:raise ValueError('Catalog MD5 mismatch')
                    self._publish(part,p['sha256'],size,{'provider':p['provider'],'id':p['id'],'version':p['version'],'license':p['license'],'issuer_signature_verified':False})
                    metadata.unlink(missing_ok=True);self._reference(profile,p['sha256'])
                    return {'id':identifier,'sha256':p['sha256'],'state':'resumed-complete-verified','executed':False}
                part.unlink();metadata.unlink(missing_ok=True);size=0
            previous=bounded_read(metadata) if metadata.exists() else {}
            if not isinstance(previous,dict) or (previous.get('etag') is not None and (not isinstance(previous['etag'],str) or len(previous['etag'])>1024 or any(ord(c)<32 or ord(c)==127 for c in previous['etag']))):raise ValueError('Invalid partial metadata')
            if previous and (previous.get('sha256')!=p['sha256'] or previous.get('url')!=p['url']):raise ValueError('Partial identity changed')
            headers={'User-Agent':'SyncScan/0.5.0','Accept-Encoding':'identity'}
            if size:
                headers['Range']=f'bytes={size}-'
                if previous.get('etag'):headers['If-Range']=previous['etag']
            request=urllib.request.Request(p['url'],headers=headers)
            opener=urllib.request.build_opener(OriginRedirect(p['url']))
            started=time.monotonic()
            try:
                with opener.open(request,timeout=min(15,max_seconds)) as response:
                    if response.status==206:
                        content_range=response.headers.get('Content-Range','')
                        if content_range!=f"bytes {size}-{p['bytes']-1}/{p['bytes']}":raise ValueError('Invalid resume range')
                        if previous.get('etag') and response.headers.get('ETag')!=previous['etag']:raise ValueError('Resumed artifact revision changed')
                    elif response.status==200:size=0
                    else:raise ValueError('Unsupported package response')
                    if response.headers.get('Content-Encoding','identity').lower()!='identity':raise ValueError('Encoded package response refused')
                    length=response.headers.get('Content-Length')
                    if length is not None and (not length.isdecimal() or int(length)!=p['bytes']-size):raise ValueError('Unexpected content length')
                    atomic_json(metadata,{'sha256':p['sha256'],'url':p['url'],'etag':response.headers.get('ETag'),'started':time.time()})
                    fd=self._stage(part,append=bool(size))
                    with os.fdopen(fd,'ab' if size else 'wb') as stream:
                        while True:
                            if time.monotonic()-started>max_seconds:raise TimeoutError('Package acquisition duration exceeded')
                            block=response.read1(min(65536,p['bytes']-size+1))
                            if not block:break
                            if size+len(block)>p['bytes']:raise ValueError('Package exceeded declared size')
                            if shutil.disk_usage(self.root).free<self.reserve+len(block)+1048576:raise OSError('Host storage became unavailable')
                            stream.write(block);size+=len(block);progress(size,p['bytes'],p['id'])
                        stream.flush();os.fsync(stream.fileno())
                if p.get('md5') and digest_file(part,'md5')!=p['md5']:raise ValueError('Catalog MD5 mismatch')
                # Expected SHA is from reviewed pinned metadata, not proof of issuer signing.
                self._publish(part,p['sha256'],p['bytes'],{'provider':p['provider'],'id':p['id'],'version':p['version'],'license':p['license'],'url':p['url'],'catalog_revision':self.providers.data['revision'],'issuer_signature_verified':False})
                metadata.unlink(missing_ok=True);self._reference(profile,p['sha256'])
                return {'id':identifier,'sha256':p['sha256'],'state':'acquired-integrity-verified','executed':False,'issuer_signature_verified':False}
            except (OSError,ValueError,urllib.error.URLError):
                # Retain identity-bound partial for a safe explicit retry; never execute.
                raise
    def acquire_plan(self,ids,profile,progress=lambda *_:None):
        plan=self.providers.plan(ids)
        if not self.forecast(plan)['allowed']:raise ValueError('Dependency acquisition storage forecast refused')
        return [self.acquire(p['id'],profile,progress) for p in plan]
    def _partial_size(self,path):
        if not path.exists() and not path.is_symlink():return 0
        info=path.lstat()
        if not stat.S_ISREG(info.st_mode) or info.st_nlink!=1:raise ValueError('Unsafe package staging file')
        return info.st_size
    def _stage(self,path,*,append=False):
        fd=os.open(path,os.O_WRONLY|os.O_CREAT|os.O_NOFOLLOW|os.O_NONBLOCK|(os.O_APPEND if append else 0),0o600)
        try:
            info=os.fstat(fd)
            if not stat.S_ISREG(info.st_mode) or info.st_nlink!=1:raise ValueError('Unsafe package staging file')
            if not append:os.ftruncate(fd,0)
            return fd
        except BaseException:
            os.close(fd);raise
    def import_local(self,path,*,authorized=False):
        if authorized is not True:raise ValueError('Explicit Owner local-file authorization required')
        path=Path(path)
        if path.is_symlink() or not path.is_file():raise ValueError('Regular local package required')
        sha=digest_file(path);size=path.stat().st_size
        with self.lock():
            if self.verified(sha):return {'sha256':sha,'bytes':size,'state':'indexed-untrusted-local','offline_reused':True,'executed':False,'entitlement':'unverified; no redistribution or execution authorization'}
            # Local staging starts from zero; do not count a resumable network partial as reusable.
            staged=self.root/'partial'/(sha+'.part')
            staged_size=self._partial_size(staged)
            forecast=self.forecast([{'sha256':sha,'bytes':size}])
            if not forecast['allowed'] or forecast['used_bytes']-staged_size+size>self.quota:raise ValueError('Local package storage budget refused')
            part=self.root/'partial'/(sha+'.part')
            if part.is_symlink():raise ValueError('Unsafe package staging')
            targetfd=self._stage(part)
            try:fd=os.open(path,os.O_RDONLY|os.O_NOFOLLOW|os.O_NONBLOCK)
            except BaseException:
                os.close(targetfd);raise
            if not stat.S_ISREG(os.fstat(fd).st_mode):
                os.close(fd);os.close(targetfd);raise ValueError('Regular local package required')
            with os.fdopen(fd,'rb') as source,os.fdopen(targetfd,'wb') as target:
                remaining=size
                while remaining:
                    raw=source.read(min(65536,remaining))
                    if not raw:raise ValueError('Local package changed during import')
                    if shutil.disk_usage(self.root).free<self.reserve+len(raw)+1048576:raise OSError('Host storage became unavailable')
                    target.write(raw);remaining-=len(raw)
                if source.read(1):raise ValueError('Local package grew during import')
                target.flush();os.fsync(target.fileno())
            self._publish(part,sha,size,{'provider':'local','license':'unverified Owner-selected local use','original_name':path.name[:128],'trusted':False,'executed':False})
        return {'sha256':sha,'bytes':size,'state':'indexed-untrusted-local','executed':False,'entitlement':'unverified; no redistribution or execution authorization'}
    def inventory(self):
        rows=[dict(r) for r in self.db.execute('SELECT o.sha,o.size,count(r.profile) AS reference_count,o.provenance FROM objects o LEFT JOIN refs r ON r.sha=o.sha GROUP BY o.sha ORDER BY o.sha LIMIT 4096')]
        return {'used_bytes':self.usage(),'quota_bytes':self.quota,'objects':len(rows),'items':[{**r,'provenance':json.loads(r['provenance'])} for r in rows],'root':str(self.root),'execution_enabled':False}
    def _cleanup_partials(self,older_than):
        removed=[];now=time.time();groups={}
        for count,path in enumerate((self.root/'partial').iterdir(),1):
            if count>16384:raise ValueError('Excessive partial download entries')
            if path.is_symlink():raise ValueError('Unsafe partial')
            match=re.fullmatch(r'([a-f0-9]{64})\.(part|json)',path.name)
            if not match:continue # Never delete unrelated/unidentified user files.
            self._partial_size(path);groups.setdefault(match[1],[]).append(path)
        for sha,paths in groups.items():
            if self.db.execute('SELECT 1 FROM refs WHERE sha=?',(sha,)).fetchone():continue
            if all(now-p.stat().st_mtime>older_than for p in paths):
                for path in paths:path.unlink();removed.append(path.name)
        if removed:sync_directory(self.root/'partial')
        return removed
    def collect_garbage(self,*,older_than=86400):
        if type(older_than) not in (int,float) or not math.isfinite(older_than) or older_than<3600:raise ValueError('Minimum cache retention is one hour')
        removed=[]
        with self.lock():
            for row in self.db.execute('SELECT sha FROM objects WHERE created<? AND sha NOT IN (SELECT sha FROM refs)',(time.time()-older_than,)).fetchall():
                path=self.path(row['sha'])
                if path.is_symlink():raise ValueError('Unsafe cache entry')
                if path.exists():path.unlink()
                with self.db:self.db.execute('DELETE FROM objects WHERE sha=? AND sha NOT IN (SELECT sha FROM refs)',(row['sha'],))
                removed.append(row['sha'])
            partials=self._cleanup_partials(older_than)
            sync_directory(self.root/'objects')
        return {'removed':removed,'partial_files_removed':partials,'required_objects_preserved':True}


def verify_signature(path,signature,public_key,expected_key_sha):
    """Optional RSA/SHA-256 verification against separately pinned public key.
    No key is accepted from a downloaded package itself. Default trust store empty.
    """
    if not isinstance(public_key,bytes) or not isinstance(signature,str) or len(signature)>2048 or not isinstance(expected_key_sha,str) or not HEX.fullmatch(expected_key_sha) or len(public_key)>16384 or hashlib.sha256(public_key).hexdigest()!=expected_key_sha:raise ValueError('Untrusted signing key')
    raw=base64.b64decode(signature,validate=True)
    if not raw or len(raw)>1024:raise ValueError('Signature size exceeded')
    digest_file(path) # Reject symlink/special/oversized inputs before invoking a verifier.
    with tempfile.TemporaryDirectory(prefix='syncscan-signature-') as tmp:
        key,sig=Path(tmp)/'public.pem',Path(tmp)/'signature';key.write_bytes(public_key);sig.write_bytes(raw)
        run=subprocess.run(['openssl','dgst','-sha256','-verify',str(key),'-signature',str(sig),str(Path(path).absolute())],capture_output=True,timeout=15)
    if run.returncode:raise ValueError('Package signature verification failed')
    return True


def inspect_archive(path,max_expanded=256*1024**2):
    """Bounded archive metadata inspection only; no extraction or execution.

    TAR metadata itself may contain enormous PAX/long-name records. Bound the
    decompressed reader before tarfile parses the first header, not only the
    ordinary member sizes after parsing.
    """
    if type(max_expanded) is not int or not 0<=max_expanded<=MAX_ARTIFACT:raise ValueError('Invalid archive budget')
    path=Path(path);digest=digest_file(path);names={};total=0;count=0
    def member(name,size,special=False,encrypted=False,directory=False):
        nonlocal total,count
        count+=1
        clean=name.rstrip('/')
        parts=clean.split('/')
        if count>4096 or not isinstance(name,str) or len(name)>240 or any(ord(c)<32 for c in name) or '\\' in name or ':' in name or any(p in ('..','.','') for p in parts) or clean in names or special or encrypted or type(size) is not int or size<0:raise ValueError('Unsafe archive member')
        if any(names.get('/'.join(parts[:i])) is False for i in range(1,len(parts))):raise ValueError('Archive file/directory conflict')
        if not directory and any(n.startswith(clean+'/') for n in names):raise ValueError('Archive file/directory conflict')
        names[clean]=directory;total+=size
        if total>max_expanded:raise ValueError('Expanded archive budget exceeded')
    if zipfile.is_zipfile(path):
        # Preflight the bounded ZIP central directory before ZipFile allocates it.
        import struct
        with path.open('rb') as f:
            f.seek(max(0,path.stat().st_size-65557));tail=f.read(65557)
        at=tail.rfind(b'PK\x05\x06')
        if at<0 or len(tail)-at<22:raise ValueError('ZIP end record missing')
        end=struct.unpack('<4s4H2LH',tail[at:at+22])
        if end[1] or end[2] or end[3]!=end[4] or end[4]>4096 or end[5]>4*1024**2 or end[4]==65535:raise ValueError('Unsupported/excessive ZIP directory')
        with zipfile.ZipFile(path) as archive:
            for e in archive.infolist():
                kind=(e.external_attr>>16)&0o170000
                member(e.filename,e.file_size,e.orig_filename!=e.filename or kind not in (0,0o100000,0o040000),bool(e.flag_bits&1),e.is_dir())
    else:
        class BoundedReader:
            def __init__(self,source):self.source=source;self.remaining=max_expanded+4*1024**2;self.started=time.monotonic()
            def read(self,size=-1):
                if size<0 or size>self.remaining or time.monotonic()-self.started>20:raise ValueError('TAR metadata/scan budget exceeded')
                raw=self.source.read(size);self.remaining-=len(raw);return raw
        with path.open('rb') as raw:
            magic=raw.read(6);raw.seek(0)
            if magic.startswith(b'\x1f\x8b'):source=gzip.GzipFile(fileobj=raw)
            elif magic.startswith(b'BZh'):source=bz2.BZ2File(raw)
            elif magic.startswith(b'\xfd7zXZ\x00'):source=lzma.LZMAFile(raw)
            else:source=raw
            try:
                with tarfile.open(fileobj=BoundedReader(source),mode='r|') as archive:
                    for e in archive:member(e.name,e.size,not(e.isfile() or e.isdir()),directory=e.isdir())
            finally:
                if source is not raw:source.close()
    return {'sha256':digest,'entries':count,'expanded_bytes':total,'inspection':'metadata validated; no execution','issuer_authenticated':False}
