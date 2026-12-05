#!/usr/bin/env python3
"""Actual ARM self-thread names, bounds, generation reuse and authority refusal."""
import json, shutil, sys
from pathlib import Path
from qualify_mutexes import prepare as base_prepare
from syncscan.package import ROOT
from syncscan.packages import digest_file
from syncscan.integrity import atomic_json

def prepare():
    ex, _ = base_prepare()
    src = ROOT/'emulation/compat/thread_names_probe.c'
    shutil.copyfile(src, ex.folder/src.name)
    return ex, src

def runtime(ex, enabled):
    rt = ex.folder/('thread-names-runtime.elf' if enabled else 'thread-names-before-runtime.elf')
    shutil.copyfile(ROOT/'emulation/compat/thread_names.c',ex.folder/'thread_names.c')
    ex.t.command([*ex.flags, '-static', '-Wl,--build-id=none', '-Wl,-T,runtime.ld', 'start.S', 'runtime.c', 'threads.S', '-DSS_COMPAT_SERVICES', '-DSS_COMPAT_THREADS', *(['-DSS_COMPAT_THREAD_NAMES'] if enabled else []), '-o', rt], ex.folder, 'thread-names-runtime-'+str(enabled), seconds=30)
    return rt

def before():
    ex, src = prepare()
    p = ex.program(ex.folder/src.name, 'thread-names-client')
    output = ex.execute(p, runtime(ex, False), 80, 'thread-names-before')
    if 'pthread_setname_npSS_COMPAT_REJECT:unsupported import' not in output:
        raise ValueError('Actual missing thread-name entry not observed')
    report = {'kind': 'actual-ARM-thread-names-entry-refusal', 'program_sha256': digest_file(p), 'source_sha256': digest_file(src), 'output': output, 'Qt': False, 'QNX': False}
    atomic_json(ex.t.root/'thread-names-before.json', report)
    return report

def after():
    ex, src = prepare()
    record = json.loads((ex.t.root/'thread-names-before.json').read_text())
    p = ex.folder/'thread-names-client.elf'
    if digest_file(p)!=record['program_sha256'] or digest_file(src)!=record['source_sha256']:
        raise ValueError('Frozen native TLS client changed')
    rt = runtime(ex, True); ex.owned[p] = digest_file(p)
    outputs = [ex.execute(p, rt, 0, 'thread-names-after-'+str(i)) for i in range(3)]
    if not all('SS_ARM_THREAD_NAMES_REAL_STATE_GENERATION_CLEAR_BOUNDS_AUTHORITY_PASS' in s for s in outputs):
        raise ValueError('TLS isolation/lifetime not established')
    report = {'kind':'actual-ARM-observed-native-TLS-access-subset', 'same_original_failing_caller':True, 'before':record, 'outputs':outputs, 'program_sha256':digest_file(p), 'runtime_sha256':digest_file(rt), 'scope':'Self-only reference names,64-byte budget; no host names or cross-context authority', 'Qt':False, 'QNX':False, 'source_sha256':{str(p.relative_to(ROOT)):digest_file(p) for p in [src, ROOT/'emulation/compat/runtime.c', ROOT/'emulation/compat/threads.c',ROOT/'emulation/compat/thread_names.c', Path(__file__)]}}
    atomic_json(ex.t.root/'thread-names-qualification.json', report)
    return report

if __name__=='__main__':
    print(json.dumps(after() if '--after' in sys.argv else before(), indent=2))
