#!/usr/bin/env python3
"""Actual ARM per-context cancellation-control state; no request or delivery API."""
import json, shutil, sys
from pathlib import Path
from qualify_mutexes import prepare as base_prepare
from syncscan.package import ROOT
from syncscan.packages import digest_file
from syncscan.integrity import atomic_json

def prepare():
    ex, _ = base_prepare()
    src = ROOT/'emulation/compat/cancel_state_probe.c'
    shutil.copyfile(src, ex.folder/src.name)
    return ex, src

def runtime(ex, enabled):
    rt = ex.folder/('cancel-state-runtime.elf' if enabled else 'cancel-state-before-runtime.elf')
    shutil.copyfile(ROOT/'emulation/compat/cancel_state.c',ex.folder/'cancel_state.c')
    ex.t.command([*ex.flags, '-static', '-Wl,--build-id=none', '-Wl,-T,runtime.ld', 'start.S', 'runtime.c', 'threads.S', '-DSS_COMPAT_SERVICES', '-DSS_COMPAT_THREADS', *(['-DSS_COMPAT_CANCEL_STATE'] if enabled else []), '-o', rt], ex.folder, 'cancel-state-runtime-'+str(enabled), seconds=30)
    return rt

def before():
    ex, src = prepare()
    p = ex.program(ex.folder/src.name, 'cancel-state-client')
    output = ex.execute(p, runtime(ex, False), 80, 'cancel-state-before')
    if 'pthread_testcancelSS_COMPAT_REJECT:unsupported import' not in output:
        raise ValueError('Actual missing cancellation-test entry not observed')
    report = {'kind': 'actual-ARM-cancel-state-entry-refusal', 'program_sha256': digest_file(p), 'source_sha256': digest_file(src), 'output': output, 'Qt': False, 'QNX': False}
    atomic_json(ex.t.root/'cancel-state-before.json', report)
    return report

def after():
    ex, src = prepare()
    record = json.loads((ex.t.root/'cancel-state-before.json').read_text())
    p = ex.folder/'cancel-state-client.elf'
    if digest_file(p)!=record['program_sha256'] or digest_file(src)!=record['source_sha256']:
        raise ValueError('Frozen native TLS client changed')
    rt = runtime(ex, True); ex.owned[p] = digest_file(p)
    outputs = [ex.execute(p, rt, 0, 'cancel-state-after-'+str(i)) for i in range(3)]
    if not all('SS_ARM_CANCEL_CONTROL_REAL_STATE_ISOLATION_REUSE_REFUSAL_PASS_NO_REQUEST_API' in s for s in outputs):
        raise ValueError('TLS isolation/lifetime not established')
    report = {'kind':'actual-ARM-observed-native-TLS-access-subset', 'same_original_failing_caller':True, 'before':record, 'outputs':outputs, 'program_sha256':digest_file(p), 'runtime_sha256':digest_file(rt), 'scope':'Per-context cancellation-control state only; no request API, pending injection, delivery or unwinding', 'Qt':False, 'QNX':False, 'source_sha256':{str(p.relative_to(ROOT)):digest_file(p) for p in [src, ROOT/'emulation/compat/runtime.c', ROOT/'emulation/compat/threads.c',ROOT/'emulation/compat/cancel_state.c', Path(__file__)]}}
    atomic_json(ex.t.root/'cancel-state-qualification.json', report)
    return report

if __name__=='__main__':
    print(json.dumps(after() if '--after' in sys.argv else before(), indent=2))
