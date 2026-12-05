#!/usr/bin/env python3
"""Pinned upstream OSMesa/softpipe build; internal host renderer, never QNX.
No system installation, LLVM image, vendor SDK or private record access.
"""
import hashlib,json,os,shutil,sys,tarfile,tempfile,time,urllib.request,shlex
from pathlib import Path,PurePosixPath
from syncscan.qnx_toolchain import Toolchain
from syncscan.packages import digest_file
from syncscan.integrity import atomic_json
from syncscan.osmesa_gles import transform,ORIGINAL,PROFILE
VERSION='24.3.4'
SHA='e641ae27191d387599219694560d221b7feaa91c900bcec46bf444218ed66025'
SIZE=30691532
TREE='80fcdd30679e129a056a10bff7169185cec927a0ac9132adae20fe765804b93c'

def yaml_source(t):
 # Pure Python only, from reviewed MIT sdist; no setup.py/Cython/pip execution.
 url='https://files.pythonhosted.org/packages/76/b8/c0b780928e2fb1c87e9e375818c6f121da2398b071012d1747be300b83f4/pyyaml-6.0.4.tar.gz'
 sha='e24bf71af8a432d7808fabff134d38dfe16d3cbb41f2873bb4b1e42422de0a1a';archive=t.root/'pyyaml-6.0.4.tar.gz'
 if not archive.exists():
  with urllib.request.urlopen(url,timeout=20) as response:raw=response.read(136337)
  if len(raw)!=136336 or hashlib.sha256(raw).hexdigest()!=sha:raise ValueError('PyYAML source integrity failed')
  with archive.open('xb') as output:output.write(raw)
 if archive.is_symlink() or digest_file(archive)!=sha:raise ValueError('PyYAML source changed')
 target=t.root/'sources/pyyaml-6.0.4'
 if target.is_symlink():raise ValueError('Linked PyYAML root')
 target.mkdir(exist_ok=True);selected=set()
 with tarfile.open(archive) as tar:
  for member in tar.getmembers():
   path=PurePosixPath(member.name);rel=PurePosixPath(*path.parts[1:])
   if not (str(rel).startswith('lib/yaml/') and path.suffix=='.py' or str(rel)=='LICENSE'):continue
   if path.parts[0]!='pyyaml-6.0.4' or path.is_absolute() or '..' in path.parts or not member.isfile() or member.size>200000:raise ValueError('Unsafe PyYAML source')
   raw=tar.extractfile(member).read();file=target/rel
   selected.add(str(rel))
   if file.is_symlink():raise ValueError('Linked PyYAML source')
   if file.exists():
    if file.read_bytes()!=raw:raise ValueError('PyYAML selected source modified')
   else:file.parent.mkdir(parents=True,exist_ok=True);file.write_bytes(raw)
 if {str(p.relative_to(target)) for p in target.rglob('*') if p.is_file() or p.is_symlink()}!=selected:raise ValueError('Unexpected PyYAML source content')
 return target/'lib'

