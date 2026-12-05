#!/usr/bin/env python3
"""Actual same ARM caller before/after allocation algorithm correction."""
import json,shutil,sys,subprocess,hashlib
from qualify_runtime_services import RuntimeExperiment
from syncscan.package import ROOT
from syncscan.packages import digest_file
from syncscan.integrity import atomic_json

def qualify(before=False):
 ex=RuntimeExperiment();shutil.copyfile(ROOT/'emulation/compat/heap_probe.c',ex.folder/'heap_probe.c');view=ex.folder/'libheap-clock.so.1';assembly=ex.folder/'heap-clock.S';assembly.write_text('.text\n.global ss_compat_milliseconds\n.type ss_compat_milliseconds,%function\nss_compat_milliseconds:\n udf #0\n.size ss_compat_milliseconds,.-ss_compat_milliseconds\n');ex.t.command([*ex.flags,'-shared','-Wl,-soname,libheap-clock.so.1',assembly,'-o',view],ex.folder,'heap-clock-view',seconds=30)
 program=ex.folder/'heap-client-frozen.elf'
 if before:
  built=ex.program(ex.folder/'heap_probe.c','heap-client',[view]);shutil.copyfile(built,program);ex.owned[program]=digest_file(program)
  old=subprocess.check_output(['git','show','788bfbe:emulation/compat/runtime.c'],cwd=ROOT)
  if hashlib.sha256(old).hexdigest()!='4ade11a4f6909528200bd88b831ebc0d6c45f0619f6cf4b6dddaaf3a5e03e5a0':raise ValueError('Pinned own baseline allocator changed')
  (ex.folder/'heap-baseline.c').write_bytes(old);runtime=ex.folder/'heap-baseline.elf'
  ex.t.command([*ex.flags,'-static','-Wl,--build-id=none','-Wl,-T,runtime.ld','start.S','heap-baseline.c','-DSS_COMPAT_SERVICES','-o',runtime],ex.folder,'heap-baseline-build',seconds=30)
 else:
  old=json.loads((ex.t.root/'heap-before.json').read_text())
  if digest_file(program)!=old['program_sha256']:raise ValueError('Frozen allocator caller changed')
  ex.owned[program]=digest_file(program);runtime=ex.runtime(True)
 out=ex.execute(program,runtime,0,'heap-before' if before else 'heap-after')
 if 'SS_HEAP_WORKLOAD_PASS' not in out:raise ValueError('Actual allocation workload did not pass')
 report={'kind':'actual-ARM-allocator-workload','phase':'before' if before else 'after','program_sha256':digest_file(program),'runtime_sha256':digest_file(runtime),'output':out,'QNX':False,'factory_SYNC':False}
 if not before:
  old=json.loads((ex.t.root/'heap-before.json').read_text())
  if old['program_sha256']!=report['program_sha256']:raise ValueError('Original allocation caller changed')
  report['same_caller']=True;report['before']=old
  cases={}
  for name in ['DOUBLE_FREE','INTERIOR_FREE','FOREIGN_FREE']:
   ex.flags+=['-DSS_HEAP_'+name];negative=ex.program(ex.folder/'heap_probe.c','heap-negative',[view]);result=ex.execute(negative,runtime,80,'heap-'+name.lower());ex.flags.pop()
   if 'invalid free' not in result or 'SS_HEAP_WORKLOAD_PASS' in result:raise ValueError('Actual invalid free not refused')
   cases[name]=result
  report['actual_negative_callers']=cases
 atomic_json(ex.t.root/('heap-before.json' if before else 'heap-qualification.json'),report);return report
if __name__=='__main__':print(json.dumps(qualify('--before' in sys.argv),indent=2))
