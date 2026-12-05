#!/usr/bin/env python3
"""Actual RFB -> QEMU USB HID -> TinyUSB -> independent Screen event acceptance."""
import json,shutil,subprocess,tempfile
from pathlib import Path
from qualify_runtime_services import RuntimeExperiment
from build_compat_usb import build
from syncscan.package import ROOT
from syncscan.packages import digest_file
from syncscan.integrity import atomic_json

def qualify():
 ex=RuntimeExperiment();objects=build(ex);ex.flags+=['-DSS_COMPAT_USB_CLIENT']
 program=ex.program(ex.folder/'screen_window_probe.c','usb-screen-window')
 (ex.folder/'usb-program.S').write_text('.section .rodata.program,"a"\n.balign 4\n.global ss_program_start,ss_program_end\nss_program_start:\n.incbin "usb-screen-window.elf"\nss_program_end:\n')
 runtime=ex.folder/'usb-display-runtime.elf'
 ex.t.command([*ex.flags,'-static','-Wl,--build-id=none','-Wl,-T,runtime.ld','start.S','runtime.c','usb-program.S',*objects,
 '-DSS_COMPAT_SERVICES','-DSS_COMPAT_USB','-DSS_COMPAT_EMBEDDED_PROGRAM','-DSS_COMPAT_DISPLAY_HALT','-o',runtime],ex.folder,'usb-screen-runtime',seconds=30)
 subprocess.run(['/usr/bin/xcrun','swift','build','--package-path',ROOT/'manager','--product','RadioBridgeProbe'],check=True,capture_output=True,timeout=180)
 swift=Path(subprocess.check_output(['/usr/bin/xcrun','swift','build','--package-path',ROOT/'manager','--show-bin-path'],text=True).strip())/'RadioBridgeProbe'
 with tempfile.TemporaryDirectory(prefix='ss-usb-',dir='/private/tmp') as temp:
  root=Path(temp);shutil.copyfile(runtime,root/'display.elf');(root/'keymaps').mkdir()
  shutil.copyfile(ex.t.root/'sources/qemu-10.1.2/pc-bios/keymaps/en-us',root/'keymaps/en-us')
  result=subprocess.run([swift,root,ex.qemu,'--usb-input'],capture_output=True,text=True,timeout=40)
  (ex.t.root/'logs/usb-native-bridge.txt').write_text(result.stderr[:65536])
  if result.returncode:raise ValueError('Actual USB input failed: '+result.stderr[:1500]+result.stderr[-1500:])
  bridge=json.loads(result.stdout)
 report={'kind':'actual-independent-Screen-USB-input','bridge':bridge,'runtime_sha256':digest_file(runtime),
 'client_sha256':digest_file(program),'USB_stack':'TinyUSB0.18.0 MIT, standard-EHCI adaptation','physical_USB':False,'QNX':False,'factory_SYNC':False}
 report['source_sha256']={str(p.relative_to(ROOT)):digest_file(p) for p in
 [*sorted((ROOT/'emulation/compat').glob('*')),ROOT/'tools/build_compat_usb.py',ROOT/'tools/qualify_runtime_services.py',*sorted((ROOT/'manager/Sources/RadioEmulation').glob('*.swift')),ROOT/'manager/Sources/RadioBridgeProbe/main.swift',Path(__file__)] if p.is_file()}
 atomic_json(ex.t.root/'usb-input-qualification.json',report);return report
if __name__=='__main__':print(json.dumps(qualify(),indent=2))
