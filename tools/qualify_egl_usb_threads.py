#!/usr/bin/env python3
"""One actual ARM process: renderer thread, blocking USB input, native pixels."""
import json,shutil,subprocess,tempfile
from pathlib import Path
from build_egl_backend import build as egl_build
from qualify_compat_egl import prepare_after,APIS
from qualify_egl_queries import QUERIES
from build_compat_usb import build as usb_build
from syncscan.package import ROOT
from syncscan.packages import digest_file
from syncscan.integrity import atomic_json
def qualify():
 egl_build(context_limit=4);ex,graphics,wrapper,unused,unusedp,previous,library,stamp=prepare_after(sanitize=True,query=True,execution_threads=True)
 source=ROOT/'emulation/compat/egl_usb_thread_probe.c';shutil.copyfile(source,ex.folder/source.name)
 for n in ['threads.c','threads.S']:shutil.copyfile(ROOT/'emulation/compat'/n,ex.folder/n)
 assembly=ex.folder/'egl-usb-thread-import.S';names=APIS+QUERIES+['glClearColor','glClear','glScissor','glEnable','glDisable','glFinish'];assembly.write_text('.text\n'+''.join('.global '+n+'\n.type '+n+',%function\n'+n+':\n udf #0\n.size '+n+',.-'+n+'\n' for n in dict.fromkeys(names)));view=ex.folder/'libsyncscan-egl-usb-thread.so.1';ex.t.command([*ex.flags,'-shared','-Wl,-soname,libsyncscan-egl-usb-thread.so.1',assembly,'-o',view],ex.folder,'egl-usb-thread-import-view',seconds=30);p=ex.program(ex.folder/source.name,'egl-usb-thread-client',[view]);sha=digest_file(p);objects=usb_build(ex)
 (ex.folder/'egl-usb-thread-program.S').write_text('.section .rodata.program,"a"\n.balign 4\n.global ss_program_start,ss_program_end\nss_program_start:\n.incbin "'+p.name+'"\nss_program_end:\n');runtime=ex.folder/'egl-usb-thread-runtime.elf';ex.t.command([*ex.flags,'-static','-Wl,--build-id=none','-Wl,-T,runtime.ld','start.S','runtime.c','threads.S','egl-usb-thread-program.S',*objects,'-DSS_COMPAT_SERVICES','-DSS_COMPAT_THREADS','-DSS_COMPAT_GRAPHICS','-DSS_COMPAT_EGL','-DSS_COMPAT_GLES','-DSS_COMPAT_THREAD_GRAPHICS','-DSS_COMPAT_THREAD_EVENTS','-DSS_COMPAT_THREAD_SLEEP','-DSS_COMPAT_USB','-DSS_COMPAT_EMBEDDED_PROGRAM','-DSS_COMPAT_DISPLAY_HALT','-o',runtime],ex.folder,'egl-usb-thread-runtime',seconds=30)
 subprocess.run(['/usr/bin/xcrun','swift','build','--package-path',ROOT/'manager','--product','RadioBridgeProbe'],check=True,capture_output=True,timeout=180);probe=Path(subprocess.check_output(['/usr/bin/xcrun','swift','build','--package-path',ROOT/'manager','--show-bin-path'],text=True).strip())/'RadioBridgeProbe';outputs=[]
 for trial in range(3):
  if digest_file(p)!=sha:raise ValueError('Own combined executable changed')
  with tempfile.TemporaryDirectory(prefix='ss-egl-usb-thread-',dir='/private/tmp') as name:
   root=Path(name);shutil.copyfile(runtime,root/'display.elf');(root/'keymaps').mkdir();shutil.copyfile(ex.t.root/'sources/qemu-10.1.2/pc-bios/keymaps/en-us',root/'keymaps/en-us');result=subprocess.run([probe,root,wrapper,'--window-routing'],capture_output=True,text=True,timeout=40)
  (ex.t.root/'logs'/('egl-usb-thread-native-'+str(trial))).write_text(result.stderr[:65536])
  if result.returncode or 'ERROR: AddressSanitizer' in result.stderr or 'runtime error:' in result.stderr:raise ValueError('Combined EGL/thread/USB/native execution failed: '+result.stderr[-3500:])
  bridge=json.loads(result.stdout)
  if not bridge.get('threaded_EGL_blocking_USB_native_lifecycle') or not bridge.get('owned_process_stopped'):raise ValueError('Combined pixel/input/clean lifecycle receipt absent')
  outputs.append({'native_bridge':bridge,'output':result.stderr[-16000:]})
 report={'kind':'actual-ARM-threaded-EGL-blocking-USB-Screen-native-800x480','program_sha256':sha,'program_bytes':p.stat().st_size,'program_unchanged_across_runs':True,'runtime_sha256':digest_file(runtime),'host_bridge_sha256':digest_file(wrapper),'outputs':outputs,'actual_Mesa_threaded_rendering_and_USB_wait_in_one_process':True,'host_bridge_ASAN_UBSAN':True,'Mesa_QEMU_guest_instrumented':False,'consumer_Simulator_mode_added':False,'production_SyncScan_executable_in_this_specific_test':False,'fresh_desktop_visual_acceptance':False,'QNX':False,'Qt':False,'factory_SYNC':False,'source_sha256':{str(p.relative_to(ROOT)):digest_file(p) for p in [source,*[ROOT/'emulation/compat'/n for n in ['runtime.c','services.c','threads.c','egl.c','graphics.c']],ROOT/'emulation/graphics/execution_threads.c',ROOT/'tools/qualify_compat_egl.py',ROOT/'tools/build_compat_usb.py',ROOT/'manager/Sources/RadioBridgeProbe/main.swift',Path(__file__)]}};atomic_json(ex.t.root/'egl-usb-threads-qualification.json',report);return report
if __name__=='__main__':print(json.dumps(qualify(),indent=2))
