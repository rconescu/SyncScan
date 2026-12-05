#!/usr/bin/env python3
"""Real UTC seeded by host, advanced by guest counter; no physical RTC claim."""
import json,shutil,struct,sys,time
from pathlib import Path
from qualify_runtime_services import RuntimeExperiment
from syncscan.package import ROOT
from syncscan.packages import digest_file
from syncscan.integrity import atomic_json

def runtime(ex,enabled):
 shutil.copyfile(ROOT/'emulation/compat/reference_rtc.c',ex.folder/'reference_rtc.c');out=ex.folder/('rtc-runtime.elf' if enabled else 'rtc-before-runtime.elf')
 ex.t.command([*ex.flags,'-static','-Wl,--build-id=none','-Wl,-T,runtime.ld','start.S','runtime.c','-DSS_COMPAT_SERVICES',*(['-DSS_COMPAT_REFERENCE_RTC'] if enabled else []),'-o',out],ex.folder,'rtc-runtime-'+str(enabled),seconds=30);return out

def execute(ex,program,rt,label,expected=0,words=None,omit=False):
 if ex.owned.get(program)!=digest_file(program):raise ValueError('Owned clock probe changed')
 args=[ex.qemu,'-M','syncscan-omap5-components','-m','256M','-smp','1','-accel','tcg,thread=single','-nodefaults','-nic','none','-display','none','-monitor','none','-serial','stdio','-d','int,unimp,guest_errors','-semihosting-config','enable=on,target=native','-device','loader,file='+str(rt)+',cpu-num=0','-device','loader,file='+str(program)+',addr=0x82000000,force-raw=on','-device','loader,addr=0x81fff000,data='+str(program.stat().st_size)+',data-len=4']
 if not omit:
  now=time.time_ns();words=words or [0x31544352,1,now//1_000_000_000,(now//1000)%1_000_000];seed=ex.folder/(label+'-seed.bin');seed.write_bytes(struct.pack('<4I',*words));args+=['-device','loader,file='+str(seed)+',addr=0x81fff400,force-raw=on']
 return ex.t.command(args,ex.folder,label,seconds=15,expected=expected)

def before():
 ex=RuntimeExperiment();src=ROOT/'emulation/compat/reference_rtc_probe.c';shutil.copyfile(src,ex.folder/src.name);p=ex.program(ex.folder/src.name,'reference-rtc-client');out=execute(ex,p,runtime(ex,False),'reference-rtc-before',80)
 if 'SS_COMPAT_REJECT:unsupported import' not in out:raise ValueError('Missing clock import failure absent')
 r={'program_sha256':digest_file(p),'source_sha256':digest_file(src),'output':out};atomic_json(ex.t.root/'reference-rtc-before.json',r);return r

def after():
 ex=RuntimeExperiment();src=ROOT/'emulation/compat/reference_rtc_probe.c';r=json.loads((ex.t.root/'reference-rtc-before.json').read_text());p=ex.folder/'reference-rtc-client.elf'
 if digest_file(p)!=r['program_sha256'] or digest_file(src)!=r['source_sha256']:raise ValueError('Frozen original clock probe changed')
 ex.owned[p]=digest_file(p);rt=runtime(ex,True);outputs=[execute(ex,p,rt,'reference-rtc-after-'+str(i)) for i in range(3)]
 if not all('SS_ARM_REFERENCE_UTC_CLOCK_REAL_SEED_COUNTER_ADVANCE_BOUNDS_REFUSALS_PASS' in o for o in outputs):raise ValueError('Clock execution absent')
 absent=execute(ex,p,rt,'reference-rtc-unavailable',42,omit=True)
 if 'SS_REFERENCE_RTC_UNAVAILABLE_REFUSED' not in absent:raise ValueError('Unavailable clock was not refused')
 controls=[]
 for i,words in enumerate([[1,1,1800000000,0],[0x31544352,2,1800000000,0],[0x31544352,1,0,0],[0x31544352,1,0xffffffff,0],[0x31544352,1,1800000000,1000000]]):
  out=execute(ex,p,rt,'reference-rtc-invalid-'+str(i),80,words)
  if 'SS_COMPAT_REJECT:invalid reference UTC clock descriptor' not in out:raise ValueError('Clock descriptor integrity refusal absent')
  controls.append(out)
 report={'kind':'actual-ARM-host-seeded-UTC-architectural-counter','before':r,'outputs':outputs,'unavailable':absent,'invalid_descriptors':controls,'QNX':False,'physical_RTC':False,'factory_HMI':False,'runtime_sha256':digest_file(rt),'source_sha256':{str(p.relative_to(ROOT)):digest_file(p) for p in [src,ROOT/'emulation/compat/reference_rtc.c',ROOT/'emulation/compat/runtime.c',ROOT/'emulation/compat/services.c',Path(__file__)]}};atomic_json(ex.t.root/'reference-rtc-qualification.json',report);return report
if __name__=='__main__':print(json.dumps(after() if '--after' in sys.argv else before(),indent=2))
