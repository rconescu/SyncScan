#!/usr/bin/env python3
"""Actual ARM native buffer copying, self-overlap, ownership and endpoint bounds."""
import json,shutil,sys
from pathlib import Path
from qualify_runtime_services import RuntimeExperiment
from syncscan.package import ROOT
from syncscan.packages import digest_file
from syncscan.integrity import atomic_json

def runtime(ex,enabled):
 rt=ex.folder/('display-enumeration.elf' if enabled else 'display-enumeration-before.elf')
 ex.t.command([*ex.flags,'-static','-Wl,--build-id=none','-Wl,-T,runtime.ld','start.S','runtime.c','-DSS_COMPAT_SERVICES','-DSS_COMPAT_SCREEN_DISPLAY','-DSS_COMPAT_WINDOW_PRESENT','-DSS_COMPAT_SCREEN_FILL',*(['-DSS_COMPAT_SCREEN_BLIT','-DSS_COMPAT_SCREEN_NATIVE_DIRTY'] if enabled else []),'-o',rt],ex.folder,'display-enumeration-runtime-'+str(enabled),seconds=30);return rt

def before():
 ex=RuntimeExperiment();src=ROOT/'emulation/compat/screen_blit_probe.c';shutil.copyfile(src,ex.folder/src.name);p=ex.program(ex.folder/src.name,'screen-blit-client');out=ex.execute(p,runtime(ex,False),80,'screen-blit-before')
 if 'SS_COMPAT_REJECT:unsupported import' not in out:raise ValueError('Actual display query first import failure absent')
 record={'program_sha256':digest_file(p),'source_sha256':digest_file(src),'output':out};atomic_json(ex.t.root/'screen-blit-before.json',record);return record

def after():
 ex=RuntimeExperiment();src=ROOT/'emulation/compat/screen_blit_probe.c';record=json.loads((ex.t.root/'screen-blit-before.json').read_text());p=ex.folder/'screen-blit-client.elf'
 if digest_file(p)!=record['program_sha256'] or digest_file(src)!=record['source_sha256']:raise ValueError('Frozen original display caller changed')
 ex.owned[p]=digest_file(p);rt=runtime(ex,True);outputs=[ex.execute(p,rt,0,'screen-blit-after-'+str(i)) for i in range(3)]
 if not all('SS_ARM_REAL_RECTANGULAR_SELF_OVERLAP_BLIT_NATIVE_DIRTY_REFUSALS_PASS' in s for s in outputs):raise ValueError('Real display enumeration absent')
 report={'kind':'actual-ARM-virtual-screen-blit-rotation','before':record,'outputs':outputs,'runtime_sha256':digest_file(rt),'scope':'Equal-format rectangular and overlapping software copies; native endpoint dirty bounds; discard/scaling/conversion/protected operations refuse','QNX':False,'Ford_HMI':False,'source_sha256':{str(p.relative_to(ROOT)):digest_file(p) for p in [ROOT/'emulation/compat'/n for n in ['runtime.c','services.c','services.h','screen_blit_probe.c']]+[Path(__file__)]}};atomic_json(ex.t.root/'screen-blit-qualification.json',report);return report
if __name__=='__main__':print(json.dumps(after() if '--after' in sys.argv else before(),indent=2))
