#!/usr/bin/env python3
"""Own standard EGL client: observed import failure then actual backend state."""
import json,shutil,sys
from pathlib import Path
from qualify_runtime_services import RuntimeExperiment
from syncscan.package import ROOT
from syncscan.packages import digest_file
from syncscan.integrity import atomic_json
from syncscan.boot_trace import summarize
APIS=['eglGetDisplay','eglInitialize','eglGetConfigs','eglChooseConfig','eglGetConfigAttrib','eglCreateContext','eglCreateWindowSurface','eglMakeCurrent','eglGetProcAddress','eglSwapInterval','eglSwapBuffers','eglGetError','eglDestroyContext','eglDestroySurface','eglTerminate','ss_compat_milliseconds']

def prepare():
 ex=RuntimeExperiment();mesa=Path.home()/'Library/Caches/SyncScanEngineering/software-graphics/sources/mesa-24.3.4/include';inc=ex.folder/'egl-include';inc.mkdir(exist_ok=True)
 for directory in ['EGL','GLES2','KHR']:shutil.copytree(mesa/directory,inc/directory,dirs_exist_ok=True)
 ex.flags[ex.flags.index('-I'):ex.flags.index('-I')]=['-I',inc]
 view=ex.folder/'libsyncscan-egl.so.1';assembly=ex.folder/'egl-import.S';assembly.write_text('.text\n'+''.join('.global '+name+'\n.type '+name+',%function\n'+name+':\n udf #0\n.size '+name+',.-'+name+'\n' for name in APIS))
 ex.t.command([*ex.flags,'-shared','-Wl,-soname,libsyncscan-egl.so.1',assembly,'-o',view],ex.folder,'egl-import-view',seconds=30)
 source=ROOT/'emulation/compat/egl_probe.c';shutil.copyfile(source,ex.folder/source.name);program=ex.program(ex.folder/source.name,'egl-client',[view]);return ex,program

def before():
 ex,program=prepare();output=ex.execute(program,ex.runtime(True),80,'egl-first-missing-import')
 if 'unsupported import' not in output:raise ValueError('No original missing EGL service observed')
 result={'kind':'actual-EGL-import-failure','program_sha256':digest_file(program),'source_sha256':digest_file(ROOT/'emulation/compat/egl_probe.c'),'output':output,'trace':summarize(output.encode()),'QNX':False,'factory_SYNC':False}
 atomic_json(ex.t.root/'egl-before.json',result);return result
if __name__=='__main__' and '--after' not in sys.argv:print(json.dumps(before(),indent=2))