def source(t):
 archive=t.root/('mesa-'+VERSION+'.tar.xz')
 if not archive.exists():
  partial=archive.with_suffix('.partial')
  with urllib.request.urlopen('https://archive.mesa3d.org/'+archive.name,timeout=30) as response,partial.open('xb') as out:
   total=0
   while True:
    block=response.read(1048576)
    if not block:break
    total+=len(block)
    if total>SIZE:raise ValueError('Mesa download bound')
    out.write(block)
   out.flush();os.fsync(out.fileno())
  if total!=SIZE or digest_file(partial)!=SHA:raise ValueError('Official Mesa source checksum failed')
  partial.rename(archive)
 if archive.is_symlink() or archive.stat().st_size!=SIZE or digest_file(archive)!=SHA:raise ValueError('Mesa source identity changed')
 target=t.root/'sources'/('mesa-'+VERSION);receipt=target.parent/'mesa-source.json'
 if target.is_symlink() or receipt.is_symlink():raise ValueError('Linked Mesa source root')
 if not target.exists():
  with tempfile.TemporaryDirectory(prefix='.mesa-source-',dir=target.parent) as temporary:
   folder=Path(temporary);total=0
   with tarfile.open(archive) as tar:
    members=tar.getmembers()
    if len(members)>15000:raise ValueError('Mesa source count bound')
    for member in members:
     path=PurePosixPath(member.name)
     if path.is_absolute() or '..' in path.parts or path.parts[0]!=target.name or member.size>32*1024**2 or not(member.isfile() or member.isdir() or member.issym()):raise ValueError('Unsafe Mesa source entry')
     total+=member.size
     if total>300*1024**2:raise ValueError('Mesa source expansion bound')
     if member.issym():
      link=os.path.normpath(str(path.parent/member.linkname))
      if not link.startswith(target.name+'/'):raise ValueError('Escaping Mesa source link')
    tar.extractall(folder,filter='data')
   (folder/target.name).rename(target)
  files={str(p.relative_to(target)):('link:'+os.readlink(p) if p.is_symlink() else digest_file(p)) for p in target.rglob('*') if p.is_file() or p.is_symlink()}
  atomic_json(receipt,{'archive_sha256':SHA,'expanded_bytes':total,'files':files,'tree_sha256':hashlib.sha256(json.dumps(files,sort_keys=True).encode()).hexdigest()})
 data=json.loads(receipt.read_text())
 if data['archive_sha256']!=SHA or hashlib.sha256(json.dumps(data['files'],sort_keys=True).encode()).hexdigest()!=TREE:raise ValueError('Mesa source receipt mismatch')
 for name,sha in data['files'].items():
  path=target/name
  if (('link:'+os.readlink(path)) if path.is_symlink() else digest_file(path))!=sha:raise ValueError('Mesa source was modified')
 if {str(p.relative_to(target)) for p in target.rglob('*') if p.is_file() or p.is_symlink()}!=set(data['files']):raise ValueError('Unexpected Mesa source content')
 return target,data

