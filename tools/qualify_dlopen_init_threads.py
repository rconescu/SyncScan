#!/usr/bin/env python3
"""Actual on-demand ARM DSO initialization under cooperative context contention."""
import json,shutil,sys
from pathlib import Path
from qualify_large_modules import prepare,execute
from syncscan.package import ROOT
from syncscan.packages import digest_file
from syncscan.integrity import atomic_json
def setup():
 ex=prepare()
 for n in ['threads.c','threads.S','dlopen_init_thread_leaf.c','dlopen_init_thread_middle.c','dlopen_init_thread_probe.c']:shutil.copyfile(ROOT/'emulation/compat'/n,ex.folder/n)
 return ex
def build(ex):
 libs=[]
 for src,path,soname in [('dlopen_init_thread_leaf.c','dl-concurrent-leaf.so.1','libssleaf.so.1'),('dlopen_init_thread_middle.c','dl-concurrent-middle.so.1','libssmiddle.so.1')]:
  out=ex.folder/path;ex.t.command([*ex.flags,'-fPIC','-shared','-Wl,-soname,'+soname,'-Wl,--no-undefined',src,*libs,ex.link_folder/'libc-link-view.so.3','-o',out],ex.folder,'dl-concurrent-build-'+soname,seconds=30);libs.append(out)
 p=ex.program(ex.folder/'dlopen_init_thread_probe.c','dl-concurrent-client');return [p,*reversed(libs)]
def runtime(ex):
 out=ex.folder/'dl-concurrent-runtime.elf';ex.t.command([*ex.flags,'-static','-Wl,--build-id=none','-Wl,-T,runtime.ld','start.S','runtime.c','threads.S','-DSS_COMPAT_SERVICES','-DSS_COMPAT_THREADS','-DSS_COMPAT_MULTI','-DSS_COMPAT_LARGE_LOADER','-DSS_COMPAT_DLOPEN','-DSS_COMPAT_DLOPEN_INIT','-DSS_COMPAT_THREAD_DL','-DSS_COMPAT_THREAD_DL_INIT','-o',out],ex.folder,'dl-concurrent-runtime',seconds=30);return out
def before():
 ex=setup();objects=build(ex);rt=runtime(ex);out=execute(ex,objects,rt,'dl-concurrent-before',42);saved=ex.folder/'dl-concurrent-before-runtime.elf';shutil.copyfile(rt,saved)
 if 'SS_CONCURRENT_INIT_OPEN_FAILED:Library initialization is already in progress' not in out:raise ValueError('Actual concurrent initializer refusal absent')
 report={'kind':'actual-ARM-concurrent-on-demand-initializer-refusal','objects':{p.name:{'sha256':digest_file(p),'bytes':p.stat().st_size} for p in objects},'runtime_sha256':digest_file(saved),'output':out,'QNX':False};atomic_json(ex.t.root/'dlopen-init-threads-before.json',report);return report
def after():
 ex=setup();record=json.loads((ex.t.root/'dlopen-init-threads-before.json').read_text());objects=[ex.folder/n for n in ['dl-concurrent-client.elf','dl-concurrent-middle.so.1','dl-concurrent-leaf.so.1']]
 if any(digest_file(p)!=record['objects'][p.name]['sha256'] for p in objects):raise ValueError('Frozen concurrent initializer objects changed')
 rt=runtime(ex);outputs=[]
 for i in range(3):
  out=execute(ex,objects,rt,'dl-concurrent-after-'+str(i));order=['THREAD_LEAF_INIT_BEGIN','THREAD_LEAF_INIT_COMPLETE','THREAD_MIDDLE_INIT_BEGIN','THREAD_MIDDLE_INIT_COMPLETE','SS_ARM_CONCURRENT_DLOPEN_REAL_CONSTRUCTORS_ONCE_AND_CALLS_PASS','THREAD_MIDDLE_FINI','THREAD_LEAF_FINI','SS_COMPAT_PROCESS_EXIT'];at=[out.index(s) for s in order]
  if at!=sorted(at) or any(out.count(s)!=1 for s in order):raise ValueError('Concurrent DSO constructors/calls/lifetimes absent')
  outputs.append(out)
 abandoned=ex.folder/'dl-concurrent-abandoned.so.1';ex.t.command([*ex.flags,'-fPIC','-shared','-Wl,-soname,libssleaf.so.1','-DSS_DL_INIT_ABANDON','dlopen_init_thread_leaf.c',ex.link_folder/'libc-link-view.so.3','-o',abandoned],ex.folder,'dl-concurrent-abandoned-build',seconds=30);out=execute(ex,[objects[0],objects[1],abandoned],rt,'dl-concurrent-abandoned',80)
 if 'unfinished loader initializer context' not in out or 'THREAD_MIDDLE_INIT_BEGIN' in out:raise ValueError('Abandoned initializer did not stop')
 report={'kind':'actual-ARM-on-demand-DSO-concurrent-initialization','same_original_failing_objects':True,'before':record,'outputs':outputs,'abandoned_initializer':{'sha256':digest_file(abandoned),'output':out,'exit_status':80},'runtime_sha256':digest_file(rt),'on_demand_group_serialization_actual_yields':True,'same_context_reentrant_lookup':True,'new_ELF_file_loading':False,'memory_unmapping':False,'preemption':False,'QNX':False,'Qt':False,'factory_SYNC':False,'source_sha256':{str(p.relative_to(ROOT)):digest_file(p) for p in [*[ROOT/'emulation/compat'/n for n in ['runtime.c','modules.c','threads.c','dl.c','dlopen_init_thread_leaf.c','dlopen_init_thread_middle.c','dlopen_init_thread_probe.c']],Path(__file__)]}};atomic_json(ex.t.root/'dlopen-init-threads-qualification.json',report);return report
if __name__=='__main__':print(json.dumps(after() if '--after' in sys.argv else before(),indent=2))
