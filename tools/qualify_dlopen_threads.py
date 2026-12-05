#!/usr/bin/env python3
"""Actual ARM dynamic lookup under cooperative contexts; resident objects only."""
import json,shutil,sys
from pathlib import Path
from qualify_large_modules import prepare,execute
from syncscan.package import ROOT
from syncscan.packages import digest_file
from syncscan.integrity import atomic_json
def setup():
 ex=prepare();source=ROOT/'emulation/compat/dlopen_thread_probe.c';shutil.copyfile(source,ex.folder/source.name)
 for n in ['threads.c','threads.S']:shutil.copyfile(ROOT/'emulation/compat'/n,ex.folder/n)
 return ex,source
def build(ex,source):
 libs=[]
 for name,filename,soname in [('dso_leaf.c','dl-thread-leaf.so.1','libssleaf.so.1'),('dso_middle.c','dl-thread-middle.so.1','libssmiddle.so.1')]:
  shutil.copyfile(ROOT/'emulation/compat'/name,ex.folder/name);target=ex.folder/filename
  ex.t.command([*ex.flags,'-fPIC','-shared','-Wl,-soname,'+soname,'-Wl,--no-undefined',ex.folder/name,*libs,ex.link_folder/'libc-link-view.so.3','-o',target],ex.folder,'dl-thread-build-'+soname,seconds=30);libs.append(target)
 p=ex.program(ex.folder/source.name,'dl-thread-client',[*reversed(libs)]);return [p,*reversed(libs)]
def runtime(ex):
 rt=ex.folder/'dl-thread-runtime.elf';ex.t.command([*ex.flags,'-static','-Wl,--build-id=none','-Wl,-T,runtime.ld','start.S','runtime.c','threads.S','-DSS_COMPAT_SERVICES','-DSS_COMPAT_MULTI','-DSS_COMPAT_LARGE_LOADER','-DSS_COMPAT_THREADS','-DSS_COMPAT_DLOPEN','-DSS_COMPAT_THREAD_DL','-o',rt],ex.folder,'dl-thread-runtime',seconds=30);return rt
def before():
 ex,source=setup();objects=build(ex,source);rt=runtime(ex);out=execute(ex,objects,rt,'dl-thread-before',42);saved=ex.folder/'dl-thread-before-runtime.elf';shutil.copyfile(rt,saved)
 if 'SS_ARM_CONCURRENT_DLERROR_WRONG_RESULTS:' not in out:raise ValueError('Actual global dlerror isolation failure absent')
 record={'kind':'actual-ARM-global-dlerror-context-leak','objects':{p.name:{'sha256':digest_file(p),'bytes':p.stat().st_size} for p in objects},'source_sha256':digest_file(source),'runtime_sha256':digest_file(saved),'output':out,'QNX':False};atomic_json(ex.t.root/'dlopen-threads-before.json',record);return record
def after():
 ex,source=setup();record=json.loads((ex.t.root/'dlopen-threads-before.json').read_text());objects=[ex.folder/n for n in ['dl-thread-client.elf','dl-thread-middle.so.1','dl-thread-leaf.so.1']]
 if digest_file(source)!=record['source_sha256'] or any(digest_file(p)!=record['objects'][p.name]['sha256'] for p in objects):raise ValueError('Frozen concurrent lookup objects changed')
 rt=runtime(ex);outputs=[]
 for i in range(3):
  out=execute(ex,objects,rt,'dl-thread-after-'+str(i));order=['LEAF_INIT','MIDDLE_INIT','SS_ARM_RESIDENT_DSO_THREADS_REAL_CODE_ERROR_ISOLATION_REUSE_PASS','MIDDLE_FINI','LEAF_FINI','SS_COMPAT_PROCESS_EXIT'];at=[out.index(s) for s in order]
  if at!=sorted(at) or out.count('LEAF_INIT')!=1 or out.count('MIDDLE_INIT')!=1:raise ValueError('Actual context-isolated lookup/lifetimes absent')
  outputs.append(out)
 report={'kind':'actual-ARM-resident-DSO-cooperative-context-lookup','same_original_failing_objects':True,'before':record,'outputs':outputs,'runtime_sha256':digest_file(rt),'thread_local_error_and_context_reuse':True,'new_library_file_loading':False,'on_demand_constructor_threading':False,'preemption':False,'QNX':False,'Qt':False,'factory_SYNC':False,'source_sha256':{str(p.relative_to(ROOT)):digest_file(p) for p in [source,ROOT/'emulation/compat/dl.c',ROOT/'emulation/compat/runtime.c',ROOT/'emulation/compat/threads.c',Path(__file__)]}};atomic_json(ex.t.root/'dlopen-threads-qualification.json',report);return report
if __name__=='__main__':print(json.dumps(after() if '--after' in sys.argv else before(),indent=2))
