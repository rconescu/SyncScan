#!/usr/bin/env python3
"""Execute actual production ELF from authenticated persistent guest storage.
Delivery uses bounded reference eMMC or (--usb) actual read-only FAT32 MSC.
Neither path is FMods or physical APIM qualification.
"""
import json,struct,time,shutil,tempfile,secrets,subprocess,re
from pathlib import Path
from qualify_compat_fs import experiment,execute_media,region_hash
from build_compat_fs import build
from syncscan.package import ROOT
from syncscan.offline_deployment import create_bundle
from syncscan.packages import digest_file
from syncscan.integrity import atomic_json
from syncscan.boot_trace import summarize

def qualify(usb=False,prepare_window=False,gles=False):
 if gles and (not usb or prepare_window):raise ValueError('GLES qualification requires actual USB delivery and headless lifecycle mode')
 if prepare_window and not usb:raise ValueError('Installed native window preparation requires actual USB delivery')
 ex,_=experiment();folder=Path(tempfile.mkdtemp(prefix='install-session-',dir=ex.t.root/'build'))
 app=ex.t.root/('build/sdl-gles' if gles else 'build/sdl-compat')/('syncscan-graphics-window.elf' if prepare_window else 'syncscan-graphics.elf');receipt=json.loads((app.parent/('production-window-build.json' if prepare_window else 'production-build.json')).read_text())
 if digest_file(app)!=receipt['binary_sha256'] or not receipt['production_source'] or receipt['simulated_vehicle']:raise ValueError('Actual own production ELF missing')
 if any(digest_file(ROOT/p)!=h for p,h in receipt['source_sha256'].items()):raise ValueError('Production ELF source binding is stale')
 actual_qemu=ex.qemu
 if gles:
  graphics=Path.home()/'Library/Caches/SyncScanEngineering/software-graphics';reviewed=json.loads((graphics/'guest-EGL-qualification.json').read_text());bridge=graphics/'build/bridge/syncscan-graphics-bridge'
  if digest_file(bridge)!=reviewed['host_bridge_sha256'] or any(digest_file(ROOT/p)!=v for p,v in reviewed['source_sha256'].items() if not p.startswith('manager/')):raise ValueError('Reviewed graphics bridge/source changed')
  paths=[bridge.parent,graphics/'build/egl-core',graphics/'build/softpipe/src/gallium/targets/osmesa',graphics/'build/softpipe/src/mapi/shared-glapi']
  ex.t.profile.write_text(ex.t.profile.read_text().replace('(allow file-read* ','(allow file-read* '+' '.join('(subpath '+json.dumps(str(p))+')' for p in paths)+' ',1).replace('(subpath "/dev")','(literal "/dev/null") (literal "/dev/random") (literal "/dev/urandom") (subpath "/dev/fd")'))
  ex.t.env.update(GALLIUM_DRIVER='softpipe',MESA_SHADER_CACHE_DISABLE='true',MESA_GLTHREAD='false',ASAN_OPTIONS='detect_leaks=0:abort_on_error=1:halt_on_error=1',UBSAN_OPTIONS='halt_on_error=1:print_stacktrace=0');ex.qemu=bridge
 raw=app.read_bytes();identity=bytes.fromhex(digest_file(app));key=secrets.token_bytes(32);vehicle=secrets.token_bytes(32);hardware=secrets.token_bytes(32)
 def array(name,data):return 'static const unsigned char '+name+'[32]={'+','.join(str(b) for b in data)+'};\n'
 (ex.folder/'deployment-trust.h').write_text('/* Ephemeral own-code lab trust, not Owner deployment authority. */\n'+array('deploy_key',key)+array('deploy_vehicle',vehicle)+array('deploy_hardware',hardware)+array('deploy_app_hash',identity)+'static const unsigned deploy_app_bytes='+str(len(raw))+';\n')
 (ex.folder/'deployment-trust.h').chmod(0o600)
 view=ex.folder/'libsyncscan-compat-install.so.1';decl=ex.folder/'install-import.S';decl.write_text('.text\n.global ss_compat_install\n.type ss_compat_install,%function\nss_compat_install:\n udf #0\n.size ss_compat_install,.-ss_compat_install\n')
 ex.t.command([*ex.flags,'-shared','-Wl,-soname,libsyncscan-compat-install.so.1',decl,'-o',view],ex.folder,'install-import',seconds=30)
 shutil.copyfile(ROOT/'emulation/compat/install_probe.c',ex.folder/'install_probe.c');client=ex.program(ex.folder/'install_probe.c','installer',[view])
 runtime=build(ex,deployment=True,usb_package=gles,gles=gles);runtime_hash=digest_file(runtime)
 usb_runtime=runtime if gles else build(ex,deployment=True,usb_package=True) if usb else None
 if usb:
  from build_compat_fat import writer
  image_writer=writer(ex)
 usb_state={'image':None,'count':0,'images':[]}
 shutil.copyfile(ROOT/'emulation/compat/fs_format_probe.c',ex.folder/'fs_format_probe.c');formatter=ex.program(ex.folder/'fs_format_probe.c','install-formatter',[ex.folder/'libsyncscan-compat-fs.so.1'])
 format_runtime=build(ex,formatter=True);disk=folder/'state.raw'
 with disk.open('wb') as f:f.truncate(64*1024**2)
 execute_media(ex,formatter,format_runtime,disk,'install-format-owned-blank')
 def deliver(target,bundle):
  if usb:
   if usb_state['image']:usb_state['image'].unlink()
   usb_state['count']+=1;image=folder/('usb-'+str(usb_state['count'])+'.raw');payload=folder/'own-package.ssp';payload.write_bytes(bundle)
   out=ex.t.command([image_writer,image,payload],folder,'usb-image-create-'+str(usb_state['count']),seconds=30)
   if 'SS_OWNED_FAT32_IMAGE_AND_PACKAGE_CREATED' not in out:raise ValueError('No actual owned FAT image')
   payload.unlink();usb_state['image']=image;usb_state['images'].append({'image_sha256':digest_file(image),'package_sha256':__import__('hashlib').sha256(bundle).hexdigest()});return
  with target.open('r+b') as f:f.seek(8*1024**2);f.write(struct.pack('<II',len(bundle),0x5353504b).ljust(512,b'\0'));f.write(bundle);f.flush()
 def install(target,label,expected=0,selected_runtime=None):
  return execute_media(ex,client,selected_runtime or usb_runtime or runtime,target,label,expected,usb_state['image'] if usb else None)
 def clone(name,source=disk):
  out=folder/(name+'.raw');subprocess.run(['/bin/cp','-c',str(source),str(out)],check=True,capture_output=True,timeout=10);return out
 def boot(target,label):
  # Header only selects verified installed boot. Raw program slot is zeroed:
  # this proves the application was read from littlefs rather than raw staging.
  with target.open('r+b') as f:f.write(struct.pack('<IIIQ',0x4c455353,52,1,int(time.time())).ljust(512,b'\0'));f.write(bytes(len(raw)))
  before=region_hash(target)
  args=[ex.qemu,'-M','syncscan-omap5-components','-m','256M','-smp','1','-accel','tcg,thread=single','-nodefaults','-nic','none','-display','none','-monitor','none','-serial','stdio','-d','int,unimp,guest_errors','-semihosting-config','enable=on,target=native','-device','loader,file='+str(runtime)+',cpu-num=0','-drive','if=sd,index=0,file='+str(target)+',format=raw,cache=writethrough']
  output=ex.t.command(args,ex.folder,label,seconds=60)
  if not all(s in output for s in ('SS_COMPAT_VERIFIED_INSTALLED_BOOT','SS_NATIVE_GRAPHICS_ENGINE simulated=0 modules=0 fresh_park=0 apim_only=1','SS_COMPAT_PROCESS_EXIT')):raise ValueError('Actual installed production execution absent')
  if gles and not all(marker in output for marker in ['SS_HOST_EGL_RESOURCES contexts=0 surfaces=0','SS_HOST_GL_BRIDGE_REAPED']):raise ValueError('Actual installed GLES cleanup absent')
  if region_hash(target)!=before:raise ValueError('Read-only boot changed persistent activation')
  return {'output':output,'trace':summarize(output.encode()),'raw_program_slot_zeroed':True,'filesystem_unchanged':True}
 first=create_bundle({'SyncScan.elf':raw},key=key,vehicle=vehicle,hardware=hardware)
 # Actual authentication/identity/content/replay failures must not change FS.
 rejects={}
 variants={}
 bad=bytearray(first);bad[-1]^=1;variants['bad-authentication']=bytes(bad)
 bad=bytearray(first);bad[300]^=1;variants['corrupt-content']=bytes(bad)
 variants['wrong-vehicle']=create_bundle({'SyncScan.elf':raw},key=key,vehicle=secrets.token_bytes(32),hardware=hardware)
 variants['code-not-allowlisted']=create_bundle({'SyncScan.elf':raw+b'x'},key=key,vehicle=vehicle,hardware=hardware)
 for name,bundle in ([] if prepare_window else variants.items()):
  deliver(disk,bundle);row=install(disk,'install-refuse-'+name,39)
  reasons={'bad-authentication':'offline package authentication failed','corrupt-content':'offline payload hash mismatch','wrong-vehicle':'vehicle or hardware identity mismatch','code-not-allowlisted':'SS_INSTALL_CODE_ALLOWLIST_REFUSED'}
  if reasons[name] not in row['output']:raise ValueError('Wrong refusal path: '+name)
  if row['filesystem_before_sha256']!=row['filesystem_after_sha256']:raise ValueError('Rejected candidate changed persistent state')
  rejects[name]=row
 deliver(disk,first)
 if usb and not prepare_window:
  absent=execute_media(ex,client,usb_runtime,disk,'install-no-USB',39)
  if 'SS_USB_MSC_ENUMERATION_TIMEOUT' not in absent['output'] or absent['filesystem_before_sha256']!=absent['filesystem_after_sha256']:raise ValueError('Missing USB was not safely refused')
  rejects['missing-USB']=absent
  broken=clone('corrupt-FAT',usb_state['image'])
  with broken.open('r+b') as stream:stream.seek(510);stream.write(b'\0\0')
  damaged=execute_media(ex,client,usb_runtime,disk,'install-corrupt-USB-FAT',39,broken)
  if 'SS_USB_FAT_MOUNT_FAILED' not in damaged['output'] or damaged['filesystem_before_sha256']!=damaged['filesystem_after_sha256']:raise ValueError('Corrupt FAT was not safely refused')
  rejects['corrupt-FAT']=damaged;broken.unlink()
 installed=install(disk,'install-initial')
 if usb and 'SS_USB_REAL_FAT_PACKAGE_BYTES='+str(len(first)) not in installed['output']:raise ValueError('No actual USB package-read receipt')
 if prepare_window:
  native_runtime=build(ex,deployment=True,usb_package=True,display=True)
  with disk.open('r+b') as f:f.write(struct.pack('<IIIQ',0x4c455353,52,1,int(time.time())).ljust(512,b'\0'));f.write(bytes(len(raw)))
  shutil.copyfile(native_runtime,folder/'display.elf');shutil.copyfile(ex.folder/'deployment-trust.h',folder/'private-lab-trust.h')
  report={'kind':'own-USB-installed-native-window-preparation','graphical_acceptance':False,'USB_install':installed,'application_sha256':identity.hex(),'application_bytes':len(raw),'runtime_sha256':digest_file(native_runtime),'media_sha256':digest_file(disk),'raw_program_slot_zeroed':True,'QNX':False,'factory':False,'FMods':False,'physical':False,'private_session':str(folder),'source_sha256':{str(p.relative_to(ROOT)):digest_file(p) for p in [*sorted((ROOT/'emulation/compat').rglob('*')),ROOT/'tools/build_compat_fs.py',ROOT/'tools/build_compat_fat.py',ROOT/'tools/build_compat_usb.py',ROOT/'tools/qualify_compat_fs.py',Path(__file__)] if p.is_file()}}
  atomic_json(ex.t.root/'installed-window-preparation.json',report);return report
 executed=boot(disk,'install-launch-production');frozen=clone('immutable-initial');frozen_hash=digest_file(frozen)
 import hashlib
 second=create_bundle({'SyncScan.elf':raw},key=key,vehicle=vehicle,hardware=hardware,generation=2,base_digest=hashlib.sha256(first).digest())
 deliver(disk,second);updated=install(disk,'install-update')
 count=int(re.search(r'CATEGORY=1 SECTORS=(\d+)',updated['output'])[1]);faults=[]
 for point in sorted({1,max(1,count//2),count}):
  cut=clone('cut-'+str(point),frozen);deliver(cut,second);cut_runtime=build(ex,deployment=True,cut_after=point,usb_package=usb,gles=gles)
  stopped=install(cut,'install-interrupt-'+str(point),42,cut_runtime)
  if 'SS_FS_INTERRUPTED_AFTER_REAL_SECTOR_WRITE' not in stopped['output']:raise ValueError('No real interruption')
  faults.append({'after_actual_sector_write':point,'interruption':stopped,'boot':boot(cut,'install-recover-'+str(point))});cut.unlink()
 deliver(disk,first);replay=install(disk,'install-refuse-replay',39)
 if replay['filesystem_before_sha256']!=replay['filesystem_after_sha256']:raise ValueError('Replay modified active state')
 recovery=create_bundle({'SyncScan.elf':raw},key=key,vehicle=vehicle,hardware=hardware,category='recovery',generation=3,base_digest=hashlib.sha256(second).digest())
 deliver(disk,recovery);restored=install(disk,'install-recovery');reexecuted=boot(disk,'install-recovered-production')
 if digest_file(frozen)!=frozen_hash or digest_file(runtime)!=runtime_hash:raise ValueError('Immutable baseline/runtime changed')
 report={'kind':'actual-authenticated-persistent-production-ELF-installation','first':installed,'launch':executed,'update_same_exact_application_object':updated,'faults':faults,'recovery':restored,'recovered_launch':reexecuted,'refusals':rejects,'replay':replay,'application_sha256':identity.hex(),'application_bytes':len(raw),'immutable_baseline_sha256':frozen_hash,'runtime_sha256':runtime_hash,'delivery':'read-only FAT32 USB MSC/SCSI' if usb else 'bounded reference eMMC extent, not USB','objects':1,'activation_record_bytes':264,'recovery_generation':3,'QNX':False,'factory':False,'FMods':False,'USB_installation':usb,'actual_GLES_renderer':gles,'actual_emulator_sha256':digest_file(actual_qemu),'host_graphics_bridge_sha256':digest_file(ex.qemu) if gles else None,'USB_images_read_only':usb_state['images'],'physical':False,'anti_snapshot_rollback':False,'private_session':str(folder),'source_sha256':{str(p.relative_to(ROOT)):digest_file(p) for p in [*sorted((ROOT/'emulation/compat').rglob('*')),ROOT/'tools/build_compat_fs.py',ROOT/'tools/build_compat_fat.py',ROOT/'tools/build_compat_usb.py',ROOT/'tools/qualify_compat_fs.py',ROOT/'core/src/offline.c',ROOT/'core/include/syncscan/offline.h',Path(__file__)] if p.is_file()}}
 atomic_json(ex.t.root/('USB-GLES-installation-qualification.json' if gles else 'USB-installation-qualification.json' if usb else 'installation-qualification.json'),report);return report
if __name__=='__main__':
 import sys
 print(json.dumps(qualify('--usb' in sys.argv,'--prepare-window' in sys.argv,'--gles' in sys.argv),indent=2))
