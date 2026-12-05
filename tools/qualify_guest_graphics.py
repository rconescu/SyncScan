#!/usr/bin/env python3
"""Actual own ARM command -> isolated Mesa -> real guest DISPC/native pixels.
No proprietary application/runtime, fake factory screen or physical operation.
"""
import json,shutil,subprocess,tempfile,sys
from pathlib import Path
from qualify_runtime_services import RuntimeExperiment
from build_compat_usb import build as usb_build
from syncscan.qnx_toolchain import Toolchain
from syncscan.package import ROOT
from syncscan.packages import digest_file
from syncscan.integrity import atomic_json

def prepare(sanitize=False):
 ex=RuntimeExperiment();graphics=Toolchain(Path.home()/'Library/Caches/SyncScanEngineering/software-graphics');receipt=json.loads((graphics.root/'build-receipt.json').read_text());library=next(graphics.root/p for p in receipt['libraries'] if 'OSMesa' in p)
 if any(digest_file(graphics.root/name)!=sha for name,sha in receipt['libraries'].items()):raise ValueError('Reviewed Mesa library changed')
 host=graphics.root/'build/bridge';host.mkdir(exist_ok=True)
 for name in ['bridge_host.c','bridge_protocol.h']:shutil.copyfile(ROOT/'emulation/graphics'/name,host/name)
 wrapper=host/'syncscan-graphics-bridge'
 graphics.command([graphics.env['CC'],'-O2','-std=c11','-Wall','-Wextra',*(['-fsanitize=address,undefined','-fno-omit-frame-pointer'] if sanitize else []),'-I',graphics.root/'sources/mesa-24.3.4/include','-DSS_QEMU_PATH="'+str(ex.qemu)+'"',host/'bridge_host.c',library,'-Wl,-rpath,'+str(library.parent),'-o',wrapper],host,'graphics-bridge-build',seconds=30)
 for name in ['graphics.c','graphics_api.h','graphics_probe.c']:shutil.copyfile(ROOT/'emulation/compat'/name,ex.folder/name)
 shutil.copyfile(ROOT/'emulation/graphics/bridge_protocol.h',ex.folder/'bridge_protocol.h')
 view=ex.folder/'libsyncscan-graphics.so.1';assembly=ex.folder/'graphics-import.S';assembly.write_text('.text\n'+''.join('.global '+name+'\n.type '+name+',%function\n'+name+':\n udf #0\n.size '+name+',.-'+name+'\n' for name in ['ss_gl_call','ss_gl_present','ss_compat_milliseconds']))
 ex.t.command([*ex.flags,'-shared','-Wl,-soname,libsyncscan-graphics.so.1',assembly,'-o',view],ex.folder,'graphics-import-view',seconds=30)
 program=ex.program(ex.folder/'graphics_probe.c','graphics-client',[view]);objects=usb_build(ex)
 shutil.copyfile(program,ex.folder/'graphics-client-frozen.elf');(ex.folder/'graphics-program.S').write_text('.section .rodata.program,"a"\n.balign 4\n.global ss_program_start,ss_program_end\nss_program_start:\n.incbin "graphics-client-frozen.elf"\nss_program_end:\n')
 runtime=ex.folder/'graphics-runtime.elf'
 ex.t.command([*ex.flags,'-static','-Wl,--build-id=none','-Wl,-T,runtime.ld','start.S','runtime.c','graphics-program.S',*objects,'-DSS_COMPAT_SERVICES','-DSS_COMPAT_GRAPHICS','-DSS_COMPAT_USB','-DSS_COMPAT_EMBEDDED_PROGRAM','-DSS_COMPAT_DISPLAY_HALT','-o',runtime],ex.folder,'graphics-runtime-build',seconds=30)
 return ex,graphics,wrapper,runtime,program

