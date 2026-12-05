#!/usr/bin/env python3
"""Real USB press/release, multi-context delivery and actual native pixel bridge."""
import json,shutil,subprocess,tempfile,sys
from pathlib import Path
from qualify_runtime_services import RuntimeExperiment
from build_compat_usb import build as usb_build
from syncscan.package import ROOT
from syncscan.packages import digest_file
from syncscan.integrity import atomic_json

def qualify(before=False):
 ex=RuntimeExperiment();source=ex.folder/'screen_routing_probe.c';shutil.copyfile(ROOT/'emulation/compat/screen_routing_probe.c',source)
 inc=ex.folder/'routing-include';shutil.copytree(ROOT/'emulation/compat/include',inc,dirs_exist_ok=True);ex.flags[ex.flags.index('-I'):ex.flags.index('-I')]=['-I',inc]
 program=ex.folder/'routing-unchanged-client.elf'
 if before:shutil.copyfile(ex.program(source,'routing-client'),program)
 else:
  original=json.loads((ex.t.root/'routing-before.json').read_text())
  if digest_file(program)!=original['client_sha256']:raise ValueError('Original failing routing client changed')
 (ex.folder/'routing-program.S').write_text('.section .rodata.program,"a"\n.balign 4\n.global ss_program_start,ss_program_end\nss_program_start:\n.incbin "routing-unchanged-client.elf"\nss_program_end:\n')
 objects=usb_build(ex);runtime=ex.folder/'routing-display.elf'
 ex.t.command([*ex.flags,'-static','-Wl,--build-id=none','-Wl,-T,runtime.ld','start.S','runtime.c','routing-program.S',*objects,'-DSS_COMPAT_USB','-DSS_COMPAT_SERVICES','-DSS_COMPAT_EMBEDDED_PROGRAM','-DSS_COMPAT_DISPLAY_HALT','-o',runtime],ex.folder,'routing-display-build',seconds=30)
 subprocess.run(['/usr/bin/xcrun','swift','build','--package-path',ROOT/'manager','--product','RadioBridgeProbe'],check=True,capture_output=True,timeout=180)
 probe=Path(subprocess.check_output(['/usr/bin/xcrun','swift','build','--package-path',ROOT/'manager','--show-bin-path'],text=True).strip())/'RadioBridgeProbe'
 with tempfile.TemporaryDirectory(prefix='ss-routing-',dir='/private/tmp') as name:
  root=Path(name);shutil.copyfile(runtime,root/'display.elf');(root/'keymaps').mkdir();shutil.copyfile(ex.t.root/'sources/qemu-10.1.2/pc-bios/keymaps/en-us',root/'keymaps/en-us')
  result=subprocess.run([probe,root,ex.qemu,'--window-routing'],capture_output=True,text=True,timeout=35)
 if before:
  if result.returncode!=1 or 'SS_SCREEN_CROSS_CONTEXT_INPUT_LEAK' not in result.stderr:raise ValueError('Actual input routing failure not reproduced: '+result.stderr[-1800:])
  bridge=None
 else:
  if result.returncode:raise ValueError('Routing/native pixels failed: '+result.stderr[-2000:])
  bridge=json.loads(result.stdout)
  if not bridge.get('cross_context_routing'):raise ValueError('No actual cross-context receipt')
 report={'kind':'actual-USB-Screen-window-event-routing','first_failure':before,'client_sha256':digest_file(program),'runtime_sha256':digest_file(runtime),'native_bridge':bridge,'output':result.stderr[-16000:],'QNX':False,'factory':False,'source_sha256':{str(p.relative_to(ROOT)):digest_file(p) for p in [ROOT/'emulation/compat'/n for n in ['runtime.c','start.S','runtime.ld','services.c','services.h','usb_input.c','screen_routing_probe.c']]+[ROOT/'manager/Sources/RadioBridgeProbe/main.swift',ROOT/'tools/build_compat_usb.py',Path(__file__)]}}
 atomic_json(ex.t.root/('routing-before.json' if before else 'routing-qualification.json'),report);return report
if __name__=='__main__':print(json.dumps(qualify('--before' in sys.argv),indent=2))
