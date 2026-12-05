#!/usr/bin/env python3
"""Actual ARM opaque thread attributes; no native pthread_attr_t layout claim."""
import json, shutil, sys
from pathlib import Path
from qualify_mutexes import prepare as base_prepare
from syncscan.package import ROOT
from syncscan.packages import digest_file
from syncscan.integrity import atomic_json

def prepare():
    ex, _ = base_prepare()
    src = ROOT / 'emulation/compat/thread_attr_probe.c'
    shutil.copyfile(src, ex.folder / src.name)
    return ex, src

def runtime(ex, enabled):
    out = ex.folder / ('attributes-runtime.elf' if enabled else 'attributes-before-runtime.elf')
    if enabled:
        shutil.copyfile(ROOT / 'emulation/compat/thread_attributes.c', ex.folder / 'thread_attributes.c')
    ex.t.command([*ex.flags, '-static', '-Wl,--build-id=none', '-Wl,-T,runtime.ld', 'start.S', 'runtime.c', 'threads.S', '-DSS_COMPAT_SERVICES', '-DSS_COMPAT_THREADS', *(['-DSS_COMPAT_THREAD_ATTR'] if enabled else []), '-o', out], ex.folder, 'attributes-runtime-' + str(enabled), seconds=30)
    return out

def before():
    ex, src = prepare()
    program = ex.program(ex.folder / src.name, 'attributes-client')
    output = ex.execute(program, runtime(ex, False), 80, 'attributes-before')
    if 'pthread_attr_' not in output or 'SS_COMPAT_REJECT:unsupported import' not in output:
        raise ValueError('Missing attributes failure not observed')
    report = {'kind': 'actual-ARM-attributes-first-import-failure', 'program_sha256': digest_file(program), 'source_sha256': digest_file(src), 'output': output, 'QNX': False}
    atomic_json(ex.t.root / 'attributes-before.json', report)
    return report

def after():
    ex, src = prepare()
    record = json.loads((ex.t.root / 'attributes-before.json').read_text())
    program = ex.folder / 'attributes-client.elf'
    if digest_file(program) != record['program_sha256'] or digest_file(src) != record['source_sha256']:
        raise ValueError('Frozen attributes caller changed')
    rt = runtime(ex, True)
    ex.owned[program] = digest_file(program)
    outputs = [ex.execute(program, rt, 0, 'attributes-after-' + str(i)) for i in range(3)]
    if not all('SS_ARM_THREAD_ATTRIBUTES_REAL_STACK_SIZES_ALIGNMENT_SNAPSHOT_DETACH_REUSE_PASS' in s for s in outputs):
        raise ValueError('Actual stack and attribute behavior not established')
    report = {'kind': 'actual-ARM-thread-attributes-stack-execution', 'same_original_failing_caller': True, 'before': record, 'outputs': outputs, 'program_sha256': digest_file(program), 'runtime_sha256': digest_file(rt), 'stack_limits_bytes': [65536, 1048576], 'alignment': 8, 'opaque_registry_limit': 16, 'hardware_guard_pages': False, 'guard_request_refused': True, 'native_QNX_layout_or_scheduling': False, 'QNX': False, 'source_sha256': {str(p.relative_to(ROOT)): digest_file(p) for p in [src, ROOT/'emulation/compat/thread_attributes.c', ROOT/'emulation/compat/threads.c', ROOT/'emulation/compat/runtime.c', ROOT/'emulation/compat/modules.c', Path(__file__)]}}
    atomic_json(ex.t.root / 'attributes-qualification.json', report)
    return report

if __name__ == '__main__':
    print(json.dumps(after() if '--after' in sys.argv else before(), indent=2))
