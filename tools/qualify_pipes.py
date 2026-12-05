#!/usr/bin/env python3
"""Actual ARM bounded pipe/select execution, using a private reference ABI."""
import json,shutil,sys
from pathlib import Path
from qualify_mutexes import prepare as base_prepare
from syncscan.integrity import atomic_json
from syncscan.package import ROOT
from syncscan.packages import digest_file

def prepare():
    ex,_=base_prepare();src=ROOT/'emulation/compat/pipe_probe.c'
    for name in [src.name,'pipes_api.h']:shutil.copyfile(ROOT/'emulation/compat'/name,ex.folder/name)
    return ex,src

def runtime(ex,enabled):
    rt=ex.folder/('pipes-runtime.elf' if enabled else 'pipes-before-runtime.elf')
    if enabled:shutil.copyfile(ROOT/'emulation/compat/pipes.c',ex.folder/'pipes.c')
    ex.t.command([*ex.flags,'-static','-Wl,--build-id=none','-Wl,-T,runtime.ld','start.S','runtime.c','threads.S','-DSS_COMPAT_SERVICES','-DSS_COMPAT_THREADS',*(['-DSS_COMPAT_PIPES'] if enabled else []),'-o',rt],ex.folder,'pipes-runtime-'+str(enabled),seconds=30);return rt

def before():
    ex,src=prepare();p=ex.program(ex.folder/src.name,'pipe-client');out=ex.execute(p,runtime(ex,False),80,'pipe-before')
    if 'SS_COMPAT_REJECT:unsupported import' not in out:raise ValueError('Actual missing pipe/readiness import absent')
    record={'kind':'actual-ARM-pipe-first-import-failure','program_sha256':digest_file(p),'source_sha256':digest_file(src),'header_sha256':digest_file(ROOT/'emulation/compat/pipes_api.h'),'output':out};atomic_json(ex.t.root/'pipes-before.json',record);return record

def after():
    ex,src=prepare();record=json.loads((ex.t.root/'pipes-before.json').read_text());p=ex.folder/'pipe-client.elf'
    if digest_file(p)!=record['program_sha256'] or digest_file(src)!=record['source_sha256'] or digest_file(ROOT/'emulation/compat/pipes_api.h')!=record['header_sha256']:raise ValueError('Frozen pipe caller changed')
    rt=runtime(ex,True);ex.owned[p]=digest_file(p);outputs=[ex.execute(p,rt,0,'pipe-after-'+str(i)) for i in range(3)]
    if not all('SS_ARM_REAL_PIPE_FIFO_BLOCKING_SELECT_EOF_ATOMICITY_GENERATION_TIMEOUT_PASS' in s for s in outputs):raise ValueError('Actual FIFO/readiness/lifetime behavior absent')
    report={'kind':'actual-ARM-pipe-and-select-execution','before':record,'same_original_failing_caller':True,'outputs':outputs,'program_sha256':digest_file(p),'runtime_sha256':digest_file(rt),'native_QNX_fd_and_flag_ABI':False,'SIGPIPE_delivery':False,'resource_manager_protocol':False,'QNX':False,'factory':False,'source_sha256':{str(p.relative_to(ROOT)):digest_file(p) for p in [src,ROOT/'emulation/compat/pipes_api.h',ROOT/'emulation/compat/pipes.c',ROOT/'emulation/compat/runtime.c',Path(__file__)]}};atomic_json(ex.t.root/'pipes-qualification.json',report);return report

if __name__=='__main__':print(json.dumps(after() if '--after' in sys.argv else before(),indent=2))
