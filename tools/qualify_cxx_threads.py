#!/usr/bin/env python3
"""Real C++ shared-static initialization under cooperative ARM contention."""
import json,shutil,sys
from pathlib import Path
from qualify_cxx_lifecycle import prepare,program
from syncscan.package import ROOT
from syncscan.packages import digest_file
from syncscan.integrity import atomic_json
def setup():
 ex,unused,view=prepare();source=ROOT/'emulation/compat/cxx_thread_probe.cpp';shutil.copyfile(source,ex.folder/source.name)
 for n in ['threads.c','threads.S']:shutil.copyfile(ROOT/'emulation/compat'/n,ex.folder/n)
 return ex,source,view
def runtime(ex):
 rt=ex.folder/'cxx-thread-runtime.elf';ex.t.command([*ex.flags,'-static','-Wl,--build-id=none','-Wl,-T,runtime.ld','start.S','runtime.c','threads.S','-DSS_COMPAT_SERVICES','-DSS_COMPAT_THREADS','-DSS_COMPAT_CXX','-DSS_COMPAT_THREAD_CXX','-o',rt],ex.folder,'cxx-thread-runtime',seconds=30);return rt
def before():
 ex,source,view=setup();p=program(ex,source,view,'cxx-thread-client');rt=runtime(ex);out=ex.execute(p,rt,80,'cxx-thread-before');saved=ex.folder/'cxx-thread-before-runtime.elf';shutil.copyfile(rt,saved)
 if 'recursive C++ static initialization' not in out:raise ValueError('Actual single-context guard failure under contention absent')
 record={'kind':'actual-ARM-CXX-single-context-guard-contention-failure','program_sha256':digest_file(p),'source_sha256':digest_file(source),'runtime_sha256':digest_file(saved),'output':out,'QNX':False};atomic_json(ex.t.root/'cxx-threads-before.json',record);return record
def after():
 ex,source,view=setup();record=json.loads((ex.t.root/'cxx-threads-before.json').read_text());p=ex.folder/'cxx-thread-client.elf'
 if digest_file(p)!=record['program_sha256'] or digest_file(source)!=record['source_sha256']:raise ValueError('Frozen multi-context C++ caller changed')
 rt=runtime(ex);ex.owned[p]=digest_file(p);outputs=[]
 for i in range(3):
  out=ex.execute(p,rt,0,'cxx-thread-after-'+str(i))
  if not all(s in out for s in ['SS_ARM_CXX_THREADS_SHARED_STATIC_CALLS_PASS','SS_ARM_CXX_THREADS_ONE_SHARED_CONSTRUCTOR_AND_DESTRUCTOR_PASS']):raise ValueError('Actual C++ shared-static lifecycle absent')
  outputs.append(out)
 variants={}
 for name,reason in [('SS_CXX_THREAD_RECURSIVE','recursive C++ static initialization'),('SS_CXX_THREAD_ABANDONED','unfinished C++ initializer context')]:
  candidate=program(ex,source,view,name.lower(),name);out=ex.execute(candidate,rt,80,name.lower())
  if reason not in out or 'SS_ARM_CXX_THREADS_ONE_SHARED_CONSTRUCTOR_AND_DESTRUCTOR_PASS' in out:raise ValueError('Unsafe C++ initialization did not refuse')
  variants[name]={'sha256':digest_file(candidate),'output':out}
 edges={};edge=ROOT/'emulation/compat/cxx_thread_edges.c';shutil.copyfile(edge,ex.folder/edge.name)
 for variant,code,reason in [('',0,'SS_ARM_CXX_GUARD_ABORT_RETRY_AND_CAPACITY_REUSE_PASS'),('SS_CXX_GUARD_CAPACITY',80,'C++ guard owner capacity'),('SS_CXX_GUARD_READONLY',80,'C++ guard address'),('SS_CXX_GUARD_MMIO',80,'C++ guard address'),('SS_CXX_GUARD_WRONG_OWNER',80,'C++ guard owner state')]:
  ex.flags+=(['-D'+variant] if variant else []);candidate=ex.program(ex.folder/edge.name,variant.lower() or 'cxx-guard-reuse',[view]);ex.flags=ex.flags[:-1] if variant else ex.flags
  out=ex.execute(candidate,rt,code,'cxx-thread-edge-'+(variant or 'reuse'))
  if reason not in out:raise ValueError('C++ guard lifecycle or refusal absent: '+variant)
  edges[variant or 'reuse']={'sha256':digest_file(candidate),'output':out,'exit_status':code}
 report={'kind':'actual-ARM-CXX-cooperative-shared-static-lifecycle','same_original_failing_caller':True,'before':record,'outputs':outputs,'negative_controls':variants,'guard_edges':edges,'program_sha256':digest_file(p),'runtime_sha256':digest_file(rt),'exceptions_RTTI_thread_local_destructors':False,'preemption':False,'QNX':False,'Qt':False,'graphics_threading':False,'source_sha256':{str(p.relative_to(ROOT)):digest_file(p) for p in [source,edge,ROOT/'emulation/compat/cxx.c',ROOT/'emulation/compat/threads.c',ROOT/'emulation/compat/runtime.c',Path(__file__)]}};atomic_json(ex.t.root/'cxx-threads-qualification.json',report);return report
if __name__=='__main__':print(json.dumps(after() if '--after' in sys.argv else before(),indent=2))
