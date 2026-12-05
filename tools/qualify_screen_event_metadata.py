#!/usr/bin/env python3
"""Actual HID window/local/wheel event data, bad-output and stale-window tests.
Reuses the real native routing harness. Its completion frame and UART marker
are emitted only after every metadata/refusal assertion in the owned guest.
"""
import json,shutil,subprocess,tempfile
from pathlib import Path
from qualify_runtime_services import RuntimeExperiment
from qualify_mutexes import prepare as thread_prepare
from build_compat_usb import build as usb_build
from syncscan.package import ROOT
from syncscan.packages import digest_file
from syncscan.integrity import atomic_json

def qualify():
 ex,_=thread_prepare();src=ROOT/'emulation/compat/screen_event_metadata_probe.c';shutil.copyfile(src,ex.folder/src.name);inc=ex.folder/'metadata-include';shutil.copytree(ROOT/'emulation/compat/include',inc,dirs_exist_ok=True);ex.flags[ex.flags.index('-I'):ex.flags.index('-I')]=['-I',inc]
 p=ex.program(ex.folder/src.name,'event-metadata-client');sha=digest_file(p);objects=usb_build(ex)
 (ex.folder/'event-metadata-program.S').write_text('.section .rodata.program,"a"\n.balign 4\n.global ss_program_start,ss_program_end\nss_program_start:\n.incbin "'+p.name+'"\nss_program_end:\n');rt=ex.folder/'event-metadata-runtime.elf'
 ex.t.command([*ex.flags,'-static','-Wl,--build-id=none','-Wl,-T,runtime.ld','start.S','runtime.c','threads.S','event-metadata-program.S',*objects,'-DSS_COMPAT_SERVICES','-DSS_COMPAT_THREADS','-DSS_COMPAT_THREAD_EVENTS','-DSS_COMPAT_USB','-DSS_COMPAT_SCREEN_EVENT_WINDOW','-DSS_COMPAT_EMBEDDED_PROGRAM','-DSS_COMPAT_DISPLAY_HALT','-o',rt],ex.folder,'event-metadata-runtime',seconds=30)
 subprocess.run(['/usr/bin/xcrun','swift','build','--package-path',ROOT/'manager','--product','RadioBridgeProbe'],check=True,capture_output=True,timeout=180);probe=Path(subprocess.check_output(['/usr/bin/xcrun','swift','build','--package-path',ROOT/'manager','--show-bin-path'],text=True).strip())/'RadioBridgeProbe';rows=[]
 for i in range(3):
  if digest_file(p)!=sha:raise ValueError('Owned metadata caller changed')
  with tempfile.TemporaryDirectory(prefix='ss-event-metadata-',dir='/private/tmp') as name:
   root=Path(name);shutil.copyfile(rt,root/'display.elf');(root/'keymaps').mkdir();shutil.copyfile(ex.t.root/'sources/qemu-10.1.2/pc-bios/keymaps/en-us',root/'keymaps/en-us');r=subprocess.run([probe,root,ex.qemu,'--window-routing'],capture_output=True,text=True,timeout=35)
  if r.returncode:raise ValueError('Actual metadata/refusal caller failed: '+r.stderr[-4000:])
  native=json.loads(r.stdout)
  if not native.get('cross_context_routing') or not native.get('owned_process_stopped'):raise ValueError('Actual routing/caller completion absent')
  rows.append({'native':native,'output':r.stderr[-16000:]})
 report={'kind':'actual-ARM-real-USB-event-window-metadata-refusals','program_sha256':sha,'runtime_sha256':digest_file(rt),'runs':rows,'checks':'Actual front window, snapshot local/global coordinates, actual no-wheel report, bad output pointers, unsupported properties, empty-event refusal, destroyed/reused window generation refusal. Completion marker follows all checks.','synthetic_input_shortcut':False,'QNX':False,'Qt':False,'physical_USB':False,'factory_HMI':False,'source_sha256':{str(p.relative_to(ROOT)):digest_file(p) for p in [src,ROOT/'emulation/compat/runtime.c',ROOT/'emulation/compat/start.S',ROOT/'emulation/compat/services.c',ROOT/'emulation/compat/services.h',ROOT/'emulation/compat/usb_input.c',ROOT/'tools/build_compat_usb.py',ROOT/'manager/Sources/RadioBridgeProbe/main.swift',Path(__file__)]}};atomic_json(ex.t.root/'event-metadata-qualification.json',report);return report
if __name__=='__main__':print(json.dumps(qualify(),indent=2))
