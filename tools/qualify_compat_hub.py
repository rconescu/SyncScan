#!/usr/bin/env python3
"""Actual HS hub, interleaved USB input/package reads, unplug and installed boot.
Only own compiled code and newly created regular images; no factory/QNX/FMods.
"""
import json,shutil,struct,tempfile,secrets,subprocess,time
from pathlib import Path
from qualify_compat_fs import experiment,execute_media
from build_compat_fs import build
from build_compat_fat import writer
from syncscan.package import ROOT
from syncscan.packages import digest_file
from syncscan.offline_deployment import create_bundle
from syncscan.integrity import atomic_json

def qualify(gles=False):
 ex,_=experiment();folder=Path(tempfile.mkdtemp(prefix='hub-session-',dir=ex.t.root/'build'))
 app=ex.t.root/('build/sdl-gles/syncscan-graphics.elf' if gles else 'build/sdl-compat/syncscan-graphics.elf');app_report=json.loads((app.parent/'production-build.json').read_text())
 if digest_file(app)!=app_report['binary_sha256'] or any(digest_file(ROOT/p)!=v for p,v in app_report['source_sha256'].items()):raise ValueError('Actual production source/binary binding changed')
 key,vehicle,hardware=[secrets.token_bytes(32) for _ in range(3)];app_hash=bytes.fromhex(digest_file(app))
 def array(name,data):return 'static const unsigned char '+name+'[32]={'+','.join(map(str,data))+'};\n'
 (ex.folder/'deployment-trust.h').write_text('/* Private ephemeral research trust, never physical authorization. */\n'+array('deploy_key',key)+array('deploy_vehicle',vehicle)+array('deploy_hardware',hardware)+array('deploy_app_hash',app_hash)+'static const unsigned deploy_app_bytes='+str(app.stat().st_size)+';\n');(ex.folder/'deployment-trust.h').chmod(0o600)
 api=['ss_compat_install','ss_compat_stage_installed_boot','ss_usb_storage_present']
 view=ex.folder/'libsyncscan-hub-client.so.1';src=ex.folder/'hub-imports.S';src.write_text('.text\n'+''.join('.global '+n+'\n.type '+n+',%function\n'+n+':\n udf #0\n.size '+n+',.-'+n+'\n' for n in api))
 ex.t.command([*ex.flags,'-shared','-Wl,-soname,libsyncscan-hub-client.so.1',src,'-o',view],ex.folder,'hub-import-view',seconds=30)
 shutil.copyfile(ROOT/'emulation/compat/install_touch_probe.c',ex.folder/'install_touch_probe.c');client=ex.program(ex.folder/'install_touch_probe.c','install-touch-client',[view,ex.folder/'libsyncscan-compat-fs.so.1'])
 negative_runtime=build(ex,deployment=True,usb_package=True,hub=True);runtime=build(ex,deployment=True,usb_package=True,hub=True,display=True,gles=gles,dma=gles)
 shutil.copyfile(ROOT/'emulation/compat/fs_format_probe.c',ex.folder/'fs_format_probe.c');formatter=ex.program(ex.folder/'fs_format_probe.c','hub-formatter',[ex.folder/'libsyncscan-compat-fs.so.1']);format_runtime=build(ex,formatter=True)
 disk=folder/'state.raw'
 with disk.open('wb') as stream:stream.truncate(64*1024**2)
 execute_media(ex,formatter,format_runtime,disk,'hub-owned-blank-format')
 with disk.open('r+b') as stream:stream.write(struct.pack('<IIIQ',0x4c455353,client.stat().st_size,0,int(time.time())).ljust(512,b'\0'));stream.write(client.read_bytes())
 bundle=create_bundle({'SyncScan.elf':app.read_bytes()},key=key,vehicle=vehicle,hardware=hardware);package=folder/'own.ssp';package.write_bytes(bundle);usb=folder/'usb.raw'
 host_writer=writer(ex);ex.t.command([host_writer,usb,package],folder,'hub-FAT-image-created',seconds=30);package.unlink()
 frozen={disk:digest_file(disk),usb:digest_file(usb)}
 args=[ex.qemu,'-M','syncscan-omap5-components','-m','256M','-smp','1','-accel','tcg,thread=single','-nodefaults','-nic','none','-display','none','-monitor','none','-serial','stdio','-semihosting-config','enable=on,target=native','-device','loader,file='+str(negative_runtime)+',cpu-num=0','-drive','if=sd,index=0,file='+str(disk)+',format=raw,cache=writethrough,snapshot=on','-device','usb-hub,bus=usb-bus.0,port=1,ports=2','-device','usb-tablet,bus=usb-bus.0,port=1.1,usb_version=2','-drive','if=none,id=refUSB,file='+str(usb)+',format=raw,readonly=on','-device','usb-storage,bus=usb-bus.0,port=1.2,drive=refUSB']
 failed=ex.t.command(args,ex.folder,'hub-original-fullspeed-first-failure',seconds=20,expected=1)
 if 'speed mismatch' not in failed or '(full speed)' not in failed or '(high speed)' not in failed or 'SS_COMPAT_BOOT' in failed:raise ValueError('Original hub did not expose the expected pre-boot root-speed limitation: '+failed[-1800:])
 subprocess.run(['/usr/bin/xcrun','swift','build','--package-path',ROOT/'manager','--product','RadioBridgeProbe'],check=True,capture_output=True,timeout=180)
 probe=Path(subprocess.check_output(['/usr/bin/xcrun','swift','build','--package-path',ROOT/'manager','--show-bin-path'],text=True).strip())/'RadioBridgeProbe'
 backend=ex.qemu
 if gles:
  graphics=Path.home()/'Library/Caches/SyncScanEngineering/software-graphics';approved=json.loads((graphics/'guest-EGL-qualification.json').read_text());backend=graphics/'build/bridge/syncscan-graphics-bridge'
  if digest_file(backend)!=approved['host_bridge_sha256'] or any(digest_file(ROOT/p)!=value for p,value in approved['source_sha256'].items() if not p.startswith('manager/')):raise ValueError('Reviewed actual graphics bridge/source binding changed')
 records={}
 for trial,mode in enumerate(['--hub-disconnect','--hub-install','--hub-install','--hub-install']):
  if gles:mode+='-gles'
  with tempfile.TemporaryDirectory(prefix='ss-hub-',dir='/private/tmp') as name:
   root=Path(name);shutil.copyfile(runtime,root/'display.elf');(root/'keymaps').mkdir();shutil.copyfile(ex.t.root/'sources/qemu-10.1.2/pc-bios/keymaps/en-us',root/'keymaps/en-us')
   for source,target in [(disk,root/'owned-emmc.raw'),(usb,root/'owned-usb.raw')]:subprocess.run(['/bin/cp','-c',str(source),str(target)],check=True,capture_output=True,timeout=10)
   result=subprocess.run([probe,root,backend,mode],capture_output=True,text=True,timeout=75)
   (ex.t.root/'logs'/('hub-'+str(trial)+'-'+mode[2:]+'.txt')).write_text(result.stderr[:65536])
   if result.returncode:raise ValueError('Actual hub/guest acceptance failed: '+result.stderr[-3200:])
   receipt=json.loads(result.stdout)
   if any(digest_file(root/name)!=frozen[source] for source,name in [(disk,'owned-emmc.raw'),(usb,'owned-usb.raw')]):raise ValueError('Native owned source images changed')
   records[mode[2:]+'-'+str(trial)]=receipt
   if mode in ['--hub-install','--hub-install-gles']:
    cold=subprocess.run([probe,root,backend,'--hub-cold-boot-gles' if gles else '--hub-cold-boot'],capture_output=True,text=True,timeout=30)
    (ex.t.root/'logs'/('hub-'+str(trial)+'-cold-boot.txt')).write_text(cold.stderr[:65536])
    if cold.returncode:raise ValueError('Actual saved-COW cold boot failed: '+cold.stderr[-3200:])
    records['cold-boot-'+str(trial)]=json.loads(cold.stdout)
    if any(digest_file(root/name)!=frozen[source] for source,name in [(disk,'owned-emmc.raw'),(usb,'owned-usb.raw')]):raise ValueError('Cold boot changed immutable source')
   atomic_json(ex.t.root/'hub-engineering-progress.json',{'status':'actual-mode-passed-continuing','results':records,'source_media_unchanged':True,'QNX':False,'factory':False,'private_session':str(folder)})
 if any(digest_file(p)!=v for p,v in frozen.items()):raise ValueError('Immutable original image changed')
 report={'kind':'actual-concurrent-USB-HID-MSC-and-installed-production-boot','original_hub_failure':failed,'results':records,'source_image_hashes_unchanged':True,'production_application_sha256':digest_file(app),'production_application_bytes':app.stat().st_size,'actual_GLES_renderer':gles,'host_bridge_sha256':digest_file(backend) if gles else None,'client_sha256':digest_file(client),'runtime_sha256':digest_file(runtime),'emulator_sha256':digest_file(ex.qemu),'QNX':False,'factory':False,'FMods':False,'physical':False,'private_session':str(folder),'source_sha256':{str(p.relative_to(ROOT)):digest_file(p) for p in [*sorted((ROOT/'emulation/compat').rglob('*')),*sorted((ROOT/'manager/Sources/RadioEmulation').glob('*.swift')),ROOT/'manager/Sources/RadioBridgeProbe/main.swift',ROOT/'tools/build_compat_fs.py',ROOT/'tools/build_compat_fat.py',ROOT/'tools/build_compat_usb.py',ROOT/'tools/syncscan/qemu_usb_hub.py',Path(__file__)] if p.is_file()}}
 atomic_json(ex.t.root/('hub-GLES-qualification.json' if gles else 'hub-compatibility-qualification.json'),report);return report
if __name__=='__main__':
 import sys
 print(json.dumps(qualify('--gles' in sys.argv),indent=2))
