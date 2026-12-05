#!/usr/bin/env python3
"""Actual OMAP DISPC guest RAM scanout -> production native RFB/CGImage bridge.
No factory screen, QNX, native SyncScan graphical claim or consumer fallback.
"""
import json,shutil,subprocess,tempfile
from pathlib import Path
from syncscan.package import ROOT
from syncscan.qnx_toolchain import Toolchain,compiled_status
from syncscan.packages import digest_file
from syncscan.integrity import atomic_json

def qualify():
    t=Toolchain(Path.home()/'Library/Caches/SyncScanEngineering/omap5-lab');cc=compiled_status()['path'];prefix=Path(cc).parents[1]
    t.profile.write_text(t.profile.read_text().replace('(allow file-read* ','(allow file-read* (subpath '+json.dumps(str(prefix))+') ',1))
    folder=t.root/'build/display';folder.mkdir(exist_ok=True)
    for src,name in [(ROOT/'emulation/qemu/omap5-probe.ld','display.ld'),(ROOT/'emulation/qemu/omap5-display.c','display.c')]:shutil.copyfile(src,folder/name)
    # Minimal own entry only: no libc, ELF compatibility runtime or vectors needed.
    (folder/'entry.S').write_text('.syntax unified\n.arm\n.section .text.start,"ax"\n.global _start\n_start:\n cpsid if\n ldr sp,=0x80400000\n bl probe_main\n b .\n')
    t.command([cc,'-mcpu=cortex-a15','-marm','-O2','-ffreestanding','-fno-builtin','-nostdlib','-static','-Wl,-T,display.ld','entry.S','display.c','-o','display.elf'],folder,'OMAP-display-build',seconds=30)
    qemu=t.root/'build/qemu/qemu-system-arm';stamp=json.loads((t.root/'component-build.json').read_text())
    if digest_file(qemu)!=stamp['binary_sha256'] or any(digest_file(ROOT/p)!=h for p,h in stamp['inputs'].items()):raise ValueError('Hardware build is stale')
    subprocess.run(['/usr/bin/xcrun','swift','build','--package-path','manager','--product','RadioBridgeProbe'],check=True,cwd=ROOT,capture_output=True,timeout=180)
    swift=Path(subprocess.check_output(['/usr/bin/xcrun','swift','build','--package-path','manager','--show-bin-path'],cwd=ROOT,text=True).strip())/'RadioBridgeProbe'
    with tempfile.TemporaryDirectory(prefix='ss-dispc-',dir='/private/tmp') as tmp:
        shutil.copyfile(folder/'display.elf',Path(tmp)/'display.elf')
        keys=Path(tmp)/'keymaps';keys.mkdir()
        key=t.root/'sources/qemu-10.1.2/pc-bios/keymaps/en-us';shutil.copyfile(key,keys/'en-us')
        p=subprocess.run([swift,tmp,qemu,'--omap-dispc'],capture_output=True,text=True,timeout=25)
        if p.returncode:raise ValueError(p.stderr[-3000:])
        report=json.loads(p.stdout)
    report['QEMU_keymap_sha256']=digest_file(key)
    report.update(emulator_sha256=digest_file(qemu),source_sha256={str(p.relative_to(ROOT)):digest_file(p) for p in [ROOT/'tools/qualify_omap5_display.py',ROOT/'emulation/qemu/omap5-display.c',*sorted((ROOT/'manager/Sources/RadioEmulation').glob('*.swift')),ROOT/'manager/Sources/RadioBridgeProbe/main.swift']})
    atomic_json(t.root/'display-qualification.json',report);return report
if __name__=='__main__':print(json.dumps(qualify(),indent=2))
