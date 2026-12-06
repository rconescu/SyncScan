"""Reviewed GNU SYNC compiler build. Never downloads a third-party QNX sysroot.

Sources are pinned; configure/make execute under macOS sandbox-exec with no
network and no access to private vehicle records, credentials or the repository.
An unavailable sandbox is a blocker, not permission to run unsandboxed.
"""
import hashlib
import json
import os
from pathlib import Path, PurePosixPath
import selectors
import shutil
import signal
import stat
import subprocess
import tarfile
import time
import urllib.request
from .assurance import private_root
from .integrity import atomic_json
from .package import ROOT
from .packages import digest_file

def recipe():return json.loads((ROOT/'data/native-toolchain.json').read_text())

def sandbox_profile(root):
    def path(p):return json.dumps(str(p))
    readable=['/System','/usr','/bin','/sbin','/dev','/Library/Developer','/Applications/Xcode.app/Contents/Developer','/opt/homebrew','/opt/local','/private/etc','/private/var/db/dyld','/private/var/select',str(root)]
    writable=[root/'build',root/'prefix',root/'tmp',root/'logs',root/'home']
    parents=set(root.parents)|{Path('/var'),Path('/tmp')}
    for base in readable:parents.update(Path(base).parents)
    ancestors=' '.join('(literal '+path(p)+')' for p in sorted(parents))
    return '(version 1)\n(deny default)\n(allow process* sysctl-read mach-lookup)\n(allow file-read-metadata '+ancestors+')\n(allow file-read* (literal "/") '+ ' '.join('(subpath '+path(p)+')' for p in readable)+')\n(allow file-write* (literal "/dev/null") '+ ' '.join('(subpath '+path(p)+')' for p in writable)+')\n'

