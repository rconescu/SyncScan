#!/usr/bin/env python3
"""Serial, source-bound execution loop for the internal functional reference VM.

Never selected by the installed Simulator. No proprietary code is executed.
Each stage has its own acceptance assertions and receipt; a failure preserves
prior evidence and stops this run rather than manufacturing later passes.
"""
import fcntl
import json
import time
from pathlib import Path

from syncscan.integrity import atomic_json
from syncscan.package import ROOT
from syncscan.packages import digest_file


def qualify():
    from qualify_omap5_components import qualify as components
    from qualify_omap5_qtest import qualify as registers
    from qualify_compat_execution import qualify as compatibility
    from qualify_omap5_display import qualify as display
    from qualify_omap5_linux_boot import qualify as linux

    lab = Path.home() / 'Library/Caches/SyncScanEngineering/omap5-lab'
    lab.mkdir(parents=True, exist_ok=True)
    paths = sorted({
        *ROOT.glob('emulation/qemu/*'), *ROOT.glob('emulation/compat/*'),
        *ROOT.glob('tools/qualify_omap5_*.py'),
        ROOT / 'tools/qualify_compat_execution.py',
        ROOT / 'tools/syncscan/boot_trace.py',
        *ROOT.glob('manager/Sources/RadioEmulation/*.swift'),
        ROOT / 'manager/Sources/RadioBridgeProbe/main.swift',
        *ROOT.glob('core/src/*.c'), *ROOT.glob('core/include/**/*.h'),
        ROOT / 'platforms/qnx/startup.S', ROOT / 'platforms/qnx/startup.c',
        ROOT / 'apps/syncscan/qnx/console.c', ROOT / 'apps/syncscan/qnx/main.c',
        ROOT / 'docs/qnx-executable-qualification.json',
        ROOT / 'docs/qnx-engine-link-qualification.json',
    })
    before = {str(p.relative_to(ROOT)): digest_file(p) for p in paths if p.is_file()}
    report = {
        'kind': 'source-bound-functional-OMAP5-reference-qualification',
        'source_sha256': before, 'stages': {}, 'passed': False,
        'QNX_booted': False, 'Ford_application_executed': False,
        'factory_screens': False, 'FMods_executed': False,
        'physical_qualified': False, 'emulator_finished': False,
    }
    with (lab / 'qualification.lock').open('a') as lock:
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        # All Toolchain instances share one sandbox profile. Never run stages
        # concurrently or mutate hardware while a guest owns it.
        for name, run in (
            ('components', components), ('QTest', registers),
            ('own_ELF_compatibility', lambda: compatibility(emmc=True)),
            ('native_display_bridge', display), ('Linux_reference', linux),
        ):
            start = time.monotonic()
            try:
                receipt = run()
                if name == 'Linux_reference' and not all(receipt[k] for k in (
                    'RFB_to_Linux_HID_actual_event_consumption',
                    'USB_guest_mass_storage_read_verified',
                    'guest_clean_shutdown_qualified',
                )):
                    raise ValueError('Guest input/storage/shutdown acceptance incomplete')
                report['stages'][name] = {
                    'passed': True, 'seconds': round(time.monotonic() - start, 3),
                    'receipt': receipt,
                }
            except Exception as error:
                report['stages'][name] = {
                    'passed': False, 'error': str(error)[:1024],
                    'seconds': round(time.monotonic() - start, 3),
                }
                atomic_json(lab / 'functional-qualification.json', report)
                raise
            atomic_json(lab / 'functional-qualification.json', report)
        after = {str(p.relative_to(ROOT)): digest_file(p) for p in paths if p.is_file()}
        if before != after:
            raise ValueError('Qualification sources changed during execution')
        report['source_unchanged'] = True
        report['passed'] = True
        atomic_json(lab / 'functional-qualification.json', report)
    return report


if __name__ == '__main__':
    result = qualify()
    print(json.dumps({k: v for k, v in result.items() if k not in ('stages', 'source_sha256')}))
    print(json.dumps({k: {'passed': v['passed'], 'seconds': v['seconds']}
                      for k, v in result['stages'].items()}, indent=2))
