"""On-demand isolated ARM/Linux execution; QNX and APIM qualification stay separate."""
import contextlib
import fcntl
import gzip
import hashlib
import hmac
import secrets
import io
import json
import os
from pathlib import Path,PurePosixPath
import platform
import re
import resource
import selectors
import shutil
import socket
import stat
import struct
import subprocess
import tarfile
import tempfile
import threading
import time
import urllib.request
import uuid

from .assurance import private_root,bounded_read
from .integrity import atomic_json,sync_directory
from .packages import PackageCache,digest_file
from .package import ROOT
from .emulation import find_qemu
from .reference_download import acquire_reference

def source_manifest():
    names=('data/application.json','data/knowledge.json','data/providers.json','data/storage.json','tools/syncscan/native_lab.py','tools/syncscan/native_ui.py','apps/syncscan/native/font8x8_basic.h','tools/build_products.py','tools/generate_catalog.py','tools/syncscan/packages.py','tools/syncscan/reference_download.py','tools/syncscan/reference_packages.py','tools/syncscan/offline_deployment.py')
    paths=[ROOT/p for p in names]
    for folder,pattern in (('core','*.c'),('core/include','*.h'),('platforms','*.c'),('platforms','*.h'),('apps','*.c'),('emulation/guest','*')):paths.extend((ROOT/folder).rglob(pattern))
    return {str(p.relative_to(ROOT)):digest_file(p) for p in sorted(set(paths)) if p.is_file()}

PROFILE='alpine-armv7-reference'
LIMITATIONS=['ARM Linux reference execution is not QNX ABI/runtime qualification','A lawfully usable matching QNX6.5 runtime/startup environment is not available through the reviewed free components','Ford off-device execution entitlement is not established; acquired factory reference is restricted to inert inspection','FMods execution and APIM-specific peripherals remain unqualified']

def run(args,*,timeout=120,env=None):
    r=subprocess.run([str(a) for a in args],capture_output=True,timeout=timeout,env=env)
    if r.returncode:raise ValueError('Native Lab tool stopped: '+r.stderr[-2000:].decode(errors='replace'))
    if len(r.stdout)>128*1024**2 or len(r.stderr)>1048576:raise ValueError('Native Lab tool output exceeded bound')
    return r.stdout

def safe_name(name):
    if not isinstance(name,str) or '\\' in name or any(ord(c)<32 or ord(c)==127 for c in name):raise ValueError('Unsafe guest archive path')
    name=name.removeprefix('./').rstrip('/')
    if name in ('','.'):return None
    if name.startswith('/') or any(p in ('','.','..') for p in name.split('/')) or len(name)>240:raise ValueError('Unsafe guest archive path')
    return name

def cpio_read(raw):
    if len(raw)>128*1024**2:raise ValueError('Reference initramfs exceeds bound')
    entries={};inodes={};offset=0;terminated=False
    while offset+110<=len(raw):
        if len(entries)>20000 or raw[offset:offset+6] not in (b'070701',b'070702'):raise ValueError('Invalid reference CPIO')
        h=[int(raw[offset+6+i*8:offset+14+i*8],16) for i in range(13)];offset+=110
        ino,mode,uid,gid,nlink,mtime,size,devmajor,devminor,rmajor,rminor,namesize,check=h
        if not 1<=namesize<=256 or offset+namesize>len(raw):raise ValueError('CPIO name bound exceeded')
        if raw[offset+namesize-1]!=0:raise ValueError('CPIO name is not terminated')
        name=safe_name(raw[offset:offset+namesize-1].decode());offset=(offset+namesize+3)&~3
        if size>32*1024**2 or offset+size>len(raw):raise ValueError('CPIO file bound exceeded')
        data=raw[offset:offset+size];offset=(offset+size+3)&~3
        if name=='TRAILER!!!':terminated=True;break
        if name:
            if name in entries:raise ValueError('Duplicate CPIO entry')
            entries[name]=(mode,data,rmajor,rminor)
            if stat.S_ISREG(mode) and nlink>1:
                key=(ino,devmajor,devminor);inodes.setdefault(key,[]).append(name)
    if not terminated:raise ValueError("CPIO trailer missing")
    for names in inodes.values():
        data=next((entries[n][1] for n in names if entries[n][1]),b'')
        for n in names:entries[n]=(entries[n][0],data,0,0)
    return entries

def gunzip(raw,maximum=128*1024**2):
    try:
        with gzip.GzipFile(fileobj=io.BytesIO(raw)) as stream:out=stream.read(maximum+1)
    except (OSError,EOFError) as error:raise ValueError('Invalid gzip reference') from error
    if len(out)>maximum:raise ValueError('Reference gzip expansion exceeds bound')
    return out

def tar_entries(raw,*,compressed=True):
    if len(raw)>64*1024**2:raise ValueError('Reference archive exceeds bound')
    if compressed:raw=gunzip(raw)
    if len(raw)>128*1024**2:raise ValueError('Reference expanded archive exceeds bound')
    entries={};total=0
    with tarfile.open(fileobj=io.BytesIO(raw),mode='r:',ignore_zeros=True) as t:
        for i,m in enumerate(t):
            if i>=20000:raise ValueError('Reference archive entry count exceeded')
            name=safe_name(m.name)
            if not name or name.startswith('.'):continue
            if name in entries:raise ValueError('Duplicate reference archive entry')
            if m.isfile():
                total+=m.size
                if total>128*1024**2 or m.size>32*1024**2:raise ValueError('Reference expansion bound exceeded')
                entries[name]=(stat.S_IFREG|(m.mode&0o777),t.extractfile(m).read(),0,0)
            elif m.isdir():entries[name]=(stat.S_IFDIR|(m.mode&0o777),b'',0,0)
            elif m.issym():
                # This link is written into guest CPIO only, never followed on host.
                if '\x00' in m.linkname or len(m.linkname)>240:raise ValueError('Invalid guest symlink')
                entries[name]=(stat.S_IFLNK|0o777,m.linkname.encode(),0,0)
            elif m.islnk():
                link=safe_name(m.linkname)
                if link not in entries:raise ValueError('Unresolved reference hardlink')
                entries[name]=entries[link]
            else:raise ValueError('Special reference archive entry rejected')
    return entries

