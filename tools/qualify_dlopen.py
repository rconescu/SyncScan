#!/usr/bin/env python3
"""Actual dlopen/dlsym calls on owned startup-required ARM shared libraries.
Only already-initialized resident objects; never host dlopen or factory code.
"""
import json,shutil,sys
from pathlib import Path
from qualify_large_modules import prepare,execute
from syncscan.package import ROOT
from syncscan.packages import digest_file
from syncscan.integrity import atomic_json
def build(ex):
 libs=[]
 for source,path,name in [('dso_leaf.c','dl-leaf.so.1','libssleaf.so.1'),('dso_middle.c','dl-middle.so.1','libssmiddle.so.1')]:
  shutil.copyfile(ROOT/'emulation/compat'/source,ex.folder/source);target=ex.folder/path
  ex.t.command([*ex.flags,'-fPIC','-shared','-Wl,-soname,'+name,'-Wl,--no-undefined',ex.folder/source,*libs,ex.link_folder/'libc-link-view.so.3','-o',target],ex.folder,'dl-build-'+name,seconds=30);libs.append(target)
 source=ROOT/'emulation/compat/dlopen_probe.c';shutil.copyfile(source,ex.folder/source.name);p=ex.program(ex.folder/source.name,'resident-dlopen',[*libs,'-Wl,-E']);return [p,libs[1],libs[0]]
def runtime(ex,enabled):
 target=ex.folder/('dl-runtime.elf' if enabled else 'dl-before-runtime.elf');ex.t.command([*ex.flags,'-static','-Wl,--build-id=none','-Wl,-T,runtime.ld','start.S','runtime.c','-DSS_COMPAT_SERVICES','-DSS_COMPAT_MULTI','-DSS_COMPAT_LARGE_LOADER','-DSS_COMPAT_CXX',*(['-DSS_COMPAT_DLOPEN'] if enabled else []),'-o',target],ex.folder,'dl-runtime-'+str(enabled),seconds=30);return target
def before():
 ex=prepare();objects=build(ex);out=execute(ex,objects,runtime(ex,False),'dl-before',80)
 if not any(s+'SS_COMPAT_REJECT:unsupported import' in out for s in ['dlopen','dlsym','dlclose','dlerror']):raise ValueError('Actual dynamic lookup import failure absent')
 record={'kind':'actual-resident-ARM-dynamic-lookup-import-failure','objects':{p.name:{'bytes':p.stat().st_size,'sha256':digest_file(p)} for p in objects},'source_sha256':digest_file(ROOT/'emulation/compat/dlopen_probe.c'),'output':out,'QNX':False,'factory_SYNC':False};atomic_json(ex.t.root/'dlopen-before.json',record);return record
def after():
 ex=prepare();record=json.loads((ex.t.root/'dlopen-before.json').read_text());objects=[ex.folder/n for n in ['resident-dlopen.elf','dl-middle.so.1','dl-leaf.so.1']]
 if any(digest_file(p)!=record['objects'][p.name]['sha256'] for p in objects) or digest_file(ROOT/'emulation/compat/dlopen_probe.c')!=record['source_sha256']:raise ValueError('Frozen dynamic lookup client changed')
 rt=runtime(ex,True);outputs=[]
 for i in range(3):
  out=execute(ex,objects,rt,'dl-after-'+str(i));sequence=['LEAF_INIT','MIDDLE_INIT','SS_RESIDENT_DLOPEN_REAL_CODE_DATA_SCOPE_REFERENCES_ERRORS_PASS','MIDDLE_FINI','LEAF_FINI','SS_COMPAT_PROCESS_EXIT'];at=[out.index(s) for s in sequence]
  if at!=sorted(at) or out.count('MIDDLE_INIT')!=1 or out.count('LEAF_INIT')!=1:raise ValueError('Dynamic lookup changed startup lifetime or did not run')
  outputs.append(out)
 report={'kind':'actual-own-resident-ARM-dlopen-dlsym-execution','same_original_failing_objects':True,'before':record,'outputs':outputs,'runtime_sha256':digest_file(rt),'resident_startup_libraries_only':True,'new_library_file_loading':False,'QNX_flag_values_qualified':False,'thread_local_dlerror':False,'QNX':False,'factory_SYNC':False,'source_sha256':{str(p.relative_to(ROOT)):digest_file(p) for p in [ROOT/'emulation/compat'/n for n in ['runtime.c','modules.c','dl.c','dlopen_probe.c','cxx.c','services.c','pthread_keys.c']]+[Path(__file__),ROOT/'tools/qualify_runtime_services.py']}};atomic_json(ex.t.root/'dlopen-qualification.json',report);return report
if __name__=='__main__':print(json.dumps(after() if '--after' in sys.argv else before(),indent=2))