class Toolchain:
    def __init__(self,root=None):
        if (ROOT/'docs/suspension.json').exists() and json.loads((ROOT/'docs/suspension.json').read_text()).get('state') != 'ACTIVE':
            raise RuntimeError('SyncScan is suspended; explicit Owner resumption is required.')
        self.root=private_root(root or Path.home()/'Library/Caches/SyncScanEngineering/qnx-toolchain')
        if ' ' in str(self.root):raise ValueError('GNU build directory must not contain spaces')
        self.spec=recipe();self.target=self.spec['target']
        for name in ('sources','build','prefix','tmp','logs','home'):private_root(self.root/name)
        self.profile=self.root/'build-isolation.sb';self.profile.write_text(sandbox_profile(self.root))
        host=Path('/Library/Developer/CommandLineTools/usr/bin')
        self.env={'PATH':str(host)+':/usr/bin:/bin:/usr/sbin:/sbin:/opt/homebrew/bin:/opt/local/bin',
                  'HOME':str(self.root/'home'),'TMPDIR':str(self.root/'tmp')+'/',
                  'LC_ALL':'C','MAKEINFO':'true','CC':'/Library/Developer/CommandLineTools/usr/bin/clang','CXX':'/Library/Developer/CommandLineTools/usr/bin/clang++',
                  'DEVELOPER_DIR':'/Library/Developer/CommandLineTools','SDKROOT':subprocess.check_output(['/usr/bin/xcrun','--show-sdk-path'],text=True).strip()}
        for variable,name in (('AR','ar'),('RANLIB','ranlib'),('AS','as'),('LD','ld')):self.env[variable]=str(host/name)
    def storage_budget(self):
        total=0;count=0
        for directory,_,files in os.walk(self.root,followlinks=False):
            for name in files:
                count+=1
                if count>400000:raise ValueError('Compiler managed-file limit exceeded')
                try:info=(Path(directory)/name).lstat()
                except FileNotFoundError:continue # bounded build temporary
                if stat.S_ISREG(info.st_mode):total+=info.st_size
                if total>self.spec['resource_limits']['managed_storage_bytes']:raise ValueError('Compiler managed-storage budget exceeded')
        if shutil.disk_usage(self.root).free<self.spec['resource_limits']['minimum_host_free_bytes']:raise ValueError('Insufficient host build reserve')
        return total

    def command(self,args,folder,name,*,seconds=3600,expected=0):
        if (ROOT/'docs/suspension.json').exists() and json.loads((ROOT/'docs/suspension.json').read_text()).get('state') != 'ACTIVE':
            raise RuntimeError('SyncScan is suspended; no development command was started.')
        self.storage_budget()
        if not Path('/usr/bin/sandbox-exec').is_file():raise ValueError('Native compiler isolation unavailable')
        process=subprocess.Popen(['/usr/bin/sandbox-exec','-f',str(self.profile),*[str(a) for a in args]],cwd=folder,env=self.env,stdout=subprocess.PIPE,stderr=subprocess.STDOUT,start_new_session=True)
        selector=selectors.DefaultSelector();selector.register(process.stdout,selectors.EVENT_READ);output=bytearray();started=time.monotonic();budget_at=started
        try:
            while selector.get_map():
                if time.monotonic()-budget_at>3:
                    self.storage_budget();budget_at=time.monotonic()
                if time.monotonic()-started>seconds:raise ValueError('Bounded compiler step timed out: '+name)
                for key,_ in selector.select(.2):
                    chunk=os.read(key.fileobj.fileno(),65536)
                    if not chunk:selector.unregister(key.fileobj);continue
                    output.extend(chunk)
                    if len(output)>self.spec['resource_limits']['maximum_output_bytes']:raise ValueError('Compiler output limit exceeded: '+name)
            code=process.wait(timeout=5)
        finally:
            selector.close()
            if process.poll() is None:os.killpg(process.pid,signal.SIGTERM)
            try:process.wait(timeout=5)
            except subprocess.TimeoutExpired:os.killpg(process.pid,signal.SIGKILL);process.wait(timeout=5)
            (self.root/'logs'/name).write_bytes(output)
        if code!=expected:raise ValueError('Compiler step '+name+' stopped (exit '+str(code)+', expected '+str(expected)+'): '+output[-1800:].decode(errors='replace'))
        return output.decode(errors='replace')
    def isolation(self):
        self.command(['/usr/bin/true'],self.root,'isolation-start',seconds=10)
        # No private record is read or printed: inspect a denied-open result.
        private=Path.home()/'Library/Application Support/SyncScan Manager/manager.sqlite3'
        self.command(['/bin/test','-r',private],self.root,'isolation-private-denial',seconds=10,expected=1)
        self.command(['/usr/bin/curl','--connect-timeout','2','--max-time','3','https://example.com'],self.root,'isolation-network-denial',seconds=10,expected=6)
        return {'private_vehicle_data_readable':False,'network_allowed':False,'source_write_allowed':False,'profile_sha256':digest_file(self.profile)}
    def acquire(self,spec):
        path=self.root/spec['archive']
        if not path.exists():
            temporary=path.with_suffix('.partial')
            with urllib.request.urlopen(spec['url'],timeout=45) as source,temporary.open('xb') as out:
                total=0
                while True:
                    chunk=source.read(1048576)
                    if not chunk:break
                    total+=len(chunk)
                    if total>spec['bytes']:raise ValueError('Reviewed source acquisition exceeded size')
                    out.write(chunk)
                out.flush();os.fsync(out.fileno())
            if total!=spec['bytes'] or digest_file(temporary)!=spec['sha256']:raise ValueError('Reviewed source integrity failed')
            temporary.rename(path)
        if path.is_symlink() or path.stat().st_size!=spec['bytes'] or digest_file(path)!=spec['sha256']:raise ValueError('Source identity changed')
        source=self.root/'sources'/spec['prefix'];receipt=source.parent/(spec['id']+'.json')
        if receipt.exists():
            if json.loads(receipt.read_text()).get('sha256')!=spec['sha256'] or not (source/'configure').is_file():raise ValueError('Source extraction identity changed')
            return source
        if source.exists():raise ValueError('Interrupted extraction preserved for review')
        with tarfile.open(path) as archive:
            members=archive.getmembers();expanded=0
            if len(members)>200000:raise ValueError('Compiler archive entry bound')
            for member in members:
                p=PurePosixPath(member.name)
                if p.is_absolute() or '..' in p.parts or not p.parts or p.parts[0]!=spec['prefix'] or member.size>64*1024**2 or not (member.isfile() or member.isdir() or member.issym() or member.islnk()):raise ValueError('Unsafe compiler source entry')
                expanded+=member.size
                if expanded>2*1024**3:raise ValueError('Compiler source expansion limit')
            archive.extractall(source.parent,members=members,filter='data')
        atomic_json(receipt,{'sha256':spec['sha256'],'expanded_bytes':expanded,'entries':len(members),'executed':False})
        return source
    def build(self):
        started=time.monotonic()
        if shutil.disk_usage(self.root).free<self.spec['resource_limits']['minimum_host_free_bytes']:raise ValueError('Insufficient compiler staging capacity')
        isolation=self.isolation();sources={s['id']:self.acquire(s) for s in self.spec['sources']};prefix=self.root/'prefix'
        build=self.root/'build/binutils';build.mkdir(exist_ok=True)
        args=[sources['binutils-2.42']/'configure','--target='+self.target,'--prefix='+str(prefix),'--disable-nls','--disable-werror','--disable-gprofng','--disable-gold','--without-debuginfod','--with-system-zlib']
        self.command(args,build,'binutils-configure');self.command(['gmake','-j2','MAKEINFO=/usr/bin/true','all-binutils','all-gas','all-ld'],build,'binutils-build');self.command(['gmake','MAKEINFO=/usr/bin/true','install-binutils','install-gas','install-ld'],build,'binutils-install')
        # GCC's compiler-only fixincludes stage still requires an existing
        # include directory. It remains EMPTY: no invented QNX SDK headers.
        (self.root/'sysroot-not-supplied/usr/include').mkdir(parents=True,exist_ok=True)
        build=self.root/'build/gcc';build.mkdir(exist_ok=True)
        # GCC upstream r14-9360: libc++ headers must precede safe-ctype.
        # Apply the same include-order fix to the pinned GCC 11 port, once.
        system=sources['gcc-qnx-11.2.0']/'gcc/system.h'
        original=system.read_text()
        if original.index('#include "safe-ctype.h"') < original.index('#ifdef INCLUDE_MAP'):
            block_start=original.index('/* There are an extraordinary number of issues with <ctype.h>.')
            block_end=original.index('#include <sys/types.h>',block_start)
            block=original[block_start:block_end]
            patched=original[:block_start]+original[block_end:]
            at=patched.index('# include <type_traits>')
            at=patched.index('#endif',at)+len('#endif')
            patched=patched[:at]+'\n\n'+block+patched[at:]
            system.write_text(patched)
            atomic_json(self.root/'gcc-host-compatibility.json',{'upstream':'https://gcc.gnu.org/pipermail/gcc-cvs/2024-March/399600.html','file':'gcc/system.h','before_sha256':hashlib.sha256(original.encode()).hexdigest(),'after_sha256':digest_file(system),'change':'Move safe-ctype after C++ standard headers; no target changes'})
        # Upstream Apple Silicon host-support patch, Iain Sandoe 2021-11-05:
        # https://gcc.gnu.org/pipermail/gcc-patches/2021-November/583514.html
        # Host hooks only: no ARM/QNX target or generated-code modification.
        host_config=sources['gcc-qnx-11.2.0']/'gcc/config.host'
        text=host_config.read_text()
        if 'host-aarch64-darwin.o' not in text:
            anchor='  i[34567]86-*-darwin* | x86_64-*-darwin*)'
            if text.count(anchor)!=1:raise ValueError('Unexpected GCC host configuration')
            text=text.replace(anchor,'  aarch64*-*-darwin*)\n    out_host_hook_obj="${out_host_hook_obj} host-aarch64-darwin.o"\n    host_xmake_file="${host_xmake_file} aarch64/x-darwin"\n    ;;\n'+anchor)
            host_config.write_text(text)
        host_source=sources['gcc-qnx-11.2.0']/'gcc/config/aarch64'
        shutil.copyfile(ROOT/'tools/toolchain-patches/host-aarch64-darwin.c',host_source/'host-aarch64-darwin.c')
        (host_source/'x-darwin').write_text('host-aarch64-darwin.o : $(srcdir)/config/aarch64/host-aarch64-darwin.c\n\t$(COMPILE) $<\n\t$(POSTCOMPILE)\n')
        args=[sources['gcc-qnx-11.2.0']/'configure','--target='+self.target,'--prefix='+str(prefix),'--with-as='+str(prefix/'bin'/(self.target+'-as')),'--with-ld='+str(prefix/'bin'/(self.target+'-ld')),
              '--with-sysroot='+str(self.root/'sysroot-not-supplied'),'--without-headers','--enable-languages=c,c++','--disable-bootstrap','--disable-nls','--disable-multilib','--disable-werror','--disable-tls','--disable-libsanitizer','--disable-libssp','--disable-libquadmath','--disable-libgomp','--disable-libatomic','--with-system-zlib','--with-float=softfp','--with-arch=armv7-a','--with-fpu=vfpv3','--with-gmp=/opt/homebrew/opt/gmp','--with-mpfr=/opt/homebrew/opt/mpfr','--with-mpc=/opt/homebrew/opt/libmpc','--without-isl']
        self.command(args,build,'gcc-configure');self.command(['gmake','-j2','MAKEINFO=/usr/bin/true','all-gcc'],build,'gcc-build');self.command(['gmake','MAKEINFO=/usr/bin/true','install-gcc'],build,'gcc-install')
        cc=prefix/'bin'/(self.target+'-gcc');machine=self.command([cc,'-dumpmachine'],build,'compiler-target',seconds=10).strip()
        if machine!=self.target:raise ValueError('Compiler target mismatch')
        result={'kind':'source-built-sync-qnx-compiler','target':machine,'isolation':isolation,'sources':self.spec['sources'],'compiler_sha256':digest_file(cc),'elapsed_seconds':round(time.monotonic()-started,3),'sysroot_available':False,'QNX_runtime_executed':False,'factory_executed':False,'physical_qualification':False}
        atomic_json(self.root/'compiler-build.json',result);return result


def compiled_status(root=None):
    """Read local build identity; availability never grants target execution."""
    root=Path(root or Path.home()/'Library/Caches/SyncScanEngineering/qnx-toolchain')
    receipt=root/'compiler-build.json';cc=root/'prefix/bin'/(recipe()['target']+'-gcc')
    result={'available':False,'kind':'source-built GNU QNX compiler','QNX_executed':False,'physical_qualified':False}
    try:
        if receipt.is_symlink() or not receipt.is_file() or receipt.stat().st_size>65536 or cc.is_symlink() or not cc.is_file():return result
        saved=json.loads(receipt.read_text())
        if saved.get('target')!=recipe()['target'] or saved.get('compiler_sha256')!=digest_file(cc):return result
        result.update(available=True,path=str(cc),sha256=saved['compiler_sha256'],target=saved['target'],sysroot_available=False)
    except (OSError,ValueError,KeyError):pass
    return result
