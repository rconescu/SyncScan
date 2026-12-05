#!/usr/bin/env python3
"""Actual cooperative ARM contexts; not QNX, preemption or TCB qualification."""
import json,shutil,sys
from pathlib import Path
from qualify_runtime_services import RuntimeExperiment
from syncscan.package import ROOT
from syncscan.packages import digest_file
from syncscan.integrity import atomic_json
def before():
 ex=RuntimeExperiment();source=ROOT/'emulation/compat/thread_probe.c';shutil.copyfile(source,ex.folder/source.name);p=ex.program(ex.folder/source.name,'thread-client');out=ex.execute(p,ex.runtime(True),80,'thread-before')
 if not any(n+'SS_COMPAT_REJECT:unsupported import' in out for n in ['pthread_self','pthread_create','pthread_join','sched_yield']):raise ValueError('Actual missing execution-context interface absent')
 record={'kind':'actual-owned-ARM-thread-first-import-failure','program_sha256':digest_file(p),'source_sha256':digest_file(source),'output':out,'QNX':False};atomic_json(ex.t.root/'threads-before.json',record);return record
def after():
 ex=RuntimeExperiment();source=ROOT/'emulation/compat/thread_probe.c';record=json.loads((ex.t.root/'threads-before.json').read_text());p=ex.folder/'thread-client.elf'
 if digest_file(p)!=record['program_sha256'] or digest_file(source)!=record['source_sha256']:raise ValueError('Frozen ARM thread caller changed')
 for n in ['threads.c','threads.S']:shutil.copyfile(ROOT/'emulation/compat'/n,ex.folder/n)
 rt=ex.folder/'thread-runtime.elf';ex.t.command([*ex.flags,'-static','-Wl,--build-id=none','-Wl,-T,runtime.ld','start.S','runtime.c','threads.S','-DSS_COMPAT_SERVICES','-DSS_COMPAT_THREADS','-o',rt],ex.folder,'thread-runtime',seconds=30);ex.owned[p]=digest_file(p);outputs=[]
 for i in range(3):
  out=ex.execute(p,rt,0,'thread-after-'+str(i))
  if 'SS_REAL_ARM_STACKS_VFP_FPSCR_KEYS_ERRNO_JOIN_AND_RECLAIM_PASS' not in out:raise ValueError('Actual thread context isolation/lifecycle failed')
  outputs.append(out)
 variants={}
 for name,code,marker in [('SS_THREADS_CAPACITY',0,'SS_REAL_ARM_THREAD_CAPACITY_STALE_REUSE_PASS'),('SS_THREADS_DETACH',0,'SS_REAL_ARM_THREAD_DETACH_ATTRIBUTE_REFUSAL_SELF_JOIN_PASS'),('SS_THREADS_UNSUPPORTED',80,'ThreadCtlSS_COMPAT_REJECT:unsupported import')]:
  ex.flags+=['-D'+name];candidate=ex.program(ex.folder/source.name,name.lower());ex.flags.pop();out=ex.execute(candidate,rt,code,name.lower())
  if marker not in out:raise ValueError('Actual thread failure/boundary control absent: '+name)
  variants[name]={'sha256':digest_file(candidate),'output':out,'exit_status':code}
 report={'kind':'actual-own-cooperative-ARM-context-execution','same_original_failing_caller':True,'before':record,'outputs':outputs,'variants':variants,'program_sha256':digest_file(p),'runtime_sha256':digest_file(rt),'reference_limits':{'contexts_including_main':8,'child_stack_bytes':65536},'preemption':False,'QNX_TCB':False,'QNX':False,'Qt':False,'graphics_threading':False,'source_sha256':{str(p.relative_to(ROOT)):digest_file(p) for p in [ROOT/'emulation/compat'/n for n in ['runtime.c','services.c','pthread_keys.c','threads.c','threads.S','thread_probe.c']]+[Path(__file__)]}};atomic_json(ex.t.root/'threads-qualification.json',report);return report
if __name__=='__main__':print(json.dumps(after() if '--after' in sys.argv else before(),indent=2))
