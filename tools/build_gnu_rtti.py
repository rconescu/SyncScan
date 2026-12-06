#!/usr/bin/env python3
"""Reuse pinned GNU RTTI sources, never a QNX SDK. Private build products only."""
import hashlib,json,tarfile
from pathlib import Path
from syncscan.qnx_toolchain import Toolchain,recipe
from syncscan.packages import digest_file
from syncscan.integrity import atomic_json

def configure():
 t=Toolchain();base=t.root;spec=next(s for s in recipe()['sources'] if s['id']=='gcc-qnx-11.2.0');archive=base/spec['archive'];src=base/'sources'/spec['prefix']/'libstdc++-v3'
 if archive.stat().st_size!=spec['bytes'] or digest_file(archive)!=spec['sha256']:raise ValueError('Pinned source archive changed')
 folder=base/'build/rtti-config';folder.mkdir(exist_ok=True)
 target=recipe()['target'];prefix=base/'prefix/bin';t.env.update(CC=str(prefix/(target+'-gcc')),CXX=str(prefix/(target+'-g++')),AR=str(prefix/(target+'-ar')),RANLIB=str(prefix/(target+'-ranlib')),CFLAGS='-O2 -ffreestanding',CXXFLAGS='-O2 -ffreestanding -fno-exceptions')
 # Configuration constants for unused stdio headers only; RTTI calls no stdio.
 t.env.update(glibcxx_cv_stdio_eof='-1',glibcxx_cv_stdio_seek_cur='1',glibcxx_cv_stdio_seek_end='2')
 defines=t.command([prefix/(target+'-gcc'),'-dM','-E','-x','c','/dev/null'],folder,'RTTI-compiler-ISO-types',seconds=10)
 macros={r.split()[1]:r.split()[2] for r in defines.splitlines() if len(r.split())==3}
 for field,macro in [('void_p','__SIZEOF_POINTER__'),('long','__SIZEOF_LONG__'),('int','__SIZEOF_INT__'),('short','__SIZEOF_SHORT__')]:t.env['ac_cv_sizeof_'+field]=macros[macro]
 if macros['__CHAR_BIT__']!='8':raise ValueError('Unexpected target char width')
 t.env['ac_cv_sizeof_char']='1'
 out=t.command([src/'configure','--host='+target,'--build=aarch64-apple-darwin','--disable-multilib','--disable-shared','--disable-hosted-libstdcxx','--disable-libstdcxx-threads','--disable-libstdcxx-pch','--disable-nls','--with-newlib'],folder,'RTTI-header-configure',seconds=120)
 headers=folder/'include';t.command(['gmake','-C',headers,'all'],headers,'RTTI-configured-headers',seconds=45)
 configured=[folder/'config.h',headers/target/'bits/c++config.h',headers/'gstdint.h']
 report={'kind':'GNU-freestanding-RTTI-header-configuration','source_archive_sha256':spec['sha256'],'compiler_sha256':digest_file(prefix/(target+'-g++')),'configured_file_sha256':{str(p.relative_to(base)):digest_file(p) for p in configured},'target_sizes_from_compiler':{k:v for k,v in t.env.items() if k.startswith('ac_cv_sizeof_')},'unused_stdio_configuration_only':{'EOF':-1,'SEEK_CUR':1,'SEEK_END':2},'configure_last_output':out[-2000:],'QNX_SDK':False,'hosted_standard_library':False}
 atomic_json(base/'build/rtti-configuration.json',report);return report
