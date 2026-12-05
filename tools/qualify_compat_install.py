#!/usr/bin/env python3
"""Execute actual production ELF from authenticated persistent guest storage.
Delivery uses a bounded raw reference-card extent, NOT USB/FMods/physical media.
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

def qualify():
 ex,_=experiment();folder=Path(tempfile.mkdtemp(prefix='install-session-',dir=ex.t.root/'build'))
 app=ex.t.root/'build/sdl-compat/syncscan-graphics.elf';receipt=json.loads((app.parent/'production-build.json').read_text())
 if digest_file(app)!=receipt['binary_sha256'] or not receipt['production_source'] or receipt['simulated_vehicle']:raise ValueError('Actual own production ELF missing')
 if any(digest_file(ROOT/p)!=h for p,h in receipt['source_sha256'].items()):raise ValueError('Production ELF source binding is stale')
 raw=app.read_bytes();identity=bytes.fromhex(digest_file(app));key=secrets.token_bytes(32);vehicle=secrets.token_bytes(32);hardware=secrets.token_bytes(32)
 def array(name,data):return 'static const unsigned char '+name+'[32]={'+','.join(str(b) for b in data)+'};\n'
 (ex.folder/'deployment-trust.h').write_text('/* Ephemeral own-code lab trust, not Owner deployment authority. */\n'+array('deploy_key',key)+array('deploy_vehicle',vehicle)+array('deploy_hardware',hardware)+array('deploy_app_hash',identity)+'static const unsigned deploy_app_bytes='+str(len(raw))+';\n')
 (ex.folder/'deployment-trust.h').chmod(0o600)
 view=ex.folder/'libsyncscan-compat-install.so.1';decl=ex.folder/'install-import.S';decl.write_text('.text\n.global ss_compat_install\n.type ss_compat_install,%function\nss_compat_install:\n udf #0\n.size ss_compat_install,.-ss_compat_install\n')
 ex.t.command([*ex.flags,'-shared','-Wl,-soname,libsyncscan-compat-install.so.1',decl,'-o',view],ex.folder,'install-import',seconds=30)
 shutil.copyfile(ROOT/'emulation/compat/install_probe.c',ex.folder/'install_probe.c');client=ex.program(ex.folder/'install_probe.c','installer',[view])
 runtime=build(ex,deployment=True);runtime_hash=digest_file(runtime)
 shutil.copyfile(ROOT/'emulation/compat/fs_format_probe.c',ex.folder/'fs_format_probe.c');formatter=ex.program(ex.folder/'fs_format_probe.c','install-formatter',[ex.folder/'libsyncscan-compat-fs.so.1'])
 format_runtime=build(ex,formatter=True);disk=folder/'state.raw'
 with disk.open('wb') as f:f.truncate(64*1024**2)
 execute_media(ex,formatter,format_runtime,disk,'install-format-owned-blank')
 def deliver(target,bundle):
  with target.open('r+b') as f:f.seek(8*1024**2);f.write(struct.pack('<II',len(bundle),0x5353504b).ljust(512,b'\0'));f.write(bundle);f.flush()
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
 for name,bundle in variants.items():
  deliver(disk,bundle);row=execute_media(ex,client,runtime,disk,'install-refuse-'+name,39)
  if row['filesystem_before_sha256']!=row['filesystem_after_sha256']:raise ValueError('Rejected candidate changed persistent state')
  rejects[name]=row
 deliver(disk,first);installed=execute_media(ex,client,runtime,disk,'install-initial')
 executed=boot(disk,'install-launch-production');frozen=clone('immutable-initial');frozen_hash=digest_file(frozen)
 import hashlib
 second=create_bundle({'SyncScan.elf':raw},key=key,vehicle=vehicle,hardware=hardware,generation=2,base_digest=hashlib.sha256(first).digest())
 deliver(disk,second);updated=execute_media(ex,client,runtime,disk,'install-update')
 count=int(re.search(r'CATEGORY=1 SECTORS=(\d+)',updated['output'])[1]);faults=[]
 for point in sorted({1,max(1,count//2),count}):
  cut=clone('cut-'+str(point),frozen);deliver(cut,second);cut_runtime=build(ex,deployment=True,cut_after=point)
  stopped=execute_media(ex,client,cut_runtime,cut,'install-interrupt-'+str(point),42)
  if 'SS_FS_INTERRUPTED_AFTER_REAL_SECTOR_WRITE' not in stopped['output']:raise ValueError('No real interruption')
  faults.append({'after_actual_sector_write':point,'interruption':stopped,'boot':boot(cut,'install-recover-'+str(point))});cut.unlink()
 deliver(disk,first);replay=execute_media(ex,client,runtime,disk,'install-refuse-replay',39)
 if replay['filesystem_before_sha256']!=replay['filesystem_after_sha256']:raise ValueError('Replay modified active state')
 recovery=create_bundle({'SyncScan.elf':raw},key=key,vehicle=vehicle,hardware=hardware,category='recovery',generation=3,base_digest=hashlib.sha256(second).digest())
 deliver(disk,recovery);restored=execute_media(ex,client,runtime,disk,'install-recovery');reexecuted=boot(disk,'install-recovered-production')
 if digest_file(frozen)!=frozen_hash or digest_file(runtime)!=runtime_hash:raise ValueError('Immutable baseline/runtime changed')
 report={'kind':'actual-authenticated-persistent-production-ELF-installation','first':installed,'launch':executed,'update_same_exact_application_object':updated,'faults':faults,'recovery':restored,'recovered_launch':reexecuted,'refusals':rejects,'replay':replay,'application_sha256':identity.hex(),'application_bytes':len(raw),'immutable_baseline_sha256':frozen_hash,'runtime_sha256':runtime_hash,'delivery':'bounded reference eMMC extent, not USB','objects':1,'activation_record_bytes':264,'recovery_generation':3,'QNX':False,'factory':False,'FMods':False,'USB_installation':False,'physical':False,'anti_snapshot_rollback':False,'private_session':str(folder),'source_sha256':{str(p.relative_to(ROOT)):digest_file(p) for p in [*sorted((ROOT/'emulation/compat').rglob('*')),ROOT/'tools/build_compat_fs.py',ROOT/'core/src/offline.c',ROOT/'core/include/syncscan/offline.h',Path(__file__)] if p.is_file()}}
 atomic_json(ex.t.root/'installation-qualification.json',report);return report
if __name__=='__main__':print(json.dumps(qualify(),indent=2))
