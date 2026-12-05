#!/usr/bin/env python3
"""Actual ARM vector IPC qualification; queued during shared-Mac heavy window."""
import json, shutil, sys
from pathlib import Path
from qualify_mutexes import prepare as base_prepare
from syncscan.integrity import atomic_json
from syncscan.package import ROOT
from syncscan.packages import digest_file

def prepare():
    ex,_=base_prepare();src=ROOT/'emulation/compat/ipc_vector_probe.c'
    for name in [src.name,'ipc.c','ipc_vectors.c']:shutil.copyfile(ROOT/'emulation/compat'/name,ex.folder/name)
    return ex,src

def runtime(ex,enabled):
    rt=ex.folder/('ipc-vectors-runtime.elf' if enabled else 'ipc-vectors-before-runtime.elf')
    ex.t.command([*ex.flags,'-static','-Wl,--build-id=none','-Wl,-T,runtime.ld','start.S','runtime.c','threads.S','-DSS_COMPAT_SERVICES','-DSS_COMPAT_THREADS','-DSS_COMPAT_IPC',*(['-DSS_COMPAT_IPC_VECTORS'] if enabled else []),'-o',rt],ex.folder,'ipc-vectors-runtime-'+str(enabled),seconds=30);return rt

def before():
    ex,src=prepare();p=ex.program(ex.folder/src.name,'ipc-vectors-client');out=ex.execute(p,runtime(ex,False),80,'ipc-vectors-before')
    if 'SS_COMPAT_REJECT:unsupported import' not in out:raise ValueError('Actual vector missing import failure absent')
    record={'kind':'actual-ARM-vector-IPC-first-import-failure','program_sha256':digest_file(p),'source_sha256':digest_file(src),'output':out};atomic_json(ex.t.root/'ipc-vectors-before.json',record);return record

def after():
    ex,src=prepare();record=json.loads((ex.t.root/'ipc-vectors-before.json').read_text());p=ex.folder/'ipc-vectors-client.elf'
    if digest_file(p)!=record['program_sha256'] or digest_file(src)!=record['source_sha256']:raise ValueError('Frozen vector IPC caller changed')
    rt=runtime(ex,True);ex.owned[p]=digest_file(p);outputs=[ex.execute(p,rt,0,'ipc-vectors-after-'+str(i)) for i in range(3)]
    if not all('SS_ARM_IPC_VECTOR_GATHER_SCATTER_SHORT_REPLY_SNAPSHOT_BOUNDS_PASS' in s for s in outputs):raise ValueError('Actual vector transfer/lifetime behavior absent')
    report={'kind':'actual-ARM-local-scatter-gather-IPC','before':record,'same_original_failing_caller':True,'outputs':outputs,'program_sha256':digest_file(p),'runtime_sha256':digest_file(rt),'reference_IOV_layout_only':True,'QNX':False,'factory':False,'source_sha256':{str(p.relative_to(ROOT)):digest_file(p) for p in [src,ROOT/'emulation/compat/ipc.c',ROOT/'emulation/compat/ipc_vectors.c',ROOT/'emulation/compat/runtime.c',Path(__file__)]}};atomic_json(ex.t.root/'ipc-vectors-qualification.json',report);return report

if __name__=='__main__':print(json.dumps(after() if '--after' in sys.argv else before(),indent=2))
