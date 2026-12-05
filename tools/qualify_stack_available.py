#!/usr/bin/env python3
"""Actual ARM SP-based stack capacity required by retained Qt's alloca path."""
import json,shutil,sys
from pathlib import Path
from qualify_thread_attributes import prepare as base_prepare
from syncscan.package import ROOT
from syncscan.packages import digest_file
from syncscan.integrity import atomic_json

def prepare():
 ex,_=base_prepare();src=ROOT/'emulation/compat/stack_available_probe.c';shutil.copyfile(src,ex.folder/src.name);shutil.copyfile(ROOT/'emulation/compat/thread_attributes.c',ex.folder/'thread_attributes.c');return ex,src

def runtime(ex,enabled):
 rt=ex.folder/('stack-available-runtime.elf' if enabled else 'stack-available-before-runtime.elf');ex.t.command([*ex.flags,'-static','-Wl,--build-id=none','-Wl,-T,runtime.ld','start.S','runtime.c','threads.S','-DSS_COMPAT_SERVICES','-DSS_COMPAT_THREADS','-DSS_COMPAT_THREAD_ATTR',*(['-DSS_COMPAT_STACK_AVAIL'] if enabled else []),'-o',rt],ex.folder,'stack-available-runtime-'+str(enabled),seconds=30);return rt

def before():
 ex,src=prepare();p=ex.program(ex.folder/src.name,'stack-available-client');out=ex.execute(p,runtime(ex,False),80,'stack-available-before')
 if '__stackavailSS_COMPAT_REJECT:unsupported import' not in out:raise ValueError('Actual missing stack query not observed')
 record={'program_sha256':digest_file(p),'source_sha256':digest_file(src),'output':out};atomic_json(ex.t.root/'stack-available-before.json',record);return record

def after():
 ex,src=prepare();p=ex.folder/'stack-available-client.elf';record=json.loads((ex.t.root/'stack-available-before.json').read_text())
 if digest_file(p)!=record['program_sha256'] or digest_file(src)!=record['source_sha256']:raise ValueError('Frozen stack caller changed')
 ex.owned[p]=digest_file(p);rt=runtime(ex,True);outputs=[ex.execute(p,rt,0,'stack-available-after-'+str(i)) for i in range(3)]
 if not all('SS_ARM_MEASURED_STACK_AVAIL_ROOT_WORKER_DEPTH_CANARIES_REUSE_PASS' in s for s in outputs):raise ValueError('Actual per-context stack measurement absent')
 report={'kind':'actual-ARM-measured-stack-availability','before':record,'outputs':outputs,'runtime_sha256':digest_file(rt),'protected_pages':False,'QNX':False,'source_sha256':{str(p.relative_to(ROOT)):digest_file(p) for p in [ROOT/'emulation/compat'/n for n in ['runtime.c','threads.c','thread_attributes.c','stack_available_probe.c']]+[Path(__file__)]}};atomic_json(ex.t.root/'stack-available-qualification.json',report);return report
if __name__=='__main__':print(json.dumps(after() if '--after' in sys.argv else before(),indent=2))
