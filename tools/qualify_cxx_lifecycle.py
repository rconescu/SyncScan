#!/usr/bin/env python3
"""Actual compiler-emitted ARM C++ lifecycle required by observed Qt imports.
No proprietary runtime/headers or fabricated exception-unwind support.
"""
import json,shutil,sys
from pathlib import Path
from qualify_runtime_services import RuntimeExperiment
from syncscan.package import ROOT
from syncscan.packages import digest_file
from syncscan.integrity import atomic_json
from syncscan.elf_dynamic import dynamic_view,observed_symbols
APIS=['__aeabi_atexit','__cxa_atexit','__cxa_finalize','__cxa_guard_acquire','__cxa_guard_release','__cxa_guard_abort','__cxa_pure_virtual']
def prepare():
 ex=RuntimeExperiment();source=ROOT/'emulation/compat/cxx_lifecycle_probe.cpp';shutil.copyfile(source,ex.folder/source.name)
 asm=ex.folder/'cxx-import.S';asm.write_text('.text\n'+''.join('.global '+n+'\n.type '+n+',%function\n'+n+':\n udf #0\n.size '+n+',.-'+n+'\n' for n in APIS));view=ex.folder/'libsyncscan-cxx.so.1';ex.t.command([*ex.flags,'-shared','-Wl,-soname,libsyncscan-cxx.so.1',asm,'-o',view],ex.folder,'cxx-import-view',seconds=30)
 return ex,source,view
def program(ex,source,view,name,variant=None):
 flags=[str(x) for x in ex.flags];flags[0]=str(ex.prefix/'bin'/(ex.t.target+'-g++'));flags[flags.index('-std=c99')]='-std=c++11';obj=ex.folder/(name+'.o')
 ex.t.command([*flags,'-fno-exceptions','-fno-rtti','-fuse-cxa-atexit',*(['-D'+variant] if variant else []),'-c',ex.folder/source.name,'-o',obj],ex.folder,'cxx-compile-'+name,seconds=30)
 return ex.program(obj,name,[view])
def before():
 ex,source,view=prepare();p=program(ex,source,view,'cxx-lifecycle');out=ex.execute(p,ex.runtime(True),80,'cxx-lifecycle-before')
 if 'unsupported import' not in out:raise ValueError('Actual missing C++ runtime interface absent')
 record={'kind':'actual-ARM-CXX-lifecycle-first-import-failure','program_sha256':digest_file(p),'source_sha256':digest_file(source),'imports':observed_symbols(dynamic_view(p.read_bytes()))['imports'],'output':out,'QNX':False,'Qt':False};atomic_json(ex.t.root/'cxx-lifecycle-before.json',record);return record
def after():
 ex,source,view=prepare();record=json.loads((ex.t.root/'cxx-lifecycle-before.json').read_text());p=ex.folder/'cxx-lifecycle.elf'
 if digest_file(p)!=record['program_sha256'] or digest_file(source)!=record['source_sha256']:raise ValueError('Frozen C++ caller changed')
 shutil.copyfile(ROOT/'emulation/compat/cxx.c',ex.folder/'cxx.c');ex.flags+=['-DSS_COMPAT_CXX'];rt=ex.runtime(True);ex.flags.pop();ex.owned[p]=digest_file(p);outputs=[]
 for i in range(3):
  out=ex.execute(p,rt,0,'cxx-lifecycle-after-'+str(i))
  if 'SS_ARM_CXX_CONSTRUCT_GUARD_DSO_FINALIZE_AND_EXIT_ORDER_PASS' not in out:raise ValueError('Actual C++ lifecycle order absent')
  outputs.append(out)
 negatives={}
 for variant,code,reason in [('SS_CXX_RECURSIVE',80,'recursive C++ static initialization'),('SS_CXX_PURE_VIRTUAL',134,'SS_COMPAT_ABORT_NO_SIGNAL_DELIVERY')]:
  candidate=program(ex,source,view,variant.lower(),variant);out=ex.execute(candidate,rt,code,variant.lower())
  if reason not in out or 'SS_ARM_CXX_CONSTRUCT_GUARD_DSO_FINALIZE_AND_EXIT_ORDER_PASS' in out:raise ValueError('Unsupported C++ behavior did not terminate')
  negatives[variant]={'sha256':digest_file(candidate),'output':out,'exit_status':code}
 edge=ROOT/'emulation/compat/cxx_lifecycle_edges.c';shutil.copyfile(edge,ex.folder/edge.name);edges={}
 for variant,code,marker in [('SS_CXX_CAPACITY',0,'SS_CXX_CAPACITY_REAL_CALLBACKS_REUSE_PASS'),('SS_CXX_REENTRANT',0,'SS_CXX_REENTRANT_FINALIZE_ONCE_AND_C_ATEXIT_PASS'),('SS_CXX_INVALID_GUARD',80,'C++ guard state')]:
  ex.flags+=['-D'+variant];candidate=ex.program(ex.folder/edge.name,variant.lower(),[view]);ex.flags.pop();out=ex.execute(candidate,rt,code,variant.lower())
  if marker not in out:raise ValueError('C++ lifecycle edge behavior absent: '+variant)
  edges[variant]={'sha256':digest_file(candidate),'output':out,'exit_status':code}
 report={'kind':'actual-ARM-CXX-single-context-lifecycle','same_original_failing_caller':True,'before':record,'outputs':outputs,'negative_controls':negatives,'edge_cases':edges,'program_sha256':digest_file(p),'runtime_sha256':digest_file(rt),'exceptions_implemented':False,'RTTI_implemented':False,'multithreaded_guard_implemented':False,'QNX':False,'Qt':False,'source_sha256':{str(p.relative_to(ROOT)):digest_file(p) for p in [source,edge,ROOT/'emulation/compat/cxx.c',ROOT/'emulation/compat/runtime.c',ROOT/'tools/qualify_runtime_services.py',Path(__file__)]}};atomic_json(ex.t.root/'cxx-lifecycle-qualification.json',report);return report
if __name__=='__main__':print(json.dumps(after() if '--after' in sys.argv else before(),indent=2))
