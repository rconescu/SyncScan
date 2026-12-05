#!/usr/bin/env python3
"""Actual empty PPS object lifetime and fail-closed unsupported operations."""
import json,shutil,sys
from pathlib import Path
from qualify_mutexes import prepare as base_prepare
from syncscan.package import ROOT
from syncscan.packages import digest_file
from syncscan.integrity import atomic_json
NAMES=['pps_encoder_initialize','pps_encoder_cleanup','pps_encoder_reset','pps_decoder_cleanup','pps_decoder_initialize','pps_encoder_length','pps_encoder_buffer','ss_compat_heap_statistics']

def prepare():
 ex,_=base_prepare();src=ROOT/'emulation/compat/pps_client_probe.c';shutil.copyfile(src,ex.folder/src.name)
 asm=ex.folder/'pps-client-inert-view.S';asm.write_text('.text\n'+''.join('.global '+n+'\n.type '+n+',%function\n'+n+':\n udf #0\n' for n in NAMES));view=ex.folder/'pps-client-inert-view.so.1';ex.t.command([*ex.flags,'-shared','-Wl,-soname,libsyncscan-lab.so.1',asm,'-o',view],ex.folder,'pps-client-inert-view',seconds=30);return ex,src,view

def runtime(ex,enabled):
 shutil.copyfile(ROOT/'emulation/compat/pps_client_lifetime.c',ex.folder/'pps_client_lifetime.c');out=ex.folder/('pps-client.elf' if enabled else 'pps-client-before.elf')
 ex.t.command([*ex.flags,'-static','-Wl,--build-id=none','-Wl,-T,runtime.ld','start.S','runtime.c','threads.S','-DSS_COMPAT_SERVICES','-DSS_COMPAT_THREADS',*(['-DSS_COMPAT_PPS_CLIENT_LIFETIME'] if enabled else []),'-o',out],ex.folder,'pps-client-runtime-'+str(enabled),seconds=30);return out

def before():
 ex,src,view=prepare();p=ex.program(ex.folder/src.name,'pps-client-caller',[view]);output=ex.execute(p,runtime(ex,False),80,'pps-client-before')
 if 'SS_COMPAT_REJECT:unsupported import' not in output:raise ValueError('Actual missing client lifetime import absent')
 r={'program_sha256':digest_file(p),'source_sha256':digest_file(src),'output':output};atomic_json(ex.t.root/'pps-client-before.json',r);return r

def after():
 ex,src,view=prepare();record=json.loads((ex.t.root/'pps-client-before.json').read_text());p=ex.folder/'pps-client-caller.elf'
 if digest_file(src)!=record['source_sha256'] or digest_file(p)!=record['program_sha256']:raise ValueError('Frozen empty client caller changed')
 ex.owned[p]=digest_file(p);rt=runtime(ex,True);outputs=[ex.execute(p,rt,0,'pps-client-after-'+str(i)) for i in range(3)]
 if not all('SS_ARM_EMPTY_PPS_CLIENT_GENERATION_BUFFER_RESET_LIFETIME_RECLAIM_PASS' in out for out in outputs):raise ValueError('Actual lifetime/reclamation absent')
 negatives=[]
 for n,reason in [(1,'stale or uninitialized'),(2,'initial parsing unavailable'),(3,'initialize arguments'),(4,'stale or uninitialized'),(5,'already initialized')]:
  ex.flags+=['-DSS_PPS_CASE='+str(n)];bad=ex.program(ex.folder/src.name,'pps-client-invalid-'+str(n),[view]);ex.flags.pop();out=ex.execute(bad,rt,80,'pps-client-invalid-'+str(n))
  if reason not in out:raise ValueError('PPS client failure absent '+reason)
  negatives.append({'case':n,'program_sha256':digest_file(bad),'output':out})
 report={'kind':'actual-ARM-empty-PPS-client-lifetime-only','before':record,'outputs':outputs,'negative_controls':negatives,'PPS_service':False,'PPS_parsing':False,'PPS_encoding':False,'virtual_keyboard':False,'vendor_struct_layout':False,'QNX':False,'factory_HMI':False,'runtime_sha256':digest_file(rt),'public_contracts':['https://www.qnx.com/developers/docs/6.6.0.update/com.qnx.doc.pps.developer/topic/api/pps_encoder_initialize.html','https://www.qnx.com/developers/docs/6.6.0.update/com.qnx.doc.pps.developer/topic/api/pps_decoder_initialize.html'],'source_sha256':{str(p.relative_to(ROOT)):digest_file(p) for p in [src,ROOT/'emulation/compat/pps_client_lifetime.c',ROOT/'emulation/compat/runtime.c',Path(__file__)]}};atomic_json(ex.t.root/'pps-client-qualification.json',report);return report
if __name__=='__main__':print(json.dumps(after() if '--after' in sys.argv else before(),indent=2))
