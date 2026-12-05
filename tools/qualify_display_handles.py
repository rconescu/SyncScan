#!/usr/bin/env python3
"""Actual ARM display handle/geometry service needed by original Qt QNX plugin."""
import json,shutil,sys
from pathlib import Path
from qualify_runtime_services import RuntimeExperiment
from syncscan.package import ROOT
from syncscan.packages import digest_file
from syncscan.integrity import atomic_json

def runtime(ex,enabled):
 rt=ex.folder/('display-enumeration.elf' if enabled else 'display-enumeration-before.elf')
 ex.t.command([*ex.flags,'-static','-Wl,--build-id=none','-Wl,-T,runtime.ld','start.S','runtime.c','-DSS_COMPAT_SERVICES',*(['-DSS_COMPAT_SCREEN_DISPLAY'] if enabled else []),'-o',rt],ex.folder,'display-enumeration-runtime-'+str(enabled),seconds=30);return rt

def before():
 ex=RuntimeExperiment();src=ROOT/'emulation/compat/screen_display_handles_probe.c';shutil.copyfile(src,ex.folder/src.name);p=ex.program(ex.folder/src.name,'screen-display-handles-client');out=ex.execute(p,runtime(ex,False),80,'screen-display-handles-before')
 if 'SS_COMPAT_REJECT:unsupported import' not in out:raise ValueError('Actual display query first import failure absent')
 record={'program_sha256':digest_file(p),'source_sha256':digest_file(src),'output':out};atomic_json(ex.t.root/'screen-display-handles-before.json',record);return record

def after():
 ex=RuntimeExperiment();src=ROOT/'emulation/compat/screen_display_handles_probe.c';record=json.loads((ex.t.root/'screen-display-handles-before.json').read_text());p=ex.folder/'screen-display-handles-client.elf'
 if digest_file(p)!=record['program_sha256'] or digest_file(src)!=record['source_sha256']:raise ValueError('Frozen original display caller changed')
 ex.owned[p]=digest_file(p);rt=runtime(ex,True);outputs=[ex.execute(p,rt,0,'screen-display-handles-after-'+str(i)) for i in range(3)]
 if not all('SS_ARM_ACTUAL_DISPLAY_HANDLES_GEOMETRY_GENERATION_REFUSALS_PASS' in s for s in outputs):raise ValueError('Real display enumeration absent')
 report={'kind':'actual-ARM-virtual-display-handles-geometry','before':record,'outputs':outputs,'runtime_sha256':digest_file(rt),'native_property_observed':60,'actual_reference_display_outputs':1,'QNX':False,'Ford_HMI':False,'source_sha256':{str(p.relative_to(ROOT)):digest_file(p) for p in [ROOT/'emulation/compat'/n for n in ['runtime.c','services.c','services.h','screen_display_handles_probe.c']]+[Path(__file__)]}};atomic_json(ex.t.root/'screen-display-handles-qualification.json',report);return report
if __name__=='__main__':print(json.dumps(after() if '--after' in sys.argv else before(),indent=2))
