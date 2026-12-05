#!/usr/bin/env python3
"""Actual local ARM message transfer; independently implemented, not Neutrino."""
import json, shutil, sys
from pathlib import Path
from qualify_mutexes import prepare as base_prepare
from syncscan.integrity import atomic_json
from syncscan.package import ROOT
from syncscan.packages import digest_file

def prepare():
    ex,_=base_prepare();src=ROOT/'emulation/compat/ipc_probe.c';shutil.copyfile(src,ex.folder/src.name);return ex,src

def runtime(ex,enabled):
    rt=ex.folder/('ipc-runtime.elf' if enabled else 'ipc-before-runtime.elf')
    if enabled:shutil.copyfile(ROOT/'emulation/compat/ipc.c',ex.folder/'ipc.c')
    ex.t.command([*ex.flags,'-static','-Wl,--build-id=none','-Wl,-T,runtime.ld','start.S','runtime.c','threads.S','-DSS_COMPAT_SERVICES','-DSS_COMPAT_THREADS',*(['-DSS_COMPAT_IPC'] if enabled else []),'-o',rt],ex.folder,'ipc-runtime-'+str(enabled),seconds=30);return rt

def before():
    ex,src=prepare();record=ex.t.root/'ipc-before.json';frozen=ex.folder/'ipc-original-probe.c';p=ex.folder/'ipc-client.elf'
    if record.exists():
        old=json.loads(record.read_text())
        if digest_file(p)!=old['program_sha256'] or digest_file(frozen)!=old['source_sha256']:raise ValueError('Frozen original IPC fixture changed')
        return old
    source=src.read_text();needle='ChannelDestroy(old)!=-1||*__get_errno_ptr()!=22'
    if source.count(needle)!=1:raise ValueError('Explicit original wrong-errno fixture control changed')
    frozen.write_text(source.replace(needle,'ChannelDestroy(old)!=-1||*__get_errno_ptr()!=3'))
    p=ex.program(frozen,'ipc-client');out=ex.execute(p,runtime(ex,False),80,'ipc-before')
    if 'SS_COMPAT_REJECT:unsupported import' not in out:raise ValueError('Actual IPC missing import failure absent')
    report={'kind':'actual-ARM-local-IPC-first-import-failure','program_sha256':digest_file(p),'source_sha256':digest_file(frozen),'output':out,'QNX':False};atomic_json(record,report);return report

def after():
    ex,src=prepare();record=json.loads((ex.t.root/'ipc-before.json').read_text());p=ex.folder/'ipc-client.elf'
    original_source=ex.folder/'ipc-original-probe.c'
    if digest_file(p)!=record['program_sha256'] or digest_file(original_source)!=record['source_sha256']:raise ValueError('Frozen IPC caller changed')
    rt=runtime(ex,True);ex.owned[p]=digest_file(p)
    # Public ChannelDestroy documents EINVAL22, not ESRCH3. Preserve the
    # original mistaken reference fixture and actually observe its failure.
    fixture_failure=ex.execute(p,rt,9,'ipc-original-wrong-destroy-expectation')
    p=ex.program(ex.folder/src.name,'ipc-corrected-client')
    outputs=[ex.execute(p,rt,0,'ipc-after-'+str(i)) for i in range(3)]
    if not all('SS_ARM_REAL_IPC_TWO_CLIENT_PAYLOAD_REPLY_TRUNCATION_ERROR_DESTROY_REUSE_PASS' in s for s in outputs):raise ValueError('Actual payload/reply/failure lifecycle not established')
    report={'kind':'actual-ARM-independent-local-message-IPC','before':record,'same_original_failing_caller':False,'original_fixture_failure':fixture_failure,'fixture_correction':'ChannelDestroy invalid channel must set EINVAL22 per public QNX documentation; original wrong-expectation ELF preserved and actually fails9. Corrected caller otherwise unchanged.','outputs':outputs,'program_sha256':digest_file(p),'runtime_sha256':digest_file(rt),'same_process_only':True,'priority_signals_pulses':False,'kernel_or_resource_manager_compatibility':False,'QNX':False,'factory':False,'source_sha256':{str(p.relative_to(ROOT)):digest_file(p) for p in [src,ROOT/'emulation/compat/ipc.c',ROOT/'emulation/compat/runtime.c',Path(__file__)]}};atomic_json(ex.t.root/'ipc-qualification.json',report);return report

if __name__=='__main__':print(json.dumps(after() if '--after' in sys.argv else before(),indent=2))
