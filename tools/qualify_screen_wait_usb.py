#!/usr/bin/env python3
"""Actual USB HID wakes a cooperative Screen waiter through the native bridge."""
import json,shutil,subprocess,tempfile,sys
from pathlib import Path
from qualify_mutexes import prepare as thread_prepare
from build_compat_usb import build as usb_build
from syncscan.package import ROOT
from syncscan.packages import digest_file
from syncscan.integrity import atomic_json
def setup():
 ex,unused=thread_prepare();source=ROOT/'emulation/compat/screen_thread_touch_probe.c';shutil.copyfile(source,ex.folder/source.name);inc=ex.folder/'routing-include';shutil.copytree(ROOT/'emulation/compat/include',inc,dirs_exist_ok=True);ex.flags[ex.flags.index('-I'):ex.flags.index('-I')]=['-I',inc];objects=usb_build(ex);return ex,source,objects
def runtime(ex,objects,enabled,embed=False):
 rt=ex.folder/('screen-wait-usb-runtime.elf' if enabled else 'screen-wait-usb-before-runtime.elf');extra=[]
 if embed:
  source=ex.folder/'screen-thread-program.S';source.write_text('.section .rodata.program,"a"\n.balign 4\n.global ss_program_start,ss_program_end\nss_program_start:\n.incbin "screen-thread-touch.elf"\nss_program_end:\n');extra=[source,'-DSS_COMPAT_EMBEDDED_PROGRAM','-DSS_COMPAT_DISPLAY_HALT']
 ex.t.command([*ex.flags,'-static','-Wl,--build-id=none','-Wl,-T,runtime.ld','start.S','runtime.c','threads.S',*objects,*extra,'-DSS_COMPAT_SERVICES','-DSS_COMPAT_THREADS','-DSS_COMPAT_USB',*(['-DSS_COMPAT_THREAD_EVENTS'] if enabled else []),'-o',rt],ex.folder,'screen-wait-usb-runtime-'+str(enabled),seconds=30);return rt
def before():
 ex,source,objects=setup();p=ex.program(ex.folder/source.name,'screen-thread-touch');rt=runtime(ex,objects,False);out=ex.execute(p,rt,42,'screen-wait-usb-before')
 if 'SS_SCREEN_BLOCKING_WORKER_MISSING_SERVICE' not in out:raise ValueError('Actual unsupported blocking input wait absent')
 record={'kind':'actual-ARM-USB-Screen-worker-first-blocking-wait-failure','program_sha256':digest_file(p),'source_sha256':digest_file(source),'runtime_sha256':digest_file(rt),'output':out,'QNX':False};atomic_json(ex.t.root/'screen-wait-usb-before.json',record);return record
def after():
 ex,source,objects=setup();record=json.loads((ex.t.root/'screen-wait-usb-before.json').read_text());p=ex.folder/'screen-thread-touch.elf'
 if digest_file(p)!=record['program_sha256'] or digest_file(source)!=record['source_sha256']:raise ValueError('Frozen blocking USB caller changed')
 rt=runtime(ex,objects,True,True);subprocess.run(['/usr/bin/xcrun','swift','build','--package-path',ROOT/'manager','--product','RadioBridgeProbe'],check=True,capture_output=True,timeout=180);probe=Path(subprocess.check_output(['/usr/bin/xcrun','swift','build','--package-path',ROOT/'manager','--show-bin-path'],text=True).strip())/'RadioBridgeProbe';outputs=[]
 for trial in range(3):
  with tempfile.TemporaryDirectory(prefix='ss-screen-wait-',dir='/private/tmp') as name:
   root=Path(name);shutil.copyfile(rt,root/'display.elf');(root/'keymaps').mkdir();shutil.copyfile(ex.t.root/'sources/qemu-10.1.2/pc-bios/keymaps/en-us',root/'keymaps/en-us');result=subprocess.run([probe,root,ex.qemu,'--window-routing'],capture_output=True,text=True,timeout=35)
  (ex.t.root/'logs'/('screen-wait-native-'+str(trial))).write_text(result.stderr[:65536])
  if result.returncode:raise ValueError('Actual blocking USB/peer/native pixel run failed: '+result.stderr[-2500:])
  bridge=json.loads(result.stdout)
  if not bridge.get('cross_context_routing') or not bridge.get('owned_process_stopped') or not bridge.get('cooperative_blocking_Screen_worker'):raise ValueError('Actual routing or process cleanup absent')
  outputs.append({'native_bridge':bridge,'output':result.stderr[-16000:]})
 report={'kind':'actual-ARM-blocking-Screen-wait-USB-touch-native-pixels','same_original_failing_caller':True,'before':record,'outputs':outputs,'runtime_sha256':digest_file(rt),'actual_guest_HID_press_release':True,'actual_Screen_wait_and_peer_progress':True,'native_CGImage_verified_by_harness':True,'fresh_desktop_CUA_acceptance':False,'QNX':False,'Qt':False,'factory_SYNC':False,'source_sha256':{str(p.relative_to(ROOT)):digest_file(p) for p in [source,ROOT/'emulation/compat/services.c',ROOT/'emulation/compat/runtime.c',ROOT/'emulation/compat/threads.c',ROOT/'tools/build_compat_usb.py',ROOT/'manager/Sources/RadioBridgeProbe/main.swift',Path(__file__)]}};atomic_json(ex.t.root/'screen-wait-usb-qualification.json',report);return report
if __name__=='__main__':print(json.dumps(after() if '--after' in sys.argv else before(),indent=2))