def build():
 started=time.monotonic();t=Toolchain(Path.home()/'Library/Caches/SyncScanEngineering/software-graphics');root,provenance=source(t)
 # Existing free Python tooling is reused, not copied into another environment.
 import mesonbuild,mako,packaging
 yaml_path=yaml_source(t)
 module_roots={Path(m.__file__).parent for m in [mesonbuild,mako,packaging]}
 allowed=' '.join('(subpath '+json.dumps(str(p))+') (literal '+json.dumps(str(p.parent))+')' for p in module_roots)
 metadata=' '.join('(literal '+json.dumps(str(p))+')' for module in module_roots for p in module.parents)
 t.profile.write_text(t.profile.read_text().replace('(allow file-read* ','(allow file-read* '+allowed+' ',1).replace('(allow file-read-metadata ','(allow file-read-metadata '+metadata+' ',1).replace('(subpath "/dev")','(literal "/dev/null") (literal "/dev/random") (literal "/dev/urandom") (subpath "/dev/fd")'))
 t.env['PATH']='/opt/local/bin:/usr/bin:/bin:/usr/sbin:/sbin:/opt/homebrew/bin'
 t.env['PYTHONDONTWRITEBYTECODE']='1'
 t.env['PYTHONPATH']=os.pathsep.join(sorted({str(p.parent) for p in module_roots}|{str(yaml_path)}))
 t.spec['resource_limits']['maximum_output_bytes']=1024**2
 # A known existing own sentinel, not a missing owner file, proves isolation.
 with tempfile.TemporaryDirectory(prefix='ss-render-denial-',dir='/private/tmp') as temporary:
  sentinel=Path(temporary)/'private-control';sentinel.write_text('own isolation control, no personal data')
  t.command(['/bin/cat',sentinel],t.root,'renderer-outside-read-denied',seconds=10,expected=1)
 t.command(['/usr/bin/touch',root/'meson.build'],t.root,'renderer-source-write-denied',seconds=10,expected=1)
 t.command(['/usr/bin/curl','--connect-timeout','2','--max-time','3','https://example.com'],t.root,'renderer-network-denied',seconds=10,expected=6)
 # No Mesa wrap downloads, hardware drivers, GLX/window server, LLVM, Vulkan,
 # OpenCL or system install. Only source-built CPU softpipe/OSMesa is requested.
 folder=t.root/'build/softpipe';options=['-Dbuildtype=release','-Doptimization=2','-Dplatforms=[]','-Dgallium-drivers=softpipe','-Dvulkan-drivers=[]','-Dllvm=disabled','-Dglx=disabled','-Degl=disabled','-Dgbm=disabled','-Dosmesa=true','-Dgles1=disabled','-Dgles2=enabled','-Dshared-glapi=enabled','-Dvideo-codecs=[]','-Dgallium-va=disabled','-Dgallium-vdpau=disabled','-Dgallium-xa=disabled','-Dbuild-tests=false','-Dxmlconfig=disabled','-Dexpat=disabled','--wrap-mode=nodownload','--prefix='+str(t.root/'prefix')]
 if not (folder/'build.ninja').exists():t.command(['/opt/local/bin/python3','-m','mesonbuild.mesonmain','setup',folder,root,*options],t.root,'mesa-configure',seconds=180)
 t.command(['/opt/homebrew/bin/ninja','-C',folder,'-j2'],t.root,'mesa-build',seconds=1800)
 adaptation=None
 original=root/'src/gallium/frontends/osmesa/osmesa.c';derived=t.root/'build/osmesa-gles.c';derived.write_bytes(transform(original.read_bytes()))
 # Reuse Meson's exact reviewed compile recipe for this one derived object.
 # No second source tree/toolchain and no mutation of the pinned original.
 entry=next(p for p in json.loads((folder/'compile_commands.json').read_text()) if p['file'].endswith('/frontends/osmesa/osmesa.c'))
 arguments=shlex.split(entry['command'])
 if arguments[0]!=t.env['CC'] or arguments.count(entry['file'])!=1 or entry['directory']!=str(folder) or Path(entry['output']).is_absolute() or '..' in Path(entry['output']).parts:raise ValueError('Unexpected OSMesa compile recipe')
 # Update only the owned generated Ninja input edge, so Ninja records the
 # derived source/dependencies. An out-of-band .o replacement is not durable:
 # Ninja correctly recompiles an object whose recorded dependency stamp differs.
 graph=folder/'build.ninja';lines=graph.read_text().splitlines(keepends=True)
 targets=[i for i,line in enumerate(lines) if line.startswith('build '+entry['output']+': c_COMPILER ')]
 if len(targets)!=1:raise ValueError('Unexpected generated OSMesa object edge')
 index=targets[0];old=lines[index]
 if entry['file'] in old:
  if old.count(entry['file'])!=1:raise ValueError('Ambiguous OSMesa source edge')
  lines[index]=old.replace(entry['file'],str(derived));graph.write_text(''.join(lines))
 elif str(derived) not in old:raise ValueError('Unreviewed OSMesa object input')
 t.command(['/opt/homebrew/bin/ninja','-C',folder,'-j2'],t.root,'mesa-GLES-profile-link',seconds=120)
 if digest_file(original)!=ORIGINAL:raise ValueError('Original OSMesa source changed')
 adaptation={'kind':'own optional profile selects existing Mesa API_OPENGLES2','profile':PROFILE,'original_file_sha256':ORIGINAL,'derived_file_sha256':digest_file(derived),'transform_sha256':digest_file(Path(__file__).parent/'syncscan/osmesa_gles.py'),'second_source_tree':False,'conformance_claim':False}
 libraries=sorted([*folder.rglob('libOSMesa*.dylib'),*folder.rglob('libglapi*.dylib')])
 if not libraries:raise ValueError('No actual OSMesa library produced')
 report={'kind':'source-built-host-software-renderer-not-guest-execution','source_url':'https://archive.mesa3d.org/mesa-'+VERSION+'.tar.xz','source_sha256':SHA,'source_tree_sha256':provenance['tree_sha256'],'licenses':'upstream file-specific SPDX; core MIT; notices retained in private source tree','options':options,'jobs':2,'elapsed_seconds':time.monotonic()-started,'GLES_profile_adaptation':adaptation,'build_recipe_sha256':digest_file(Path(__file__)),'libraries':{str(p.relative_to(t.root)):digest_file(p) for p in libraries if not p.is_symlink()},'managed_apparent_bytes':t.storage_budget(),'guest_graphics':False,'QNX':False,'factory_SYNC':False}
 atomic_json(t.root/'build-receipt.json',report);return report
if __name__=='__main__':print(json.dumps(build(),indent=2))
