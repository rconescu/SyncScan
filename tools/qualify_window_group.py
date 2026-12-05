#!/usr/bin/env python3
"""Actual ARM named application groups required by original Qt QNX window."""
import json,shutil,sys
from pathlib import Path
from qualify_runtime_services import RuntimeExperiment
from syncscan.package import ROOT
from syncscan.packages import digest_file
from syncscan.integrity import atomic_json

def runtime(ex,enabled):
 rt=ex.folder/('display-enumeration.elf' if enabled else 'display-enumeration-before.elf')
 ex.t.command([*ex.flags,'-static','-Wl,--build-id=none','-Wl,-T,runtime.ld','start.S','runtime.c','-DSS_COMPAT_SERVICES',*(['-DSS_COMPAT_WINDOW_GROUP'] if enabled else []),'-o',rt],ex.folder,'display-enumeration-runtime-'+str(enabled),seconds=30);return rt

def before():
 ex=RuntimeExperiment();src=ROOT/'emulation/compat/window_group_probe.c';shutil.copyfile(src,ex.folder/src.name);p=ex.program(ex.folder/src.name,'window-group-client');out=ex.execute(p,runtime(ex,False),80,'window-group-before')
 if 'SS_COMPAT_REJECT:unsupported import' not in out:raise ValueError('Actual display query first import failure absent')
 record={'program_sha256':digest_file(p),'source_sha256':digest_file(src),'output':out};atomic_json(ex.t.root/'window-group-before.json',record);return record

def after():
 ex=RuntimeExperiment();src=ROOT/'emulation/compat/window_group_probe.c';record=json.loads((ex.t.root/'window-group-before.json').read_text());p=ex.folder/'window-group-client.elf'
 if digest_file(p)!=record['program_sha256'] or digest_file(src)!=record['source_sha256']:raise ValueError('Frozen original display caller changed')
 ex.owned[p]=digest_file(p);rt=runtime(ex,True);outputs=[ex.execute(p,rt,0,'window-group-after-'+str(i)) for i in range(3)]
 if not all('SS_ARM_NAMED_WINDOW_GROUP_REAL_RESERVATION_UNIQUENESS_LIFETIME_BOUNDS_PASS' in s for s in outputs):raise ValueError('Real display enumeration absent')
 report={'kind':'actual-ARM-virtual-window-group-rotation','before':record,'outputs':outputs,'runtime_sha256':digest_file(rt),'scope':'Named single-process application group reservation and retrieval; no child/foreign membership, focus authority or generated-name API','QNX':False,'Ford_HMI':False,'source_sha256':{str(p.relative_to(ROOT)):digest_file(p) for p in [ROOT/'emulation/compat'/n for n in ['runtime.c','services.c','services.h','window_group_probe.c']]+[Path(__file__)]}};atomic_json(ex.t.root/'window-group-qualification.json',report);return report
if __name__=='__main__':print(json.dumps(after() if '--after' in sys.argv else before(),indent=2))
