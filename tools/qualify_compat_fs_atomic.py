#!/usr/bin/env python3
"""Real guest atomic publication, sector-write interruption and rollback.
Every disk is a new owned sparse file/APFS clone; no physical/returned media.
"""
import json,re,shutil,subprocess,tempfile
from pathlib import Path
from qualify_compat_fs import experiment,execute_media,region_hash
from build_compat_fs import build
from syncscan.package import ROOT
from syncscan.packages import digest_file
from syncscan.integrity import atomic_json

def qualify():
 ex,_=experiment();source=ex.folder/'fs_atomic_probe.c';shutil.copyfile(ROOT/'emulation/compat/fs_atomic_probe.c',source)
 programs={}
 for role in range(1,6):
  ex.flags.append('-DSS_FS_ATOMIC_ROLE='+str(role));programs[role]=ex.program(source,'atomic-'+str(role),[ex.folder/'libsyncscan-compat-fs.so.1']);ex.flags.pop()
 shutil.copyfile(ROOT/'emulation/compat/fs_format_probe.c',ex.folder/'fs_format_probe.c')
 formatter=ex.program(ex.folder/'fs_format_probe.c','atomic-formatter',[ex.folder/'libsyncscan-compat-fs.so.1'])
 runtime=build(ex);runtime_sha=digest_file(runtime);format_runtime=build(ex,formatter=True)
 folder=Path(tempfile.mkdtemp(prefix='fs-atomic-',dir=ex.t.root/'build'));baseline=folder/'baseline.raw'
 with baseline.open('wb') as f:f.truncate(64*1024**2)
 execute_media(ex,formatter,format_runtime,baseline,'atomic-blank-format')
 initial=execute_media(ex,programs[1],runtime,baseline,'atomic-initialize')
 if 'SS_FS_ATOMIC_VALID=A ' not in initial['output']:raise ValueError('No verified old activation')
 frozen=digest_file(baseline)
 def clone(name,src=baseline):
  target=folder/(name+'.raw')
  # macOS native clonefile via cp; absence fails rather than duplicating images.
  subprocess.run(['/bin/cp','-c',str(src),str(target)],check=True,capture_output=True,timeout=10)
  if target.is_symlink() or target.stat().st_size!=64*1024**2:raise ValueError('Invalid owned clone')
  return target
 updated=clone('updated');complete=execute_media(ex,programs[2],runtime,updated,'atomic-complete-update')
 match=re.search(r'SS_FS_ATOMIC_VALID=B SS_FS_IO_SECTORS=(\d+)',complete['output'])
 if not match:raise ValueError('Actual new activation and I/O count absent')
 count=int(match[1]);points=sorted({1,2,max(1,count//4),max(1,count//2),max(1,count-1),count})
 if count<4:raise ValueError('No meaningful actual update writes')
 faults=[]
 for point in points:
  disk=clone('cut-'+str(point));cut_runtime=build(ex,cut_after=point)
  stopped=execute_media(ex,programs[2],cut_runtime,disk,'atomic-interrupt-'+str(point),42)
  if 'SS_FS_INTERRUPTED_AFTER_REAL_SECTOR_WRITE' not in stopped['output']:raise ValueError('No actual interrupted write')
  restored=execute_media(ex,programs[3],runtime,disk,'atomic-recover-'+str(point))
  found=re.search(r'SS_FS_ATOMIC_VALID=([AB]) ',restored['output'])
  if not found:raise ValueError('Interrupted activation not validated')
  faults.append({'after_actual_sector_write':point,'recovered':found[1],'interruption':stopped,'recovery':restored})
  # Only this freshly created disposable clone is removed, after VM exit/proof.
  disk.unlink()
 corrupt=clone('corrupt-pointer',updated);execute_media(ex,programs[4],runtime,corrupt,'atomic-corrupt-owned-fixture')
 rejected=execute_media(ex,programs[3],runtime,corrupt,'atomic-corrupt-activation-rejected',38)
 if rejected['filesystem_before_sha256']!=rejected['filesystem_after_sha256']:raise ValueError('Read-only rejection modified data')
 rollback=execute_media(ex,programs[5],runtime,corrupt,'atomic-last-good-restoration')
 if 'SS_FS_ATOMIC_VALID=A ' not in rollback['output']:raise ValueError('Last-good restoration not verified')
 if digest_file(baseline)!=frozen:raise ValueError('Immutable baseline changed')
 if digest_file(runtime)!=runtime_sha:raise ValueError('Recovery runtime was overwritten by a fault variant')
 report={'kind':'actual-ARM-file-activation-and-interrupted-write-recovery','initial':initial,'complete':complete,
 'actual_update_sector_writes':count,'faults':faults,'corrupt_activation_rejected':rejected,'last_good_restored':rollback,
 'immutable_baseline_sha256':frozen,'recovery_runtime_sha256':runtime_sha,'program_sha256':{str(k):digest_file(v) for k,v in programs.items()},'APFS_copy_on_write':True,'owned_transient_clones_cleaned':len(faults),
 'QNX':False,'physical':False,'native_application_installation':False,'FMods':False,'USB_installation':False,
 'private_session':str(folder),'source_sha256':{str(p.relative_to(ROOT)):digest_file(p) for p in [*sorted((ROOT/'emulation/compat').rglob('*')),ROOT/'tools/build_compat_fs.py',ROOT/'tools/qualify_compat_fs.py',ROOT/'tools/syncscan/engineering_source.py',Path(__file__)] if p.is_file()}}
 atomic_json(ex.t.root/'filesystem-atomic-qualification.json',report);return report
if __name__=='__main__':print(json.dumps(qualify(),indent=2))
