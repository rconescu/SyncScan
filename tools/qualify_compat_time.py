#!/usr/bin/env python3
"""Execute the same linked timing caller before/after independent service work."""
import json,shutil,sys,struct,subprocess
from pathlib import Path
from qualify_runtime_services import RuntimeExperiment
from syncscan.package import ROOT
from syncscan.packages import digest_file
from syncscan.integrity import atomic_json
from syncscan.boot_trace import summarize
from syncscan.elf_dynamic import dynamic_view

BASELINE='ffcddbd298'
def observed_qt_timing_call():
 root=Path.home()/'Library/Caches/SyncScanEngineering/ifs-tools'
 image=json.loads((root/'nested-analysis.json').read_text())['images']['fordhmi/fordhmi.ifs']
 row=next(x for x in image['entries'] if x['path']=='qt5/lib/libQt5Core.so.5')
 file=root/'build/images'/('objects-'+image['source_sha256'][:16])/row['elf']
 expected='9f0befbf498524fd4e0963c6bfe5477da2841c7239e24986ee1ca7c05a64b791'
 if file.is_symlink() or digest_file(file)!=expected or row['sha256']!=expected:raise ValueError('Retained Qt identity changed')
 raw=file.read_bytes();view=dynamic_view(raw)
 def at(address,size):
  segment=next(p for p in view['loads'] if p['address']<=address and address+size<=p['address']+p['filesz'])
  offset=segment['offset']+address-segment['address'];return raw[offset:offset+size]
 symbol=next(s for s in view['symbols'] if s['name']=='_ZN13QElapsedTimer5startEv' and s['index'])
 address=symbol['value'];words=struct.unpack('<15I',at(address,60))
 if symbol['size']!=60 or words[2]!=0xe24dd008 or words[3]!=0xe3a00002 or words[5]>>24!=0xeb or words[8]!=0xe59d3000 or words[9]!=0xe59d2004:raise ValueError('Observed Qt ARM32 timing call shape changed')
 displacement=words[5]&0xffffff
 if displacement&0x800000:displacement-=0x1000000
 plt=address+20+8+4*displacement;first,second,third=struct.unpack('<III',at(plt,12))
 if first&0xfffff000!=0xe28fc000 or second&0xfffff000!=0xe28cc000 or third&0xfffff000!=0xe5bcf000:raise ValueError('Unexpected ARM clock PLT shape')
 def immediate(word):
  value=word&255;rotation=((word>>8)&15)*2
  return ((value>>rotation)|(value<<(32-rotation)))&0xffffffff if rotation else value
 got=plt+8+immediate(first)+immediate(second)+(third&4095)
 tags=view['tags'];relocations=struct.iter_unpack('<II',at(tags[23],tags[2]))
 if not any(target==got and info&255==22 and view['symbols'][info>>8]['name']=='clock_gettime' for target,info in relocations):raise ValueError('Qt timing call does not resolve to observed clock import')
 return {'kind':'static-call-observation-not-execution','object_sha256':expected,'function':symbol['name'],'function_address':address,'clock_id':2,'output_bytes':8,'seconds_offset':0,'nanoseconds_offset':4,'import':'clock_gettime','executed':False}

def qualify(before=False):
 ex=RuntimeExperiment();record=ex.t.root/'clock-before.json';source=ROOT/'emulation/compat/clock_probe.c'
 if before:
  shutil.copyfile(source,ex.folder/source.name);program=ex.program(ex.folder/source.name,'clock-client')
  for name in ['runtime.c','services.c']:
   old=subprocess.check_output(['/usr/bin/git','show',BASELINE+':emulation/compat/'+name],cwd=ROOT)
   (ex.folder/name).write_bytes(old)
  output=ex.execute(program,ex.runtime(True),80,'clock-original-missing-service')
  if 'unsupported import' not in output:raise ValueError('Expected original timing dependency failure absent')
  result={'baseline_commit':BASELINE,'program_sha256':digest_file(program),'client_source_sha256':digest_file(source),'before':summarize(output.encode()),'before_output':output}
  atomic_json(record,result);return result
 previous=json.loads(record.read_text());program=ex.folder/'clock-client.elf'
 if digest_file(program)!=previous['program_sha256'] or digest_file(source)!=previous['client_source_sha256']:raise ValueError('Frozen original timing client changed')
 ex.owned[program]=previous['program_sha256'];runtime=ex.runtime(True);runs=[]
 for i in range(3):
  output=ex.execute(program,runtime,0,'clock-real-services-'+str(i))
  if 'SS_COMPAT_REAL_MONOTONIC_TIME_AND_BOUNDED_SLEEP_PASS' not in output or 'SS_COMPAT_PROCESS_EXIT' not in output:raise ValueError('Actual time/exit acceptance absent')
  runs.append(summarize(output.encode()))
 # Reproduce the old Linux-number refusal with the exact same linked caller.
 error_source=ROOT/'emulation/compat/errno_probe.c';shutil.copyfile(error_source,ex.folder/error_source.name)
 error_client=ex.program(ex.folder/error_source.name,'errno-client');current={name:(ex.folder/name).read_bytes() for name in ['runtime.c','services.c']}
 for name in current:(ex.folder/name).write_bytes(subprocess.check_output(['/usr/bin/git','show',BASELINE+':emulation/compat/'+name],cwd=ROOT))
 error_before=ex.execute(error_client,ex.runtime(True),31,'target-errno-before')
 for name,raw in current.items():(ex.folder/name).write_bytes(raw)
 runtime=ex.runtime(True);error_after=ex.execute(error_client,runtime,0,'target-errno-after')
 if 'SS_COMPAT_UNSUPPORTED_ERRNO=95' not in error_before or 'SS_COMPAT_UNSUPPORTED_ERRNO=48' not in error_after:raise ValueError('Actual target error correction not observed')
 errno_result={'exact_client_sha256':digest_file(error_client),'before':error_before,'after':error_after,'unsupported_error_corrected_from':95,'unsupported_error_corrected_to':48}
 result={'kind':'actual-independent-ARM32-monotonic-timing-services','original_client_unchanged':True,**previous,'after':runs,'target_error_regression':errno_result,'runtime_sha256':digest_file(runtime),'emulator_sha256':digest_file(ex.qemu),'clock_source':'ARM architectural counter and frequency; no fabricated realtime','observed_factory_dependency':observed_qt_timing_call(),'single_thread_bounded_sleep':True,'QNX':False,'Qt_executed':False,'factory_SYNC':False,'source_sha256':{str(p.relative_to(ROOT)):digest_file(p) for p in [source,error_source,ROOT/'emulation/compat/services.c',ROOT/'emulation/compat/services.h',ROOT/'emulation/compat/runtime.c',ROOT/'tools/qualify_runtime_services.py',ROOT/'tools/qualify_compat_time.py']}}
 atomic_json(ex.t.root/'clock-qualification.json',result);return result
if __name__=='__main__':print(json.dumps(qualify('--before' in sys.argv),indent=2))
