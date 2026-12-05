#!/usr/bin/env python3
"""Actual ARM condition waits against independently authored cooperative services."""
import json,shutil,sys
from pathlib import Path
from qualify_mutexes import prepare as mutex_prepare
from syncscan.package import ROOT
from syncscan.packages import digest_file
from syncscan.integrity import atomic_json
def prepare():
 ex,unused=mutex_prepare();source=ROOT/'emulation/compat/condition_probe.c';shutil.copyfile(source,ex.folder/source.name);shutil.copyfile(ROOT/'emulation/compat/mutex.c',ex.folder/'mutex.c');return ex,source
def runtime(ex,enabled):
 out=ex.folder/('condition-runtime.elf' if enabled else 'condition-before-runtime.elf')
 if enabled:shutil.copyfile(ROOT/'emulation/compat/condition.c',ex.folder/'condition.c')
 ex.t.command([*ex.flags,'-static','-Wl,--build-id=none','-Wl,-T,runtime.ld','start.S','runtime.c','threads.S','-DSS_COMPAT_SERVICES','-DSS_COMPAT_THREADS','-DSS_COMPAT_THREAD_MUTEX',*(['-DSS_COMPAT_THREAD_COND'] if enabled else []),'-o',out],ex.folder,'condition-runtime-'+str(enabled),seconds=30);return out
def before():
 ex,source=prepare();p=ex.program(ex.folder/source.name,'condition-client');rt=runtime(ex,False);out=ex.execute(p,rt,80,'condition-before')
 if 'pthread_cond_' not in out or 'unsupported import' not in out:raise ValueError('Actual missing condition service absent')
 record={'kind':'actual-ARM-condition-first-import-failure','program_sha256':digest_file(p),'source_sha256':digest_file(source),'output':out,'QNX':False};atomic_json(ex.t.root/'condition-before.json',record);return record
def after():
 ex,source=prepare();record=json.loads((ex.t.root/'condition-before.json').read_text());p=ex.folder/'condition-client.elf'
 if digest_file(p)!=record['program_sha256'] or digest_file(source)!=record['source_sha256']:raise ValueError('Frozen condition caller changed')
 rt=runtime(ex,True);ex.owned[p]=digest_file(p);outputs=[]
 for i in range(3):
  out=ex.execute(p,rt,0,'condition-after-'+str(i))
  if not all(s in out for s in ['SS_ARM_CONDITION_PRODUCER_CONSUMER_32_ROUNDS_PASS','SS_ARM_CONDITION_SIGNAL_ONE_BROADCAST_AND_REACQUIRE_PASS','SS_ARM_CONDITION_MONOTONIC_REAL_TIMEOUT_AND_REALTIME_REFUSAL_PASS']):raise ValueError('Actual condition lifetime/timeout absent')
  outputs.append(out)
 ex.flags+=['-DSS_COND_CAPACITY'];capacity=ex.program(ex.folder/source.name,'condition-capacity');ex.flags.pop();out=ex.execute(capacity,rt,0,'condition-capacity')
 if 'SS_ARM_CONDITION_CAPACITY_REUSE_PASS' not in out:raise ValueError('Actual resource/refusal control absent')
 report={'kind':'actual-ARM-cooperative-condition-waits','same_original_failing_caller':True,'before':record,'outputs':outputs,'capacity':{'sha256':digest_file(capacity),'output':out},'runtime_sha256':digest_file(rt),'opaque_addresses_not_QNX_layout':True,'explicit_initialization_only':True,'preemption_cancellation_signals':False,'QNX':False,'Qt':False,'source_sha256':{str(p.relative_to(ROOT)):digest_file(p) for p in [source,ROOT/'emulation/compat/condition.c',ROOT/'emulation/compat/mutex.c',ROOT/'emulation/compat/runtime.c',Path(__file__)]}};atomic_json(ex.t.root/'condition-qualification.json',report);return report
if __name__=='__main__':print(json.dumps(after() if '--after' in sys.argv else before(),indent=2))
