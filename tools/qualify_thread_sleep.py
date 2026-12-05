#!/usr/bin/env python3
"""Actual ARM sleep waits must preserve elapsed time and cooperative progress."""
import json,shutil,sys
from pathlib import Path
from qualify_mutexes import prepare as thread_prepare
from syncscan.package import ROOT
from syncscan.packages import digest_file
from syncscan.integrity import atomic_json
def prepare():
 ex,unused=thread_prepare();source=ROOT/'emulation/compat/thread_sleep_probe.c';shutil.copyfile(source,ex.folder/source.name);return ex,source
def runtime(ex,enabled):
 rt=ex.folder/('thread-sleep-runtime.elf' if enabled else 'thread-sleep-before-runtime.elf');ex.t.command([*ex.flags,'-static','-Wl,--build-id=none','-Wl,-T,runtime.ld','start.S','runtime.c','threads.S','-DSS_COMPAT_SERVICES','-DSS_COMPAT_THREADS',*(['-DSS_COMPAT_THREAD_SLEEP'] if enabled else []),'-o',rt],ex.folder,'thread-sleep-runtime-'+str(enabled),seconds=30);return rt
def before():
 ex,source=prepare();p=ex.program(ex.folder/source.name,'thread-sleep-client');out=ex.execute(p,runtime(ex,False),42,'thread-sleep-before')
 if 'SS_ARM_SLEEP_STARVED_PEER:0:0' not in out:raise ValueError('Actual wait starvation absent')
 record={'kind':'actual-ARM-counter-wait-peer-starvation','program_sha256':digest_file(p),'source_sha256':digest_file(source),'output':out,'QNX':False};atomic_json(ex.t.root/'thread-sleep-before.json',record);return record
def after():
 ex,source=prepare();record=json.loads((ex.t.root/'thread-sleep-before.json').read_text());p=ex.folder/'thread-sleep-client.elf'
 if digest_file(p)!=record['program_sha256'] or digest_file(source)!=record['source_sha256']:raise ValueError('Frozen sleep caller changed')
 rt=runtime(ex,True);ex.owned[p]=digest_file(p);outputs=[]
 for i in range(3):
  out=ex.execute(p,rt,0,'thread-sleep-after-'+str(i))
  if 'SS_ARM_REAL_SLEEP_DELAY_PEER_PROGRESS_ERRNO_AND_LIMITS_PASS:' not in out:raise ValueError('Actual cooperative waits absent')
  outputs.append(out)
 report={'kind':'actual-ARM-cooperative-counter-based-sleep','same_original_failing_caller':True,'before':record,'outputs':outputs,'runtime_sha256':digest_file(rt),'actual_elapsed_time_and_peer_progress':True,'one_second_reference_duration_limit':True,'cancellation_signals_preemption':False,'QNX':False,'Qt':False,'factory_SYNC':False,'source_sha256':{str(p.relative_to(ROOT)):digest_file(p) for p in [source,ROOT/'emulation/compat/services.c',ROOT/'emulation/compat/runtime.c',ROOT/'emulation/compat/threads.c',Path(__file__)]}};atomic_json(ex.t.root/'thread-sleep-qualification.json',report);return report
if __name__=='__main__':print(json.dumps(after() if '--after' in sys.argv else before(),indent=2))
