#!/usr/bin/env python3
"""Bounded internal native GUI for actual OWN ARM executable acceptance only.
No installation, factory/QNX claim or consumer Simulator entry point.
"""
import argparse,json,shutil,subprocess,tempfile,plistlib
from pathlib import Path
from qualify_runtime_services import RuntimeExperiment
from build_compat_usb import build as usb_build
from syncscan.package import ROOT
from syncscan.packages import digest_file

def main(bundle=False,installed=False):
 if installed and not bundle:raise ValueError("Installed native acceptance requires a signed disposable bundle")
 ex=RuntimeExperiment();folder=ex.t.root/'build/sdl-compat';media=None
 if installed:
  report=json.loads((ex.t.root/'installed-window-preparation.json').read_text());session=Path(report['private_session']);runtime=session/'display.elf';media=session/'state.raw'
  if not session.resolve().is_relative_to(ex.t.root/'build') or session.is_symlink() or runtime.is_symlink() or media.is_symlink():raise ValueError('Only owned private prepared media admitted')
  if digest_file(runtime)!=report['runtime_sha256'] or digest_file(media)!=report['media_sha256'] or any(digest_file(ROOT/p)!=h for p,h in report['source_sha256'].items()):raise ValueError('Prepared installed executable or sources changed')
  program_hash=report['application_sha256']
 else:
  program=folder/'syncscan-graphics-window.elf'
  manifest=json.loads((folder/'production-window-build.json').read_text())
  if digest_file(program)!=manifest['binary_sha256'] or any(digest_file(ROOT/p)!=h for p,h in manifest['source_sha256'].items()):raise ValueError('Rebuild current owned interactive source')
  shutil.copyfile(program,ex.folder/'window-program.elf')
  (ex.folder/'window-program.S').write_text('.section .rodata.program,"a"\n.balign 4\n.global ss_program_start,ss_program_end\nss_program_start:\n.incbin "window-program.elf"\nss_program_end:\n')
  objects=usb_build(ex);runtime=ex.folder/'interactive-display.elf'
  ex.t.command([*ex.flags,'-static','-Wl,--build-id=none','-Wl,-T,runtime.ld','start.S','runtime.c','window-program.S',*objects,'-DSS_COMPAT_SERVICES','-DSS_COMPAT_USB','-DSS_COMPAT_EMBEDDED_PROGRAM','-DSS_COMPAT_DISPLAY_HALT','-o',runtime],ex.folder,'interactive-runtime-build',seconds=30)
  program_hash=digest_file(program)
 subprocess.run(['/usr/bin/xcrun','swift','build','--package-path',ROOT/'manager','--product','RadioBridgeProbe'],check=True,capture_output=True,timeout=180)
 probe=Path(subprocess.check_output(['/usr/bin/xcrun','swift','build','--package-path',ROOT/'manager','--show-bin-path'],text=True).strip())/'RadioBridgeProbe'
 if bundle:
  root=Path(tempfile.mkdtemp(prefix='native-acceptance-',dir=ex.t.root/'build'))
  shutil.copyfile(runtime,root/'display.elf')
  if media:
   subprocess.run(['/bin/cp','-c',str(media),str(root/'owned-emmc.raw')],check=True,capture_output=True,timeout=10)
   if digest_file(root/'owned-emmc.raw')!=report['media_sha256']:raise ValueError('Owned cloned disk changed')
  (root/'keymaps').mkdir();shutil.copyfile(ex.t.root/'sources/qemu-10.1.2/pc-bios/keymaps/en-us',root/'keymaps/en-us')
  app=root/'SyncScan Compatibility Lab.app';binary=app/'Contents/MacOS/RadioBridgeProbe';binary.parent.mkdir(parents=True)
  shutil.copyfile(probe,binary);binary.chmod(0o700)
  info={'CFBundleExecutable':'RadioBridgeProbe','CFBundleIdentifier':'com.syncscan.compatibility-acceptance','CFBundleName':'SyncScan Compatibility Lab','CFBundlePackageType':'APPL','CFBundleVersion':'1','NSHighResolutionCapable':True,'SSOwnedGuestDirectory':str(root),'SSOwnedEmulator':str(ex.qemu),'SSOwnedInstalledMedia':installed}
  (app/'Contents/Info.plist').write_bytes(plistlib.dumps(info))
  subprocess.run(['/usr/bin/codesign','--force','--sign','-',app],check=True,capture_output=True,timeout=30)
  print(json.dumps({'app':str(app),'own_runtime_sha256':digest_file(runtime),'own_ARM_application_sha256':program_hash,'installed_filesystem':installed,'media_sha256':digest_file(media) if media else None,'factory_SYNC':False,'QNX':False,'installed':False}),flush=True)
  return
 with tempfile.TemporaryDirectory(prefix='ss-native-window-',dir='/private/tmp') as temp:
  root=Path(temp);shutil.copyfile(runtime,root/'display.elf');(root/'keymaps').mkdir();shutil.copyfile(ex.t.root/'sources/qemu-10.1.2/pc-bios/keymaps/en-us',root/'keymaps/en-us')
  print('Internal actual ARM window starting; bounded90seconds, not QNX or factory SYNC.',flush=True)
  subprocess.run([probe,root,ex.qemu,'--engineering-window'],check=True,timeout=100)
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('--bundle',action='store_true');p.add_argument('--installed',action='store_true');a=p.parse_args();main(a.bundle,a.installed)