def after(sanitize=False,sdl=False):
 import subprocess,tempfile
 from build_compat_usb import build as usb_build
 from syncscan.qnx_toolchain import Toolchain
 ex=RuntimeExperiment();before_result=json.loads((ex.t.root/'egl-before.json').read_text());program=ex.folder/'egl-client.elf'
 if not sdl and (digest_file(program)!=before_result['program_sha256'] or digest_file(ROOT/'emulation/compat/egl_probe.c')!=before_result['source_sha256']):raise ValueError('Original failing EGL caller changed')
 if sdl:
  candidate=ex.t.root/'build/sdl-gles/sdl-client.elf';stamp=json.loads((candidate.parent/'build.json').read_text())
  if digest_file(candidate)!=stamp['binary_sha256']:raise ValueError('Own SDL caller changed')
  program=ex.folder/'sdl-egl-client.elf';shutil.copyfile(candidate,program);before_result={'program_sha256':digest_file(program)}
 graphics=Toolchain(Path.home()/'Library/Caches/SyncScanEngineering/software-graphics');receipt=json.loads((graphics.root/'build-receipt.json').read_text());egl_receipt=json.loads((graphics.root/'EGL-build.json').read_text());egl=graphics.root/'build/egl-core/libSyncScanEGL.dylib'
 if digest_file(egl)!=egl_receipt['library_sha256'] or any(digest_file(graphics.root/name)!=sha for name,sha in receipt['libraries'].items()):raise ValueError('Reviewed graphics dependency changed')
 if egl_receipt['ASAN_UBSAN_core_and_driver']:raise ValueError('Use noninstrumented EGL library for this bridge; instrument host caller separately')
 host=graphics.root/'build/bridge';host.mkdir(exist_ok=True)
 for name in ['bridge_host.c','bridge_protocol.h','egl_bridge_host.c','egl_offscreen.h']:shutil.copyfile(ROOT/'emulation/graphics'/name,host/name)
 library=next(graphics.root/p for p in receipt['libraries'] if 'OSMesa' in p);glapi=next(graphics.root/p for p in receipt['libraries'] if 'glapi' in p);wrapper=host/'syncscan-graphics-bridge'
 graphics.command([graphics.env['CC'],'-O2','-std=c11','-Wall','-Wextra',*(['-fsanitize=address,undefined','-fno-omit-frame-pointer'] if sanitize else []),'-I',graphics.root/'sources/mesa-24.3.4/include','-DSS_HAVE_EGL_ADAPTER','-DSS_QEMU_PATH="'+str(ex.qemu)+'"',host/'bridge_host.c',egl,library,glapi,'-Wl,-rpath,'+str(egl.parent),'-Wl,-rpath,'+str(library.parent),'-Wl,-rpath,'+str(glapi.parent),'-o',wrapper],host,'EGL-bridge-build',seconds=30)
 for name in ['graphics.c','graphics_api.h','egl.c']:shutil.copyfile(ROOT/'emulation/compat'/name,ex.folder/name)
 shutil.copyfile(ROOT/'emulation/graphics/bridge_protocol.h',ex.folder/'bridge_protocol.h');objects=usb_build(ex)
 (ex.folder/'egl-program.S').write_text('.section .rodata.program,"a"\n.balign 4\n.global ss_program_start,ss_program_end\nss_program_start:\n.incbin "'+program.name+'"\nss_program_end:\n')
 runtime=ex.folder/'egl-runtime.elf';iso=ex.folder/'runtime-iso-include';iso.mkdir(exist_ok=True);(iso/'stdint.h').write_text('/* Compiler-provided ISO integer types for independent bare-metal runtime. Not QNX headers. */\n#include <stdint-gcc.h>\n');ex.flags[1:1]=['-I',iso];ex.flags+=['-I',ex.folder/'egl-include']
 ex.t.command([*ex.flags,'-static','-Wl,--build-id=none','-Wl,-T,runtime.ld','start.S','runtime.c','egl-program.S',*objects,'-DSS_COMPAT_SERVICES','-DSS_COMPAT_GRAPHICS','-DSS_COMPAT_EGL','-DSS_COMPAT_USB','-DSS_COMPAT_EMBEDDED_PROGRAM','-DSS_COMPAT_DISPLAY_HALT','-o',runtime],ex.folder,'EGL-runtime-build',seconds=30)
 subprocess.run(['/usr/bin/xcrun','swift','build','--package-path',ROOT/'manager','--product','RadioBridgeProbe'],check=True,capture_output=True,timeout=180)
 probe=Path(subprocess.check_output(['/usr/bin/xcrun','swift','build','--package-path',ROOT/'manager','--show-bin-path'],text=True).strip())/'RadioBridgeProbe';repetitions=[]
 for trial in range(1 if sdl else 3):
  with tempfile.TemporaryDirectory(prefix='ss-guest-egl-',dir='/private/tmp') as name:
   root=Path(name);shutil.copyfile(runtime,root/'display.elf');(root/'keymaps').mkdir();shutil.copyfile(ex.t.root/'sources/qemu-10.1.2/pc-bios/keymaps/en-us',root/'keymaps/en-us')
   result=subprocess.run([probe,root,wrapper,'--sdl-gles' if sdl else '--guest-egl'],capture_output=True,text=True,timeout=60)
   (graphics.root/'logs'/('guest-SDL-GLES-' if sdl else 'guest-EGL-') .__add__(str(trial)+'.txt')).write_text(result.stderr[:65536])
   if result.returncode or 'ERROR: AddressSanitizer' in result.stderr or 'runtime error:' in result.stderr:raise ValueError('Actual ARM EGL failed: '+result.stderr[-5000:])
   repetitions.append(json.loads(result.stdout))
 report={'kind':'actual-own-ARM-standard-EGL-Mesa-Screen-USB-execution','original_failing_program_unchanged':digest_file(program)==before_result['program_sha256'],'program_sha256':digest_file(program),'runtime_sha256':digest_file(runtime),'host_bridge_sha256':digest_file(wrapper),'host_bridge_ASAN_UBSAN':sanitize,'EGL_library_sha256':digest_file(egl),'repetitions':repetitions,'QNX':False,'Qt':False,'factory_SYNC':False,'source_sha256':{str(p.relative_to(ROOT)):digest_file(p) for p in [ROOT/'emulation/compat'/n for n in ['runtime.c','services.c','egl.c','egl_probe.c','graphics.c']]+[ROOT/'emulation/graphics'/n for n in ['bridge_host.c','egl_bridge_host.c','bridge_protocol.h','egl_osmesa_driver.c']]+[Path(__file__),ROOT/'manager/Sources/RadioBridgeProbe/main.swift',ROOT/'manager/Sources/RadioEmulation/EmulatorProcess.swift']}}
 atomic_json(graphics.root/('guest-SDL-GLES-qualification.json' if sdl else 'guest-EGL-qualification.json'),report);return report

if __name__=='__main__' and '--after' in sys.argv:print(json.dumps(after('--sanitize' in sys.argv,'--sdl' in sys.argv),indent=2))
