#!/usr/bin/env python3
"""Actual ARM self-user event queue and cooperative peer wake; no privileged injection."""
import json,shutil,sys
from pathlib import Path
from qualify_mutexes import prepare as thread_prepare
from syncscan.package import ROOT
from syncscan.packages import digest_file
from syncscan.integrity import atomic_json
def prepare():
 ex,unused=thread_prepare();source=ROOT/'emulation/compat/screen_user_event_probe.c';shutil.copyfile(source,ex.folder/source.name);return ex,source
def runtime(ex,enabled):
 rt=ex.folder/('screen-user-event-runtime.elf' if enabled else 'screen-user-event-before-runtime.elf');ex.t.command([*ex.flags,'-static','-Wl,--build-id=none','-Wl,-T,runtime.ld','start.S','runtime.c','threads.S','-DSS_COMPAT_SERVICES','-DSS_COMPAT_THREADS','-DSS_COMPAT_THREAD_EVENTS',*(['-DSS_COMPAT_SCREEN_USER_EVENTS'] if enabled else []),'-o',rt],ex.folder,'screen-user-event-runtime-'+str(enabled),seconds=30);return rt
def before():
 ex,source=prepare();p=ex.program(ex.folder/source.name,'screen-user-event-client');out=ex.execute(p,runtime(ex,False),80,'screen-user-event-before')
 if 'SS_COMPAT_REJECT:unsupported import' not in out:raise ValueError('Actual missing wait/lifetime protection absent')
 record={'kind':'actual-ARM-Screen-cooperative-wait-and-object-lifetime-failure','program_sha256':digest_file(p),'source_sha256':digest_file(source),'output':out,'QNX':False};atomic_json(ex.t.root/'screen-user-event-before.json',record);return record
def after():
 ex,source=prepare();record=json.loads((ex.t.root/'screen-user-event-before.json').read_text());p=ex.folder/'screen-user-event-client.elf'
 if digest_file(p)!=record['program_sha256'] or digest_file(source)!=record['source_sha256']:raise ValueError('Frozen Screen waiter changed')
 rt=runtime(ex,True);ex.owned[p]=digest_file(p);outputs=[]
 for i in range(3):
  out=ex.execute(p,rt,0,'screen-user-event-after-'+str(i))
  if 'SS_ARM_SCREEN_REAL_SELF_USER_EVENT_SNAPSHOT_FIFO_WAKE_LIFETIME_REFUSALS_PASS' not in out:raise ValueError('Actual Screen wait/peer progress absent')
  outputs.append(out)
 report={'kind':'actual-ARM-Screen-timed-cooperative-wait','same_original_failing_caller':True,'before':record,'outputs':outputs,'runtime_sha256':digest_file(rt),'self_user_event_only':True,'bounded_queue_capacity':63,'busy_event_context_destruction_refused':True,'USB_input_in_this_test':False,'QNX':False,'Qt':False,'factory_SYNC':False,'source_sha256':{str(p.relative_to(ROOT)):digest_file(p) for p in [source,ROOT/'emulation/compat/runtime.c',ROOT/'emulation/compat/services.c',ROOT/'emulation/compat/threads.c',Path(__file__)]}};atomic_json(ex.t.root/'screen-user-event-qualification.json',report);return report
if __name__=='__main__':print(json.dumps(after() if '--after' in sys.argv else before(),indent=2))