def build(ex):
 base=ex.prefix.parent;spec=next(s for s in recipe()['sources'] if s['id']=='gcc-qnx-11.2.0');archive=base/spec['archive'];src=base/'sources'/spec['prefix']/'libstdc++-v3';headers=base/'build/rtti-config/include';folder=ex.folder/'gnu-rtti';folder.mkdir(exist_ok=True)
 if archive.stat().st_size!=spec['bytes'] or digest_file(archive)!=spec['sha256']:raise ValueError('Pinned GNU source changed')
 names=['dyncast.cc','class_type_info.cc','si_class_type_info.cc','vmi_class_type_info.cc','tinfo.cc','tinfo2.cc'];hashes={}
 # Verify all reused implementation bytes against the previously acquired archive.
 wanted={spec['prefix']+'/'+name:name for name in [*['libstdc++-v3/libsupc++/'+n for n in names],'COPYING3','COPYING.RUNTIME']}
 with tarfile.open(archive,'r|gz') as tar:
  for member in tar:
   if member.name not in wanted:continue
   name=wanted.pop(member.name);content=tar.extractfile(member).read();original=base/'sources'/spec['prefix']/name
   if content!=original.read_bytes():raise ValueError('GNU RTTI implementation changed: '+name)
   hashes[name]=hashlib.sha256(content).hexdigest();(folder/Path(name).name).write_bytes(content)
   if not wanted:break
 if wanted:raise ValueError('GNU RTTI source missing from pinned archive')
 receipt=base/'build/rtti-configuration.json'
 if not receipt.exists():configure()
 config=json.loads(receipt.read_text())
 if config['source_archive_sha256']!=spec['sha256'] or config['compiler_sha256']!=digest_file(ex.prefix/'bin'/(ex.t.target+'-g++')) or any(digest_file(base/p)!=h for p,h in config['configured_file_sha256'].items()):raise ValueError('GNU RTTI configuration identity changed')
 # Explicit reviewed free source/configuration read scope, no SDK or vehicle paths.
 ex.t.profile.write_text(ex.t.profile.read_text().replace('(allow file-read* ','(allow file-read* (subpath '+json.dumps(str(src))+') (subpath '+json.dumps(str(headers))+') ',1))
 flags=[str(v) for v in ex.flags];flags[0]=flags[0].replace('-gcc','-g++');flags[flags.index('-std=c99')]='-std=c++11'
 flags+=['-nostdinc++','-I',str(headers/ex.t.target),'-I',str(headers),'-I',str(src/'libsupc++'),'-fno-exceptions','-fno-sized-deallocation','-ffunction-sections','-fdata-sections']
 objects=[]
 for name in names:
  obj=folder/(name+'.o');ex.t.command([*flags,'-MD','-MF',folder/(name+'.d'),'-c',folder/name,'-o',obj],ex.folder,'GNU-RTTI-'+name,seconds=20);objects.append(obj)
 dependency_hashes={};wanted={}
 for name in names:
  dependencies=(folder/(name+'.d')).read_text().replace('\\\n',' ').split(':',1)[1].split()
  for entry in dependencies:
   dep=Path(entry);dep=dep if dep.is_absolute() else ex.folder/dep;actual=dep.resolve(strict=True)
   if actual.is_relative_to(src):
    relative=str(actual.relative_to(base/'sources'/spec['prefix']));wanted[spec['prefix']+'/'+relative]=(relative,actual)
   elif actual.is_relative_to(ex.prefix/'lib/gcc'/ex.t.target/'11.2.0/include'):
    relative='gcc/ginclude/'+str(actual.relative_to(ex.prefix/'lib/gcc'/ex.t.target/'11.2.0/include'));wanted[spec['prefix']+'/'+relative]=(relative,actual)
   elif actual.is_relative_to(folder):
    if actual.name not in names:raise ValueError('Unexpected local GNU RTTI header')
   elif actual.is_relative_to(headers):
    if str(actual.relative_to(base)) not in config['configured_file_sha256']:raise ValueError('Unexpected generated GNU RTTI header')
   else:raise ValueError('GNU RTTI source dependency escaped reviewed source/configuration')
 # Read each selected upstream header once in archive order, avoiding repeated
 # gzip rewinds and duplicate header extraction across the six translation units.
 with tarfile.open(archive,'r|gz') as tar:
  for member in tar:
   if member.name not in wanted:continue
   relative,actual=wanted.pop(member.name)
   if tar.extractfile(member).read()!=actual.read_bytes():raise ValueError('Unreviewed GNU RTTI header: '+relative)
   dependency_hashes[relative]=digest_file(actual)
   if not wanted:break
 if wanted:raise ValueError('GNU RTTI header missing from pinned archive')
 return objects,{'reused_header_sha256':dependency_hashes,'configuration':config,'source_archive_sha256':spec['sha256'],'source_url':spec['url'],'unchanged_implementation_sha256':hashes,'license':'GPL-3.0-or-later WITH GCC-exception-3.1','QNX_SDK':False,'exceptions_unwinding':False}
if __name__=='__main__':print(json.dumps(configure(),indent=2))
