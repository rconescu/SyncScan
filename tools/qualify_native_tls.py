#!/usr/bin/env python3
"""Own ARM execution of the observed __tls access subset; not QNX or Qt."""
import json, shutil, sys
from pathlib import Path
from qualify_mutexes import prepare as base_prepare
from syncscan.package import ROOT
from syncscan.packages import digest_file
from syncscan.integrity import atomic_json

def prepare():
    ex, _ = base_prepare()
    src = ROOT/'emulation/compat/native_tls_probe.c'
    shutil.copyfile(src, ex.folder/src.name)
    return ex, src

def runtime(ex, enabled):
    rt = ex.folder/('native-tls-runtime.elf' if enabled else 'native-tls-before-runtime.elf')
    ex.t.command([*ex.flags, '-static', '-Wl,--build-id=none', '-Wl,-T,runtime.ld', 'start.S', 'runtime.c', 'threads.S', '-DSS_COMPAT_SERVICES', '-DSS_COMPAT_THREADS', *(['-DSS_COMPAT_THREAD_NATIVE_TLS'] if enabled else []), '-o', rt], ex.folder, 'native-tls-runtime-'+str(enabled), seconds=30)
    return rt

def before():
    ex, src = prepare()
    p = ex.program(ex.folder/src.name, 'native-tls-client')
    output = ex.execute(p, runtime(ex, False), 80, 'native-tls-before')
    if '__tlsSS_COMPAT_REJECT:unsupported import' not in output:
        raise ValueError('Actual missing native TLS entry not observed')
    report = {'kind': 'actual-ARM-native-tls-entry-refusal', 'program_sha256': digest_file(p), 'source_sha256': digest_file(src), 'output': output, 'Qt': False, 'QNX': False}
    atomic_json(ex.t.root/'native-tls-before.json', report)
    return report

def after():
    ex, src = prepare()
    record = json.loads((ex.t.root/'native-tls-before.json').read_text())
    p = ex.folder/'native-tls-client.elf'
    if digest_file(p)!=record['program_sha256'] or digest_file(src)!=record['source_sha256']:
        raise ValueError('Frozen native TLS client changed')
    rt = runtime(ex, True); ex.owned[p] = digest_file(p)
    outputs = [ex.execute(p, rt, 0, 'native-tls-after-'+str(i)) for i in range(3)]
    if not all('SS_ARM_TLS_REAL_CONTEXT_ERRNO_CLEANUP_CHAINS_AND_REUSE_PASS' in s for s in outputs):
        raise ValueError('TLS isolation/lifetime not established')
    report = {'kind':'actual-ARM-observed-native-TLS-access-subset', 'same_original_failing_caller':True, 'before':record, 'outputs':outputs, 'program_sha256':digest_file(p), 'runtime_sha256':digest_file(rt), 'observed_Qt_cleanup_offset':48, 'errno_pointer_offset':8, 'complete_QNX_layout':False, 'ELF_PT_TLS':False, 'cancellation_unwinding':False, 'Qt':False, 'QNX':False, 'source_sha256':{str(p.relative_to(ROOT)):digest_file(p) for p in [src, ROOT/'emulation/compat/runtime.c', ROOT/'emulation/compat/threads.c', Path(__file__)]}}
    atomic_json(ex.t.root/'native-tls-qualification.json', report)
    return report

if __name__=='__main__':
    print(json.dumps(after() if '--after' in sys.argv else before(), indent=2))
