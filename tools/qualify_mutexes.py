#!/usr/bin/env python3
"""Actual ARM cooperative contention using public opaque pointer operations.
No QNX mutex data layout, priority inheritance, robust mutex or preemption claim.
"""
import json,shutil,sys
from pathlib import Path
from qualify_runtime_services import RuntimeExperiment
from syncscan.package import ROOT
from syncscan.packages import digest_file
from syncscan.integrity import atomic_json
def prepare():
 ex=RuntimeExperiment();src=ROOT/'emulation/compat/mutex_probe.c';shutil.copyfile(src,ex.folder/src.name)
 for n in ['threads.c','threads.S']:shutil.copyfile(ROOT/'emulation/compat'/n,ex.folder/n)
 return ex,src
def runtime(ex,enabled):
 rt=ex.folder/('mutex-runtime.elf' if enabled else 'mutex-before-runtime.elf');ex.t.command([*ex.flags,'-static','-Wl,--build-id=none','-Wl,-T,runtime.ld','start.S','runtime.c','threads.S','-DSS_COMPAT_SERVICES','-DSS_COMPAT_THREADS',*(['-DSS_COMPAT_THREAD_MUTEX'] if enabled else []),'-o',rt],ex.folder,'mutex-runtime-'+str(enabled),seconds=30);return rt
def before():
 ex,source=prepare();p=ex.program(ex.folder/source.name,'mutex-client');out=ex.execute(p,runtime(ex,False),80,'mutex-before')
 if not any(n+'SS_COMPAT_REJECT:unsupported import' in out for n in ['pthread_mutex_init','pthread_mutex_lock','pthread_mutex_trylock','pthread_mutex_unlock','pthread_mutex_destroy']):raise ValueError('Actual missing mutex import absent')
 record={'kind':'actual-own-ARM-mutex-first-import-failure','program_sha256':digest_file(p),'source_sha256':digest_file(source),'output':out,'QNX':False};atomic_json(ex.t.root/'mutex-before.json',record);return record
def after():
 ex,source=prepare();shutil.copyfile(ROOT/'emulation/compat/mutex.c',ex.folder/'mutex.c');p=ex.folder/'mutex-client.elf';record=json.loads((ex.t.root/'mutex-before.json').read_text())
 if digest_file(p)!=record['program_sha256'] or digest_file(source)!=record['source_sha256']:raise ValueError('Frozen mutex caller changed')
 rt=runtime(ex,True);ex.owned[p]=digest_file(p);outputs=[]
 for i in range(3):
  out=ex.execute(p,rt,0,'mutex-after-'+str(i))
  if 'SS_REAL_ARM_MUTEX_CONTENTION_EXCLUSION_LIFETIME_REFUSALS_PASS' not in out:raise ValueError('Actual mutex exclusion/lifecycle absent')
  outputs.append(out)
 ex.flags+=['-DSS_MUTEX_CAPACITY'];capacity=ex.program(ex.folder/source.name,'mutex-capacity');ex.flags.pop();out=ex.execute(capacity,rt,0,'mutex-capacity')
 if 'SS_COOPERATIVE_MUTEX_CAPACITY_REUSE_PASS' not in out:raise ValueError('Actual mutex capacity/reuse absent')
 report={'kind':'actual-own-ARM-cooperative-mutex-execution','same_original_failing_caller':True,'before':record,'outputs':outputs,'capacity':{'program_sha256':digest_file(capacity),'output':out},'program_sha256':digest_file(p),'runtime_sha256':digest_file(rt),'opaque_object_registry':True,'QNX_mutex_layout':False,'attributes_implemented':False,'preemption':False,'QNX':False,'source_sha256':{str(p.relative_to(ROOT)):digest_file(p) for p in [source,ROOT/'emulation/compat/mutex.c',ROOT/'emulation/compat/runtime.c',Path(__file__)]}};atomic_json(ex.t.root/'mutex-qualification.json',report);return report
if __name__=='__main__':print(json.dumps(after() if '--after' in sys.argv else before(),indent=2))
