#!/usr/bin/env python3
"""Owned filesystem client and actual before/after guest service qualification."""
import argparse,json,shutil,struct,tempfile,time,hashlib
from pathlib import Path
from qualify_runtime_services import RuntimeExperiment
from syncscan.package import ROOT
from syncscan.packages import digest_file
from syncscan.integrity import atomic_json
from syncscan.boot_trace import summarize

API=['open','openat','mkdirat','close','fsync','fstat','fstatat','read','lseek','fcntl','renameat','unlinkat','getuid','time','fopen','fclose','fprintf','ss_fs_format_owned','ss_fs_programmed_sectors']

def experiment():
 ex=RuntimeExperiment();inc=ex.folder/'fs-include';shutil.copytree(ROOT/'emulation/compat/include',inc,dirs_exist_ok=True)
 ex.flags[ex.flags.index('-I'):ex.flags.index('-I')]=['-I',inc]
 shutil.copyfile(ROOT/'emulation/compat/fs_probe.c',ex.folder/'fs_probe.c')
 source=ex.folder/'fs-imports.S';source.write_text('.text\n'+''.join('.balign 4\n.global '+n+'\n.type '+n+',%function\n'+n+':\n udf #0\n.size '+n+',.-'+n+'\n' for n in API))
 view=ex.folder/'libsyncscan-compat-fs.so.1'
 ex.t.command([*ex.flags,'-shared','-Wl,-soname,libsyncscan-compat-fs.so.1',source,'-o',view],ex.folder,'fs-import-view',seconds=30)
 program=ex.program(ex.folder/'fs_probe.c','filesystem-client',[view]);return ex,program

def before():
 ex,program=experiment();out=ex.execute(program,ex.runtime(True),80,'filesystem-before')
 if 'unsupported import' not in out:raise ValueError('Missing filesystem did not fail explicitly')
 report={'kind':'actual-owned-filesystem-client-first-failure','client_sha256':digest_file(program),'trace':summarize(out.encode()),'output':out,'filesystem_implemented':False,'QNX':False,'physical':False}
 atomic_json(ex.t.root/'filesystem-before.json',report);return report

def region_hash(disk):
 with disk.open('rb') as f:f.seek(2*1024**2);return hashlib.sha256(f.read(4*1024**2)).hexdigest()

def execute_media(ex,program,runtime,disk,label,expected=0,usb=None):
 if ex.owned.get(program)!=digest_file(program) or disk.is_symlink() or not disk.resolve().is_relative_to(ex.t.root/'build') or disk.stat().st_size!=64*1024**2:raise ValueError('Only owned private test media and executable admitted')
 data=program.read_bytes()
 if len(data)>1048576:raise ValueError('Own executable media slot limit')
 with disk.open('r+b') as f:f.write(struct.pack('<IIIQ',0x4c455353,len(data),0,int(time.time())).ljust(512,b'\0'));f.write(data)
 before=region_hash(disk)
 args=[ex.qemu,'-M','syncscan-omap5-components','-m','256M','-smp','1','-accel','tcg,thread=single','-nodefaults','-nic','none','-display','none','-monitor','none','-serial','stdio','-d','int,unimp,guest_errors','-semihosting-config','enable=on,target=native',
 '-device','loader,file='+str(runtime)+',cpu-num=0','-drive','if=sd,index=0,file='+str(disk)+',format=raw,cache=writethrough']
 if usb:
  if usb.is_symlink() or not usb.resolve().is_relative_to(ex.t.root/'build') or usb.stat().st_size!=64*1024**2:raise ValueError('Only fresh owned USB image admitted')
  usb_before=digest_file(usb)
  args+=['-drive','if=none,id=referenceUSB,file='+str(usb)+',format=raw,readonly=on','-device','usb-storage,bus=usb-bus.0,drive=referenceUSB']
 output=ex.t.command(args,ex.folder,label,seconds=60,expected=expected)
 if usb and digest_file(usb)!=usb_before:raise ValueError('Read-only USB was modified')
 return {'output':output,'trace':summarize(output.encode()),'filesystem_before_sha256':before,'filesystem_after_sha256':region_hash(disk),'exit_code':expected}

def qualify():
 from build_compat_fs import build
 ex,program=experiment();records={}
 missing=ex.execute(program,ex.runtime(True),80,'filesystem-no-service-control')
 runtime=build(ex)
 shutil.copyfile(ROOT/'emulation/compat/fs_format_probe.c',ex.folder/'fs_format_probe.c')
 formatter=ex.program(ex.folder/'fs_format_probe.c','filesystem-formatter',[ex.folder/'libsyncscan-compat-fs.so.1'])
 format_runtime=build(ex,formatter=True)
 session=Path(tempfile.mkdtemp(prefix='fs-session-',dir=ex.t.root/'build'));disk=session/'owned-state.raw'
 with disk.open('wb') as f:f.truncate(64*1024**2)
 records['unknown_volume']=execute_media(ex,program,runtime,disk,'fs-unknown-volume',9)
 if 'SS_FS_ROOT_UNAVAILABLE' not in records['unknown_volume']['output'] or records['unknown_volume']['filesystem_before_sha256']!=records['unknown_volume']['filesystem_after_sha256']:raise ValueError('Unknown filesystem was modified or accepted')
 records['format_disabled']=execute_media(ex,formatter,runtime,disk,'fs-format-disabled',21)
 if records['format_disabled']['filesystem_before_sha256']!=records['format_disabled']['filesystem_after_sha256']:raise ValueError('Disabled formatter changed data')
 records['explicit_blank_format']=execute_media(ex,formatter,format_runtime,disk,'fs-explicit-blank-format')
 for counter in (1,2):
  row=execute_media(ex,program,runtime,disk,'fs-cold-boot-'+str(counter))
  if 'SS_FS_ACTUAL_WRITE_SYNC_READBACK_AND_REFUSALS_PASS' not in row['output'] or 'SS_FS_BOOT_COUNTER='+str(counter)+'\n' not in row['output']:raise ValueError('Actual persistent counter or refusal acceptance failed')
  records['cold_boot_'+str(counter)]=row
 records['nonblank_format_refused']=execute_media(ex,formatter,format_runtime,disk,'fs-nonblank-format-refused',21)
 if records['nonblank_format_refused']['filesystem_before_sha256']!=records['nonblank_format_refused']['filesystem_after_sha256']:raise ValueError('Nonblank filesystem was modified by formatter')
 report={'kind':'actual-littlefs-independent-ARM-filesystem','records':records,'first_failure':summarize(missing.encode()),
 'client_unchanged_between_missing_service_and_real_IO':True,'client_sha256':digest_file(program),'runtime_sha256':digest_file(runtime),'QNX':False,'physical':False,'factory':False,
 'logical_filesystem_bytes':4*1024**2,'minimum_free_reserve_bytes':1048576,'cache_policy':'writethrough, no card write cache in this reference','private_session':str(session),'source_sha256':{str(p.relative_to(ROOT)):digest_file(p) for p in [*sorted((ROOT/'emulation/compat').rglob('*')),ROOT/'tools/build_compat_fs.py',ROOT/'tools/syncscan/engineering_source.py',Path(__file__)] if p.is_file()}}
 atomic_json(ex.t.root/'filesystem-qualification.json',report);return report

if __name__=='__main__':
 parser=argparse.ArgumentParser();parser.add_argument('--before',action='store_true');args=parser.parse_args()
 print(json.dumps(before() if args.before else qualify(),indent=2))
