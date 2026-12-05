#!/usr/bin/env python3
"""Actual owned SDL executable startup/render/quit in independent ARM runtime."""
import argparse,json,shutil,subprocess,tempfile
from pathlib import Path
from qualify_runtime_services import RuntimeExperiment
from syncscan.packages import digest_file
from syncscan.integrity import atomic_json
from syncscan.package import ROOT
from syncscan.boot_trace import summarize

def qualify(production=False,touch=False):
 if touch and not production:raise ValueError('Actual production input target required')
 ex=RuntimeExperiment();folder=ex.t.root/'build/sdl-compat';program=folder/('syncscan-graphics.elf' if production else 'sdl-client.elf')
 build=json.loads((folder/('production-build.json' if production else 'build.json')).read_text())
 if digest_file(program)!=build['binary_sha256']:raise ValueError('Own SDL executable changed')
 if any(digest_file(ROOT/p)!=h for p,h in build.get('source_sha256',{}).items()):raise ValueError('Native client build is stale; rebuild owned source')
 ex.owned[program]=build['binary_sha256']
 runtime=ex.runtime(True);out=ex.execute(program,runtime,0,'sdl-execution')
 marker='SS_NATIVE_GRAPHICS_ENGINE simulated=0 modules=0 fresh_park=0 apim_only=1' if production else 'SS_SDL_ACTUAL_SOFTWARE_RENDERER_PRESENTED'
 if marker not in out or 'SS_COMPAT_PROCESS_EXIT' not in out:raise ValueError('Actual native client did not present and exit')
 # Same actual own ELF, embedded read-only to use the production native bridge.
 shutil.copyfile(program,ex.folder/'sdl-client.elf')
 (ex.folder/'sdl-program.S').write_text('.section .rodata.program,"a"\n.balign 4\n.global ss_program_start,ss_program_end\nss_program_start:\n.incbin "sdl-client.elf"\nss_program_end:\n')
 display=ex.folder/'sdl-display-runtime.elf'
 objects=[]
 if touch:
  from build_compat_usb import build as usb_build
  objects=usb_build(ex)
 ex.t.command([*ex.flags,'-static','-Wl,--build-id=none','-Wl,-T,runtime.ld','start.S','runtime.c','sdl-program.S',*objects,*(['-DSS_COMPAT_USB'] if touch else []),'-DSS_COMPAT_SERVICES','-DSS_COMPAT_EMBEDDED_PROGRAM','-DSS_COMPAT_DISPLAY_HALT','-o',display],ex.folder,'sdl-display-build',seconds=30)
 subprocess.run(['/usr/bin/xcrun','swift','build','--package-path',ROOT/'manager','--product','RadioBridgeProbe'],check=True,capture_output=True,timeout=180)
 swift=Path(subprocess.check_output(['/usr/bin/xcrun','swift','build','--package-path',ROOT/'manager','--show-bin-path'],text=True).strip())/'RadioBridgeProbe'
 with tempfile.TemporaryDirectory(prefix='ss-sdl-',dir='/private/tmp') as tmp:
  root=Path(tmp);shutil.copyfile(display,root/'display.elf');(root/'keymaps').mkdir()
  shutil.copyfile(ex.t.root/'sources/qemu-10.1.2/pc-bios/keymaps/en-us',root/'keymaps/en-us')
  result=subprocess.run([swift,root,ex.qemu,'--production-input' if touch else '--production-software' if production else '--sdl-software'],capture_output=True,text=True,timeout=30)
  (ex.t.root/'logs/sdl-native-bridge.txt').write_text(result.stderr[:65536])
  if result.returncode:raise ValueError('SDL native pixel delivery failed: '+result.stderr[:1500]+result.stderr[-1000:])
  bridge=json.loads(result.stdout)
 report={'kind':'actual-SDL-ARM-QNX-ELF-independent-runtime-execution','binary_sha256':digest_file(program),
 'runtime_sha256':digest_file(runtime),'emulator_sha256':digest_file(ex.qemu),'trace':summarize(out.encode()),'native_bridge':bridge,
 'QNX':False,'factory_SYNC':False,'touch_input_consumed':touch and bridge.get('touch_consumed') is True,'actual_SDL_software_renderer':True,'actual_production_frontend_and_shared_engine':production,
 'source_sha256':{**build.get('source_sha256',{}),**{str(p.relative_to(ROOT)):digest_file(p) for p in [*sorted((ROOT/'emulation/compat').glob('*')),ROOT/'tools/build_compat_sdl.py',ROOT/'tools/build_compat_usb.py',ROOT/'tools/qualify_runtime_services.py',*sorted((ROOT/'manager/Sources/RadioEmulation').glob('*.swift')),ROOT/'manager/Sources/RadioBridgeProbe/main.swift',Path(__file__)] if p.is_file()}}}
 atomic_json(ex.t.root/('production-graphics-qualification.json' if production else 'sdl-compat-qualification.json'),report);return report
if __name__=='__main__':
 parser=argparse.ArgumentParser();parser.add_argument('--production',action='store_true');parser.add_argument('--touch',action='store_true');args=parser.parse_args()
 print(json.dumps(qualify(args.production,args.touch),indent=2))