def qualify(sanitize=False):
 ex,graphics,wrapper,runtime,program=prepare(sanitize);receipt=json.loads((graphics.root/'build-receipt.json').read_text())
 subprocess.run(['/usr/bin/xcrun','swift','build','--package-path',ROOT/'manager','--product','RadioBridgeProbe'],check=True,capture_output=True,timeout=180)
 probe=Path(subprocess.check_output(['/usr/bin/xcrun','swift','build','--package-path',ROOT/'manager','--show-bin-path'],text=True).strip())/'RadioBridgeProbe'
 repetitions=[]
 for trial in range(3):
  with tempfile.TemporaryDirectory(prefix='ss-guest-gl-',dir='/private/tmp') as name:
   root=Path(name);shutil.copyfile(runtime,root/'display.elf');(root/'keymaps').mkdir();shutil.copyfile(ex.t.root/'sources/qemu-10.1.2/pc-bios/keymaps/en-us',root/'keymaps/en-us')
   result=subprocess.run([probe,root,wrapper,'--guest-graphics'],capture_output=True,text=True,timeout=60)
   (graphics.root/'logs'/('guest-graphics-'+str(trial)+'.txt')).write_text(result.stderr[:65536])
   if 'ERROR: AddressSanitizer' in result.stderr or 'runtime error:' in result.stderr:raise ValueError('Actual host bridge sanitizer failure')
   if result.returncode:raise ValueError('Actual guest graphics acceptance failed: '+result.stderr[-4000:])
   actual=json.loads(result.stdout);repetitions.append(actual);atomic_json(graphics.root/'guest-graphics-live-result.json',{'repetitions':repetitions})
 # Actual unsupported guest request, not a fabricated host refusal fixture.
 ex.flags+=['-DSS_GL_REFUSAL'];negative=ex.program(ex.folder/'graphics_probe.c','graphics-negative-client',[ex.folder/'libsyncscan-graphics.so.1'])
 (ex.folder/'graphics-negative.S').write_text('.section .rodata.program,"a"\n.balign 4\n.global ss_program_start,ss_program_end\nss_program_start:\n.incbin "graphics-negative-client.elf"\nss_program_end:\n')
 negative_runtime=ex.folder/'graphics-negative-runtime.elf'
 ex.t.command([*ex.flags,'-static','-Wl,--build-id=none','-Wl,-T,runtime.ld','start.S','runtime.c','graphics-negative.S','-DSS_COMPAT_SERVICES','-DSS_COMPAT_GRAPHICS','-DSS_COMPAT_EMBEDDED_PROGRAM','-o',negative_runtime],ex.folder,'graphics-negative-build',seconds=30)
 profile=graphics.profile.read_text().replace('(allow file-read* ','(allow file-read* (literal '+json.dumps(str(ex.qemu))+') (literal '+json.dumps(str(negative_runtime))+') ',1)
 parents={p for file in [ex.qemu,negative_runtime] for p in file.parents}
 profile=profile.replace('(allow file-read-metadata ','(allow file-read-metadata '+' '.join('(literal '+json.dumps(str(p))+')' for p in parents)+' ',1)
 graphics.profile.write_text(profile.replace('(subpath "/dev")','(literal "/dev/null") (literal "/dev/random") (literal "/dev/urandom") (subpath "/dev/fd")'))
 graphics.env.update(GALLIUM_DRIVER='softpipe',MESA_SHADER_CACHE_DISABLE='true',MESA_GLTHREAD='false',ASAN_OPTIONS='detect_leaks=0:abort_on_error=1:halt_on_error=1',UBSAN_OPTIONS='halt_on_error=1:print_stacktrace=0')
 refused=graphics.command([wrapper,'-M','syncscan-omap5-components','-m','256M','-smp','1','-accel','tcg,thread=single','-nodefaults','-nic','none','-display','none','-monitor','none','-serial','stdio','-semihosting-config','enable=on,target=native','-device','loader,file='+str(negative_runtime)+',cpu-num=0'],graphics.root,'actual-guest-GL-unsupported',seconds=20,expected=70)
 if 'ERROR: AddressSanitizer' in refused or 'runtime error:' in refused:raise ValueError('Actual negative-path sanitizer failure')
 if 'SS_HOST_GL_UNSUPPORTED operation=65535 bytes=0' not in refused or 'SS_HOST_GL_BRIDGE_REAPED' not in refused or 'SS_GUEST_MESA_LIFECYCLE_PASS' in refused:raise ValueError('Actual unsupported graphics refusal absent')
 report={'kind':'actual-own-ARM-commands-host-Mesa-guest-presentation','host_bridge_ASAN_UBSAN':sanitize,'Mesa_and_QEMU_instrumented':False,'execution':actual,'repetitions':repetitions,'actual_unsupported_guest_command':refused,'program_sha256':digest_file(program),'runtime_sha256':digest_file(runtime),'host_bridge_sha256':digest_file(wrapper),'emulator_sha256':digest_file(ex.qemu),'host_renderer':receipt['libraries'],'QNX':False,'Qt_executed':False,'factory_SYNC':False,'EGL':False,'source_sha256':{str(p.relative_to(ROOT)):digest_file(p) for p in [*sorted((ROOT/'emulation/graphics').glob('*')),*[ROOT/'emulation/compat'/n for n in ['graphics.c','graphics_api.h','graphics_probe.c','runtime.c','services.c','services.h']],ROOT/'manager/Sources/RadioEmulation/EmulatorProcess.swift',ROOT/'manager/Sources/RadioBridgeProbe/main.swift',Path(__file__)]}}
 atomic_json(graphics.root/'guest-graphics-qualification.json',report);return report
if __name__=='__main__':print(json.dumps(qualify('--sanitize' in sys.argv),indent=2))
