#!/usr/bin/env python3
"""Actual native RFB/QMP integration against own bare-metal ARM guest only.

No QNX, Ford software, physical media, GUI reconstruction or deployment.
"""
import hashlib,json,shutil,subprocess,tempfile
from pathlib import Path
from syncscan.qnx_toolchain import Toolchain,compiled_status
from syncscan.package import ROOT

def qualify():
    compiler=compiled_status();assert compiler['available']
    t=Toolchain();build=t.root/'build/radio-display';build.mkdir(exist_ok=True)
    paths=[ROOT/'emulation/qualification'/('display.'+x) for x in ('c','S','ld')]
    for p in paths:shutil.copyfile(p,build/p.name)
    binary=build/'display.elf'
    t.command([compiler['path'],'-mcpu=cortex-a15','-marm','-O2','-ffreestanding','-fno-builtin','-nostdlib','-static','-Wl,-T,'+str(build/'display.ld'),build/'display.S',build/'display.c','-o',binary],build,'radio-display-build',seconds=30)
    qemu=shutil.which('qemu-system-arm')
    if not qemu:raise ValueError('Existing QEMU is unavailable')
    subprocess.run(['/usr/bin/xcrun','swift','build','--package-path',ROOT/'manager','--product','RadioBridgeProbe'],check=True,stdout=subprocess.DEVNULL,timeout=180)
    folder=subprocess.check_output(['/usr/bin/xcrun','swift','build','--package-path',ROOT/'manager','--show-bin-path'],text=True).strip()
    with tempfile.TemporaryDirectory(prefix='ssr-',dir='/private/tmp') as temporary:
        root=Path(temporary);shutil.copyfile(binary,root/'display.elf')
        p=subprocess.run([str(Path(folder)/'RadioBridgeProbe'),str(root),qemu],capture_output=True,text=True,timeout=30)
        if p.returncode:raise ValueError(p.stderr[-2000:])
        report=json.loads(p.stdout)
    inputs=paths+sorted((ROOT/'manager/Sources/RadioEmulation').glob('*.swift'))+[ROOT/'manager/Sources/RadioBridgeProbe/main.swift',ROOT/'tools/qualify_radio_bridge.py']
    report['source_sha256']={str(p.relative_to(ROOT)):hashlib.sha256(p.read_bytes()).hexdigest() for p in inputs}
    report['QEMU_sha256']=hashlib.sha256(Path(qemu).read_bytes()).hexdigest()
    report['isolation']='macOS deny-default sandbox; only system libraries and private guest folder; UNIX IPC; no network or physical disks' 
    report['guest_binary_sha256']=hashlib.sha256(binary.read_bytes()).hexdigest()
    report['scope']='Internal own-code ARM guest/framebuffer bridge; no consumer simulation fallback'
    return report
if __name__=='__main__':print(json.dumps(qualify(),indent=2))