def cpio_write(entries):
    out=io.BytesIO();counter=0
    def emit(name,mode,data=b'',rmajor=0,rminor=0):
        nonlocal counter
        counter+=1;encoded=name.encode()+b'\0'
        h=[counter,mode,0,0,1,0,len(data),0,0,rmajor,rminor,len(encoded),0]
        out.write(b'070701'+b''.join(f'{v:08x}'.encode() for v in h));out.write(encoded)
        out.write(b'\0'*((-out.tell())%4));out.write(data);out.write(b'\0'*((-out.tell())%4))
    if len(entries)>24000:raise ValueError('Guest entry count exceeded')
    total=0
    for name,(mode,data,major,minor) in sorted(entries.items(),key=lambda e:(e[0].count('/'),e[0])):
        if safe_name(name)!=name or len(data)>32*1024**2:raise ValueError("Invalid guest CPIO entry")
        total+=len(data)
        if total>128*1024**2:raise ValueError('Guest initramfs budget exceeded')
        emit(name,mode,data,major,minor)
    emit('TRAILER!!!',0)
    return gzip.compress(out.getvalue(),mtime=0)

def fat16(path,files):
    """Create one private 32MiB FAT16 superfloppy, never a host disk device."""
    path=Path(path)
    if path.exists() or path.is_symlink() or any(p.is_symlink() and str(p) not in ('/tmp','/var') for p in path.parents):raise ValueError('Refusing existing or symlinked virtual USB')
    sectors=65536;cluster_sectors=2;fat_sectors=128;root_entries=128;root_sectors=8;data_sector=1+2*fat_sectors+root_sectors
    if not isinstance(files,dict) or len(files)>32:raise ValueError('Virtual USB file count exceeded')
    if any(not isinstance(n,str) or not re.fullmatch(r'[A-Z0-9_]{1,8}\.[A-Z0-9]{1,3}',n) or not isinstance(raw,bytes) for n,raw in files.items()):raise ValueError('Invalid virtual USB payload')
    if sum((len(raw)+1023)//1024 for raw in files.values())>(sectors-data_sector)//cluster_sectors:raise ValueError('Virtual USB capacity exceeded')
    boot=bytearray(512);boot[:3]=b'\xeb\x3c\x90';boot[3:11]=b'SSLAB060';struct.pack_into('<HBHBHHBHHHII',boot,11,512,cluster_sectors,1,2,root_entries,0,0xf8,fat_sectors,32,64,0,sectors)
    boot[36:39]=b'\x80\x00\x29';struct.pack_into('<I',boot,39,0x53534c42);boot[43:54]=b'SYNCSCANLAB';boot[54:62]=b'FAT16   ';boot[510:512]=b'\x55\xaa'
    fat=bytearray(fat_sectors*512);struct.pack_into('<HH',fat,0,0xfff8,0xffff);directory=bytearray(root_sectors*512);cluster=2
    with path.open('xb') as f:
        f.truncate(sectors*512);f.write(boot)
        for index,(name,raw) in enumerate(files.items()):
            if not re.fullmatch(r'[A-Z0-9_]{1,8}\.[A-Z0-9]{1,3}',name):raise ValueError('Expected fixed FAT8.3 filename')
            stem,ext=name.split('.');entry=bytearray(32);entry[:11]=(stem.ljust(8)+ext.ljust(3)).encode();entry[11]=0x20
            needed=(len(raw)+1023)//1024
            if cluster+needed>(sectors-data_sector)//cluster_sectors+2:raise ValueError('Virtual USB capacity exceeded')
            struct.pack_into('<H',entry,26,cluster if needed else 0);struct.pack_into('<I',entry,28,len(raw));directory[index*32:(index+1)*32]=entry
            for i in range(needed):struct.pack_into('<H',fat,(cluster+i)*2,0xffff if i==needed-1 else cluster+i+1)
            f.seek((data_sector+(cluster-2)*cluster_sectors)*512);f.write(raw);cluster+=needed
        f.seek(512);f.write(fat);f.write(fat);f.write(directory);f.flush();os.fsync(f.fileno())

class QMP:
    def __init__(self,path):
        self.events=[];self.sock=socket.socket(socket.AF_UNIX,socket.SOCK_STREAM);self.sock.settimeout(15);self.sock.connect(str(path));self.reader=self.sock.makefile('rb');self.read();self.command('qmp_capabilities')
    def read(self):
        line=self.reader.readline(1048577)
        if not line or len(line)>1048576:raise ValueError('QMP message bound exceeded')
        return json.loads(line)
    def command(self,command,arguments=None):
        self.sock.sendall(json.dumps({'execute':command,**({'arguments':arguments} if arguments else {})}).encode()+b'\n')
        for _ in range(64):
            value=self.read()
            if 'event' in value:self.events=getattr(self,'events',[])+[value]
            if 'error' in value:raise ValueError('QMP refused request: '+str(value['error']))
            if 'return' in value:return value['return']
        raise ValueError('QMP event count exceeded')
    def event(self,name,device,timeout=10):
        deadline=time.monotonic()+timeout
        while time.monotonic()<deadline:
            for i,value in enumerate(self.events):
                if value.get('event')==name and value.get('data',{}).get('device')==device:return self.events.pop(i)
            value=self.read()
            if 'event' in value:self.events.append(value)
            if len(self.events)>128:raise ValueError('QMP pending event bound exceeded')
        raise ValueError('QMP device event deadline exceeded')
    def hmp(self,command):
        result=self.command('human-monitor-command',{'command-line':command})
        if isinstance(result,str) and any(word in result.casefold() for word in ('error','failed','not found','cannot')):raise ValueError('QEMU monitor operation failed: '+result[:500])
        return result
    def close(self):self.reader.close();self.sock.close()

class Guest:
    def __init__(self,args,qmp_path,*,duration=180):
        self.output=bytearray();self.condition=threading.Condition();self.limit=1048576;self.started=time.monotonic();self.deadline=self.started+duration;self.peak_rss=0
        self.process=subprocess.Popen(args,stdin=subprocess.PIPE,stdout=subprocess.PIPE,stderr=subprocess.STDOUT,start_new_session=True)
        def reader():
            while True:
                data=self.process.stdout.read1(4096)
                if not data:break
                with self.condition:
                    if len(self.output)+len(data)>self.limit:self.process.terminate();break
                    self.output.extend(data);self.condition.notify_all()
        self.thread=threading.Thread(target=reader,daemon=True);self.thread.start()
        for _ in range(200):
            if Path(qmp_path).exists():break
            if self.process.poll() is not None:self.close();raise ValueError('QEMU stopped before control connection')
            time.sleep(.05)
        try:self.qmp=QMP(qmp_path)
        except (ValueError,OSError):self.close();raise
    def wait(self,marker,start=0,timeout=40):
        marker=marker.encode();deadline=min(self.deadline,time.monotonic()+timeout)
        with self.condition:
            while marker not in self.output[start:]:
                if self.process.poll() is not None or time.monotonic()>deadline:raise ValueError('Guest acceptance marker unavailable: '+marker.decode()+'; '+self.output[-1500:].decode(errors='replace'))
                self.condition.wait(.1)
        try:self.peak_rss=max(self.peak_rss,int(run(['ps','-o','rss=','-p',str(self.process.pid)],timeout=5).strip())*1024)
        except (ValueError,subprocess.SubprocessError):pass
        return self.output[start:].decode(errors='replace')
    def command(self,verb,marker,timeout=40):
        start=len(self.output);self.process.stdin.write((verb+'\n').encode());self.process.stdin.flush();return self.wait(marker,start,timeout)
    def close(self):
        if self.process.poll() is None:
            try:
                if hasattr(self,'qmp'):self.qmp.command('quit')
                else:self.process.terminate()
            except (ValueError,OSError):self.process.terminate()
        try:self.process.wait(timeout=5)
        except subprocess.TimeoutExpired:self.process.kill();self.process.wait(timeout=5)
        if hasattr(self,'qmp'):self.qmp.close()
        self.thread.join(timeout=5)
        for f in (self.process.stdin,self.process.stdout):f.close()

class NativeLab:
    def __init__(self,home,progress=lambda *_:None):
        self.home=private_root(home);self.root=private_root(self.home/'native-lab');self.cache=PackageCache(self.home/'package-cache');self.progress=progress
        key=self.root/'evidence.key'
        try:
            fd=os.open(key,os.O_WRONLY|os.O_CREAT|os.O_EXCL|os.O_NOFOLLOW,0o600)
            with os.fdopen(fd,'wb') as f:f.write(secrets.token_bytes(32));f.flush();os.fsync(f.fileno())
        except FileExistsError:pass
        fd=os.open(key,os.O_RDONLY|os.O_NOFOLLOW)
        with os.fdopen(fd,'rb') as f:self.key=f.read(33)
        if len(self.key)!=32:raise ValueError('Invalid local evidence key')
    def sign(self,value):return hmac.new(self.key,json.dumps(value,sort_keys=True,separators=(',',':'),allow_nan=False).encode(),hashlib.sha256).hexdigest()
    def close(self):self.cache.close()
    def report(self):
        last=self.root/'latest.json';evidence=None
        if last.exists():
            signed=bounded_read(last)
            if set(signed)=={'report','hmac'} and hmac.compare_digest(self.sign(signed['report']),signed['hmac']):
                evidence=signed['report']
                if evidence.get('source_sha256')!=source_manifest():evidence={**evidence,'status':'stale-source','arm_guest_executed':False,'limitation':'Historical execution retained; current source requires qualification'}
        return {'schema_version':1,'mode':'QNX Virtual Lab','status':'reference-execution-demonstrated' if evidence and evidence.get('status')=='passed' else 'ready-for-authorized-reference-qualification','summary':'Run the isolated ARM Linux reference to qualify virtual hardware and native production-code execution; QNX remains a separate licensed runtime.','arm_guest_executed':bool(evidence and evidence.get('arm_guest_executed')),'qnx_executed':False,'factory_sync_executed':False,'blockers':LIMITATIONS,'profiles':[{'id':PROFILE,'os':'Alpine Linux3.23.8','architecture':'ARMv7 EABI hard-float','memory_mib':[256,512,1024],'cpus':[1,2],'apim_hardware_equivalent':False}],'evidence':evidence,'resources':{'on_demand':True,'automatic_shutdown':True,'guest_memory_default_mib':256,'guest_cpus_default':1,'maximum_duration_seconds':720,'maximum_serial_bytes':1048576,'cache_quota_bytes':self.cache.quota,'estimated_peak_new_storage_bytes':2*1024**3,'lab_quota_bytes':4*1024**3}}
    def acquire(self):
        machine=platform.machine().lower();system=platform.system()
        key='macos-arm64' if system=='Darwin' and machine in ('arm64','aarch64') else 'linux-arm64' if system=='Linux' and machine in ('arm64','aarch64') else 'linux-x86_64' if system=='Linux' and machine=='x86_64' else None
        if key is None:raise ValueError('No reviewed host toolchain for this host')
        ids=['alpine-virt-armv7-3.23.8','alpine-root-armv7-3.23.8','zig-'+key+'-0.14.1']
        for identifier in ids:acquire_reference(self.cache,identifier,'native-lab-build',lambda d,t,a:self.progress(d,t,a))
        return {i:self.cache.path(self.cache.providers.packages[i]['sha256']) for i in ids}
    def prepare(self,assets):
        tools=private_root(self.root/'tools');zig_id=next(i for i in assets if i.startswith('zig-'));tool=tools/zig_id
        archive=assets[zig_id]
        if not tool.exists():
            stage=Path(tempfile.mkdtemp(prefix='.zig-',dir=tools))
            try:
                with tarfile.open(archive) as t:
                    members=t.getmembers()
                    if len(members)>30000 or sum(m.size for m in members)>1024**3:raise ValueError('Toolchain extraction budget exceeded')
                    t.extractall(stage,filter='data')
                children=list(stage.iterdir())
                if len(children)!=1 or not (children[0]/'zig').is_file():raise ValueError('Unexpected pinned toolchain layout')
                children[0].rename(tool)
            finally:shutil.rmtree(stage)
        zig=tool/'zig'
        expected=hashlib.sha256(tarfile.open(archive).extractfile(next(m for m in tarfile.open(archive).getmembers() if m.name.endswith('/zig') and m.isfile())).read()).hexdigest()
        if zig.is_symlink() or digest_file(zig)!=expected:raise ValueError('Managed compiler identity changed')
        iso=assets['alpine-virt-armv7-3.23.8'];tar=shutil.which('bsdtar') or ('/usr/bin/tar' if platform.system()=='Darwin' else None)
        if tar is None:raise ValueError('Managed reference ISO reader unavailable on this host')
        boot=private_root(self.root/'boot');entries=cpio_read(gunzip(run([tar,'-xOf',iso,'boot/initramfs-virt'],timeout=30)))
        entries.update(tar_entries(assets['alpine-root-armv7-3.23.8'].read_bytes()))
        # Only reviewed data payloads are transferred into the guest; APK scripts never run.
        for apk in ('e2fsprogs-1.47.3-r0','e2fsprogs-libs-1.47.3-r0','libcom_err-1.47.3-r0','libuuid-2.41.6-r1','libblkid-2.41.6-r1'):
            entries.update(tar_entries(run([tar,'-xOf',iso,'apks/armv7/'+apk+'.apk'],timeout=30)))
        kernel=boot/'vmlinuz-virt';kernel.write_bytes(run([tar,'-xOf',iso,'boot/vmlinuz-virt'],timeout=30))
        for name in ('init.sh','install.sh'):
            source=ROOT/'emulation/guest'/name;target='init' if name=='init.sh' else 'usr/bin/lab-install'
            entries[target]=(stat.S_IFREG|0o755,source.read_bytes(),0,0)
        entries['etc/mdev.conf']=(stat.S_IFREG|0o644,b'',0,0)
        entries['lib/modules']=(stat.S_IFLNK|0o777,b'/usr/lib/modules',0,0)
        entries['dev/console']=(stat.S_IFCHR|0o600,b'',5,1)
        return zig,kernel,entries
    def build(self,zig,folder):
        import sys
        sys.path.insert(0,str(ROOT/'tools'))
        from build_products import CORE,PLATFORM
        from generate_catalog import generate
        catalog=generate(folder/'catalog.c');env={**os.environ,'ZIG_GLOBAL_CACHE_DIR':str(self.root/'compiler-cache'),'ZIG_LOCAL_CACHE_DIR':str(self.root/'compiler-cache')}
        common=[zig,'cc','-target','arm-linux-musleabihf','-mcpu=cortex_a15','-std=c99','-O2','-static','-s','-ffile-prefix-map='+str(ROOT)+'=/syncscan','-I',ROOT/'core/include','-I',ROOT/'platforms/simulation']
        target=folder/'syncscan'
        run(common+[ROOT/p for p in CORE+PLATFORM+['apps/syncscan/main.c']]+[catalog,'-o',target],timeout=180,env=env)
        probe=folder/'arm-probe';run(common+[ROOT/'emulation/guest/probe.c','-o',probe],timeout=120,env=env)
        for p in (target,probe):
            header=p.read_bytes()[:52]
            if header[:6]!=b'\x7fELF\x01\x01' or struct.unpack_from('<H',header,18)[0]!=40:raise ValueError('Cross-build did not produce ARM32 little-endian ELF')
        http=folder/'arm-http';run(common+[ROOT/'emulation/guest/http.c','-o',http],timeout=120,env=env)
        guard=folder/'offline-guard';run(common+[ROOT/'emulation/guest/offline_guard.c','-o',guard],timeout=120,env=env)
        verifier=folder/'verify-offline';run(common+[ROOT/'apps/syncscan/verify_offline.c',ROOT/'core/src/offline.c','-o',verifier],timeout=120,env=env)
        run(common+[ROOT/p for p in CORE]+[ROOT/'apps/syncscan/qnx/main.c',catalog,'-o',folder/'radio-entry'],timeout=180,env=env)
        for suite in ('diagnostics','obdlink','runtime','offline'):
            run(common+[ROOT/p for p in CORE]+[ROOT/'core/tests'/('test_'+suite+'.c'),catalog,'-lm','-o',folder/(suite+'-tests')],timeout=180,env=env)
        return target,probe
    def storage_inventory(self):
        apparent=allocated=count=0
        def walk(folder,depth=0):
            nonlocal apparent,allocated,count
            if depth>20:raise ValueError('Lab storage depth exceeded')
            with os.scandir(folder) as entries:
                for entry in entries:
                    count+=1
                    if count>60000:raise ValueError('Lab storage entry count exceeded')
                    if entry.is_symlink():continue  # reviewed toolchain links are not followed
                    info=entry.stat(follow_symlinks=False)
                    if entry.is_dir(follow_symlinks=False):walk(entry.path,depth+1)
                    elif entry.is_file(follow_symlinks=False):apparent+=info.st_size;allocated+=info.st_blocks*512
                    else:raise ValueError('Unexpected Lab storage entry')
        walk(self.root)
        return {'apparent_bytes':apparent,'allocated_bytes':allocated,'entries':count,'quota_bytes':4*1024**3}
    def cleanup(self):
        root=self.root/'runs'
        if not root.exists():return []
        candidates=[]
        with os.scandir(root) as entries:
            for i,entry in enumerate(entries):
                if i>=128:raise ValueError('Lab run inventory requires review')
                if entry.is_symlink() or not entry.is_dir(follow_symlinks=False):raise ValueError('Unknown Lab run entry protected')
                try:
                    owner=bounded_read(Path(entry.path)/'owner.json')
                    if set(owner)!={'report','hmac'} or not hmac.compare_digest(self.sign(owner['report']),owner['hmac']):continue
                    facts=owner['report']
                    if facts.get('disposable_reference') is not True or facts.get('id')!=entry.name:continue
                    record=bounded_read(Path(entry.path)/'qualification.json')
                    candidates.append((entry.stat().st_mtime,Path(entry.path),record))
                except (OSError,ValueError,KeyError):continue
        removed=[]
        for index,(when,folder,record) in enumerate(sorted(candidates,reverse=True)):
            if index<8 or time.time()-when<86400 or record.get('status')!='passed':continue
            # Preserve compact evidence. No vehicle recovery or imported disk is in this scope.
            for name in ('internal.qcow2','usb.qcow2','initramfs.gz','syncscan','arm-probe','arm-http','catalog.c'):
                path=folder/name
                if path.is_symlink():raise ValueError('Linked Lab artifact protected')
                if path.exists() and path.is_file():path.unlink();removed.append(str(path.relative_to(self.root)))
        return removed
    def base(self,qimg,folder,profile,usb_raw=None):
        temp=folder/('usb-base.qcow2' if usb_raw else 'blank-base.qcow2')
        run([qimg,'convert','-f','raw','-O','qcow2',usb_raw,temp] if usb_raw else [qimg,'create','-f','qcow2',temp,'64M'])
        sha=digest_file(temp);size=temp.stat().st_size;reused=self.cache.verified(sha)
        with self.cache.lock():
            self.cache._publish(temp,sha,size,{'provider':'syncscan-generated-reference','purpose':'disposable Linux Lab virtual storage','proprietary':False})
            self.cache._reference('native-lab.'+profile,sha)
        return self.cache.path(sha),{'sha256':sha,'bytes':size,'reused':reused}
    def qualify(self,profile=PROFILE,memory_mib=256,cpus=1,endurance_seconds=60):
        if type(endurance_seconds) is not int or endurance_seconds not in (60,300,600):raise ValueError('Select a bounded60/300/600 second workload')
        if profile!=PROFILE or type(memory_mib) is not int or memory_mib not in (256,512,1024) or type(cpus) is not int or cpus not in (1,2):raise ValueError('Select a reviewed reference profile and bounded resources')
        fd=os.open(Path(tempfile.gettempdir())/('syncscan-native-lab-'+str(os.getuid())+'.lock'),os.O_CREAT|os.O_RDWR|os.O_NOFOLLOW,0o600)
        try:
            fcntl.flock(fd,fcntl.LOCK_EX|fcntl.LOCK_NB)
            return self._qualify(profile,memory_mib,cpus,endurance_seconds)
        except BlockingIOError:raise ValueError('A Native Lab qualification is already running')
        finally:os.close(fd)
    def _qualify(self,profile,memory_mib,cpus,endurance_seconds=60):
        started=time.monotonic();self.cleanup();inventory=self.storage_inventory()
        if inventory['apparent_bytes']+2*1024**3>inventory['quota_bytes']:raise ValueError('Lab quota cannot preserve a new environment; existing evidence remains protected')
        if shutil.disk_usage(self.root).free<2*1024**3+self.cache.reserve:raise ValueError('Host capacity cannot preserve Lab staging and recovery reserves')
        cpu_before=resource.getrusage(resource.RUSAGE_CHILDREN)
        identity=str(uuid.uuid4());folder=private_root(self.root/'runs'/identity)
        owner={'id':identity,'disposable_reference':True,'physical_hardware':False};atomic_json(folder/'owner.json',{'report':owner,'hmac':self.sign(owner)})
        source_before=source_manifest()
        result={'schema_version':1,'kind':'native-reference-qualification','id':identity,'profile':profile,'status':'failed','summary':'Actual isolated ARM Linux execution; QNX/factory/FMods qualification remains blocked','arm_guest_executed':False,'qnx_executed':False,'factory_sync_executed':False,'fmods_executed':False,'physical_hardware':False,'deployment_ready':False,'blockers':LIMITATIONS,'stages':[],'resources':{'memory_mib':memory_mib,'cpus':cpus,'endurance_requested_seconds':endurance_seconds},'results':{}}
        guest=None
        def stage(number,name,evidence):
            result['stages'].append({'stage':name,'status':'demonstrated','evidence':evidence});self.progress(number,12,name)
        try:
            qemu=find_qemu();qimg=shutil.which('qemu-img') or str(Path(qemu).with_name('qemu-img')) if qemu else None
            if not qemu or not qimg:raise ValueError('Reviewed QEMU ARM system emulator and qemu-img are required')
            # Lab tools/COW overlays have their separate measured quota above.
            # Cache acquisition enforces each missing pinned object separately;
            # reserve bounded generated bases here without charging guest RAM
            # or an already acquired firmware image as another cache download.
            forecast=self.cache.forecast([{'sha256':'0'*64,'bytes':64*1048576}])
            if not forecast['allowed']:raise ValueError('Reference environment peak storage forecast refused')
            self.progress(0,12,'Verifying pinned reference guest and managed cross-compiler')
            assets=self.acquire();stage(1,'Authorized reference acquisition',{k:digest_file(p) for k,p in assets.items()})
            zig,kernel,entries=self.prepare(assets)
            target,probe=self.build(zig,folder)
            from .native_ui import verified_arm_binary,arm_build
            graphics,graphics_build=verified_arm_binary(self.home) or arm_build(self.home,zig=zig)
            from .reference_packages import inspect_elf
            result['results']['native_binary']=inspect_elf(target);result['results']['probe_binary']=inspect_elf(probe)
            stage(2,'Cross-compiled actual SyncScan production target',{'target_sha256':digest_file(target),'abi':'ARMv7 Linux musl EABI hard-float; not QNX'})
            for suite in ('diagnostics','obdlink','runtime','offline'):
                entries['usr/bin/'+suite+'-tests']=(stat.S_IFREG|0o755,(folder/(suite+'-tests')).read_bytes(),0,0)
            entries['usr/bin/radio-entry']=(stat.S_IFREG|0o755,(folder/'radio-entry').read_bytes(),0,0)
            entries['usr/bin/offline-guard']=(stat.S_IFREG|0o755,(folder/'offline-guard').read_bytes(),0,0)
            entries['usr/bin/verify-offline']=(stat.S_IFREG|0o755,(folder/'verify-offline').read_bytes(),0,0)
            entries['usr/bin/arm-http']=(stat.S_IFREG|0o755,(folder/'arm-http').read_bytes(),0,0)
            entries['usr/bin/arm-probe']=(stat.S_IFREG|0o755,probe.read_bytes(),0,0)
            entries['usr/bin/syncscan-native']=(stat.S_IFREG|0o755,graphics.read_bytes(),0,0)
            from .offline_deployment import create_bundle
            import secrets
            trust_key=secrets.token_bytes(32);vehicle=hashlib.sha256(b'syncscan-linux-reference').digest();hardware=hashlib.sha256(b'arm-linux-reference').digest()
            offline=create_bundle({'syncscan':target.read_bytes(),'vehicle.json':json.dumps({'kind':'synthetic-reference','internet':False,'physical_qualified':False}).encode()},key=trust_key,vehicle=vehicle,hardware=hardware)
            offline_update=create_bundle({'knowledge.json':b'{"kind":"reference-update","qualified_physical_definitions":0}'},key=trust_key,vehicle=vehicle,hardware=hardware,category='knowledge',generation=2,base_digest=hashlib.sha256(offline).digest())
            entries['etc/lab-endurance']=(stat.S_IFREG|0o600,str(endurance_seconds).encode(),0,0)
            entries['etc/syncscan-lab.key']=(stat.S_IFREG|0o600,trust_key,0,0)
            initrd=folder/'initramfs.gz';initrd.write_bytes(cpio_write(entries))
            from .manager_package import payload as discovery_payload
            reference=uuid.uuid5(uuid.NAMESPACE_DNS,'syncscan-linux-reference.'+profile)
            files,_=discovery_payload(str(reference),str(uuid.uuid5(reference,'collection')),str(uuid.uuid5(reference,'package')))
            disc=io.BytesIO()
            with tarfile.open(fileobj=disc,mode='w') as t:
                for name,raw in files.items():
                    info=tarfile.TarInfo(name);info.size=len(raw);info.mode=0o755 if name.endswith('.sh') else 0o644;info.mtime=0;t.addfile(info,io.BytesIO(raw))
            usb_raw=folder/'usb.raw';bad=bytearray(offline);bad[-1]^=1
            fat16(usb_raw,{'BAD.PKG':bytes(bad),'OFFLINE.PKG':offline,'UPDATE.PKG':offline_update,'DISCOV.TGZ':gzip.compress(disc.getvalue(),mtime=0)})
            disk=folder/'internal.qcow2';usb=folder/'usb.qcow2'
            blank,blank_info=self.base(qimg,folder,profile);usb_base,usb_info=self.base(qimg,folder,profile,usb_raw)
            run([qimg,'create','-f','qcow2','-F','qcow2','-b',blank,disk]);run([qimg,'create','-f','qcow2','-F','qcow2','-b',usb_base,usb]);usb_raw.unlink()
            result['resources']['shared_immutable_bases']={'internal':blank_info,'usb':usb_info};result['resources']['copy_on_write_disks']=True
            stage(3,'Prepared bounded virtual storage and USB',{'disk_virtual_bytes':64*1048576,'usb_virtual_bytes':32*1048576,'usb_payload_sha256':hashlib.sha256(offline).hexdigest(),'format':'SSPK070','application_package_bytes':len(offline),'incremental_knowledge_package_bytes':len(offline_update)})
            with tempfile.TemporaryDirectory(prefix='sslab-') as temp:
                qmp=Path(temp)/'qmp';sock=socket.socket();sock.bind(('127.0.0.1',0));port=sock.getsockname()[1];sock.close()
                args=[qemu,'-M','virt-7.2,highmem=off','-cpu','cortex-a15','-accel','tcg,thread=single','-m',str(memory_mib),'-smp',str(cpus),'-nographic','-monitor','none','-qmp','unix:'+str(qmp)+',server=on,wait=off','-kernel',str(kernel),'-initrd',str(initrd),'-append','console=ttyAMA0 rdinit=/init loglevel=3 panic=-1','-drive','if=none,id=internal,file='+str(disk)+',format=qcow2','-device','virtio-blk-device,drive=internal','-device','qemu-xhci,id=xhci','-blockdev',json.dumps({'driver':'qcow2','node-name':'usbdrive','file':{'driver':'file','filename':str(usb)}}),'-device','usb-storage,id=usbmedia,drive=usbdrive,removable=on,bus=xhci.0,port=1','-netdev',f'user,id=net,restrict=on,hostfwd=tcp:127.0.0.1:{port}-:8080','-device','virtio-net-device,netdev=net','-no-reboot']
                guest=Guest(args,qmp,duration=endurance_seconds+120);guest.wait('SSLAB_READY',timeout=60)
                stage(4,'ARM guest boot and serial console',{'cpu':'cortex-a15','os':'Alpine Linux3.23.8','network_scope':'restricted slirp; loopback-only test forward','qemu_version':run([qemu,'--version'],timeout=10).decode().splitlines()[0]})
                guest.command('probe','SSLAB_PROBE:0')
                opener=urllib.request.build_opener(urllib.request.ProxyHandler({}))
                def get(name):
                    r=opener.open(f'http://127.0.0.1:{port}/'+name,timeout=10);raw=r.read(65537)
                    if len(raw)>65536:raise ValueError('Guest export exceeds byte bound')
                    return raw
                probe_report=json.loads(get('probe.json'))
                if probe_report['instruction_result']!=42 or probe_report['memory_verified_bytes']!=16777216 or probe_report['os']!='Linux':raise ValueError('Actual ARM probe acceptance failed')
                result['arm_guest_executed']=True;result['results']['guest_probe']=probe_report
                if get('network.txt')!=b'SyncScan isolated ARM guest network\n':raise ValueError('Guest network roundtrip failed')
                stage(5,'ARM instructions, memory and real guest networking',probe_report)
                guest.command('mount-usb','SSLAB_USB_MOUNTED');guest.command('install','SSLAB_INSTALLED');guest.command('run','SSLAB_TARGET:0:0')
                native=json.loads(get('native.json'));application=json.loads(get('application.json'))
                if native['hardware_validated'] is not False or application['apim_only'] is not True or application['provider_exchanges']!=0:raise ValueError('Guest production engine scope failed')
                result['results']['native_target']=native;result['results']['application']=application
                guest.command('native-graphics','SSLAB_NATIVE_GRAPHICS:0',timeout=30)
                graphical=json.loads(get('native-acceptance.json'))
                if graphical.get('passed') is not True or graphical.get('checks',0)<40 or graphical.get('rendered_frames',0)<12 or graphical.get('QNX') is not False or graphical.get('factory_SYNC') is not False:raise ValueError('Actual native ARM touchscreen acceptance failed')
                graphical['binary_sha256']=digest_file(graphics);graphical['binary_bytes']=graphics.stat().st_size
                graphical['build_source_sha256']=graphics_build['source_sha256']
                result['results']['native_touchscreen']=graphical
                stage(6,'Virtual USB install and actual production executable',{'native_target_exit':0,'APIM_only_provider_exchanges':0,'QNX':False,'installer':'reference Linux lifecycle, not FMods'})
                guarded=guest.command('offline','SSLAB_OFFLINE_COMPLETE',timeout=endurance_seconds+40)
                if any(marker not in guarded for marker in ('SSLAB_OFFLINE_GUARD_VERIFIED','SSLAB_NETWORK_DISABLED','SSLAB_DEADLINE_VERIFIED','SSLAB_PACKAGE_REJECTIONS_VERIFIED')):raise ValueError('Offline syscall control or route proof missing')
                guest.command('network-on','SSLAB_NETWORK_RESTORED')
                endurance=json.loads(get('endurance.json'))
                if endurance.get('errors')!=0 or endurance.get('seconds',0)<endurance_seconds or endurance.get('ticks',0)<endurance_seconds*20:raise ValueError('Production offline endurance acceptance failed')
                result['results']['offline']={'seccomp_control_SIGSYS_verified':True,'timed_out_child_killed_and_reaped':True,'corrupt_and_wrong_vehicle_packages_rejected':True,'repeated_startups':10,'network_route_removed':True,'DNS_removed':True,'network_syscall_attempts_during_target':0,'guard_scope':'Linux ARM socket/connect/send syscalls; not a physical QNX instrument'}
                radio_entry=json.loads(get('radio-entry.json'))
                if radio_entry.get('engine')!='shared-C99' or radio_entry.get('profile_id')!='unidentified' or radio_entry.get('modules')!=[] or len(radio_entry.get('menus',[]))!=6 or any(radio_entry.get(k) is not False for k in ('simulated','live_execution','hardware_validated')):
                    raise ValueError('Native radio entry fabricated identity or hardware qualification')
                result['results']['native_radio_entry']={'same_production_C_entry':True,'Linux_CRT':True,'QNX_CRT_executed':False,'offline':True,'simulated':False,'profile_id':'unidentified','modules':0,'menus':radio_entry['menus'],'source_sha256':digest_file(ROOT/'apps/syncscan/qnx/main.c')}
                result['results']['endurance']=endurance
                result['results']['offline_package']=json.loads(get('offline-package.json'))
                stage(7,'Offline production execution with active syscall rejection',result['results']['offline'])
                stage(8,str(endurance_seconds)+'-second bounded production endurance',endurance)
                guest.command('usb-off','SSLAB_USB_UNMOUNTED')
                guest.qmp.hmp('savevm baseline')
                guest.command('write-snapshot','SSLAB_SNAPSHOT_CHANGED')
                guest.qmp.hmp('loadvm baseline')
                guest.command('read-snapshot','SSLAB_SNAPSHOT_VALUE:baseline')
                guest.qmp.command('device_del',{'id':'usbmedia'});guest.qmp.event('DEVICE_DELETED','usbmedia')
                guest.qmp.command('device_add',{'driver':'usb-storage','id':'usbmedia','drive':'usbdrive','removable':True,'bus':'xhci.0','port':'1'})
                guest.command('mount-usb','SSLAB_USB_MOUNTED')
                stage(9,'VM snapshot restoration and USB removal/reinsertion',{'restored_disk_value':'baseline','usb_hotplug':True})
                guest.command('update','SSLAB_UPDATED');capture=guest.command('package-result','SSLAB_PACKAGE_RESULT');update=json.loads(re.search(r'SSLAB_PACKAGE_JSON:(\{[^\r\n]*\})',capture)[1]);
                if update.get('verified') is not True or update.get('category')!=4 or update.get('generation')!=2:raise ValueError('Incremental offline update was not verified')
                result['results']['offline_incremental_package']=update
                guest.command('interrupted-update','SSLAB_INTERRUPTED');guest.command('recover','SSLAB_RECOVERED');guest.command('recover','SSLAB_RECOVERED');guest.command('low-storage','SSLAB_LOW_STORAGE_REFUSED');guest.command('run','SSLAB_TARGET:0:0')
                stage(10,'Guest update, interrupted activation, idempotent recovery and full storage',{'recovery_repeated':True,'physical_executor':False,'real_guest_filesystem_operations':True})
                refusal=guest.command('production-discovery','SSLAB_DISCOVERY_REFUSAL:')
                match=re.search(r'SSLAB_DISCOVERY_REFUSAL:(\d+)',refusal)
                if not match or int(match[1])==0:raise ValueError('Production QNX discovery did not fail closed on Linux')
                result['results']['production_discovery']={'classification':'demonstrated refusal','guest_os':'Linux','exit_code':int(match[1]),'qnx_collection_executed':False}
                guest.command('export','SSLAB_EXPORTED');guest.command('usb-off','SSLAB_USB_UNMOUNTED');guest.command('uninstall','SSLAB_UNINSTALLED')
                stage(11,'Result export, production QNX guard and uninstallation',result['results']['production_discovery'])
                guest.qmp.hmp('loadvm baseline');guest.command('read-snapshot','SSLAB_SNAPSHOT_VALUE:baseline')
                result['results']['baseline_restored_after_tests']=True
                guest.command('shutdown','SSLAB_SHUTDOWN');guest.process.wait(timeout=20)
                if guest.process.returncode!=0:raise ValueError('Guest shutdown did not exit cleanly')
                result['resources'].update(sampled_qemu_peak_rss_bytes=guest.peak_rss,serial_bytes=len(guest.output),guest_wall_seconds=round(time.monotonic()-guest.started,3))
                (folder/'serial.txt').write_bytes(guest.output)
                stage(12,'Guest shutdown and owned process cleanup',{'exit_code':guest.process.returncode})
                guest.close();guest=None
            result['status']='passed'
            result['source_sha256']=source_before
            result['sources_unchanged_during_execution']=source_before==source_manifest()
            if not result['sources_unchanged_during_execution']:raise ValueError('Native qualification source changed during execution')
            result['results']['compiler']={'version':run([zig,'version'],timeout=10).decode().strip(),'native_binary_sha256':digest_file(target),'kernel_sha256':digest_file(kernel)}
        except (OSError,ValueError,KeyError,subprocess.SubprocessError) as error:result['status']='failed';result['error']=str(error)
        finally:
            if guest:
                (folder/'serial.txt').write_bytes(guest.output);guest.close()
            result['resources']['wall_seconds']=round(time.monotonic()-started,3)
            cpu_after=resource.getrusage(resource.RUSAGE_CHILDREN)
            result['resources']['pipeline_child_cpu_seconds']=round(cpu_after.ru_utime+cpu_after.ru_stime-cpu_before.ru_utime-cpu_before.ru_stime,3)
            result['resources']['stored_files_bytes']=sum(p.stat().st_size for p in folder.iterdir() if p.is_file())
            result['evidence_directory']=str(folder);atomic_json(folder/'qualification.json',result);atomic_json(self.root/'latest.json',{'report':result,'hmac':self.sign(result)})
        return result
