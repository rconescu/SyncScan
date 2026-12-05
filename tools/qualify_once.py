#!/usr/bin/env python3
"""Real one-time initialization under cooperative ARM context contention."""
import json,shutil,sys
from pathlib import Path
from qualify_mutexes import prepare as thread_prepare
from syncscan.package import ROOT
from syncscan.packages import digest_file
from syncscan.integrity import atomic_json
def prepare():
 ex,unused=thread_prepare();source=ROOT/'emulation/compat/once_probe.c';shutil.copyfile(source,ex.folder/source.name);return ex,source
def runtime(ex,enabled):
 rt=ex.folder/('once-runtime.elf' if enabled else 'once-before-runtime.elf')
 if enabled:shutil.copyfile(ROOT/'emulation/compat/once.c',ex.folder/'once.c')
 ex.t.command([*ex.flags,'-static','-Wl,--build-id=none','-Wl,-T,runtime.ld','start.S','runtime.c','threads.S','-DSS_COMPAT_SERVICES','-DSS_COMPAT_THREADS',*(['-DSS_COMPAT_THREAD_ONCE'] if enabled else []),'-o',rt],ex.folder,'once-runtime-'+str(enabled),seconds=30);return rt
def before():
 ex,source=prepare();p=ex.program(ex.folder/source.name,'once-client');out=ex.execute(p,runtime(ex,False),80,'once-before')
 if 'pthread_onceSS_COMPAT_REJECT:unsupported import' not in out:raise ValueError('Actual missing once API absent')
 record={'kind':'actual-ARM-once-first-import-failure','program_sha256':digest_file(p),'source_sha256':digest_file(source),'output':out,'QNX':False};atomic_json(ex.t.root/'once-before.json',record);return record
def after():
 ex,source=prepare();record=json.loads((ex.t.root/'once-before.json').read_text());p=ex.folder/'once-client.elf'
 if digest_file(p)!=record['program_sha256'] or digest_file(source)!=record['source_sha256']:raise ValueError('Frozen once caller changed')
 rt=runtime(ex,True);ex.owned[p]=digest_file(p);outputs=[]
 for i in range(3):
  out=ex.execute(p,rt,0,'once-after-'+str(i))
  if 'SS_ARM_ONCE_TWO_CONTEXTS_ONE_REAL_INITIALIZER_AND_NESTED_INIT_PASS' not in out:raise ValueError('Real concurrent once initialization absent')
  outputs.append(out)
 variants={}
 for name,code,reason in [('SS_ONCE_RECURSIVE',80,'recursive once initialization'),('SS_ONCE_ABANDONED',80,'unfinished once initializer context'),('SS_ONCE_BAD_STATE',0,'SS_ARM_ONCE_INVALID_STATE_REFUSED_PASS')]:
  ex.flags+=['-D'+name];candidate=ex.program(ex.folder/source.name,name.lower());ex.flags.pop();out=ex.execute(candidate,rt,code,name.lower())
  if reason not in out:raise ValueError('Unsafe once behavior did not refuse')
  variants[name]={'sha256':digest_file(candidate),'output':out,'exit_status':code}
 report={'kind':'actual-ARM-cooperative-once-initialization','same_original_failing_caller':True,'before':record,'outputs':outputs,'negative_controls':variants,'runtime_sha256':digest_file(rt),'own_zero_initialized_word_profile':True,'QNX_object_layout':False,'preemption_cancellation_signals':False,'QNX':False,'Qt':False,'source_sha256':{str(p.relative_to(ROOT)):digest_file(p) for p in [source,ROOT/'emulation/compat/once.c',ROOT/'emulation/compat/threads.c',ROOT/'emulation/compat/runtime.c',Path(__file__)]}};atomic_json(ex.t.root/'once-qualification.json',report);return report
if __name__=='__main__':print(json.dumps(after() if '--after' in sys.argv else before(),indent=2))
