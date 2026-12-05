#!/usr/bin/env python3
"""Actual ARM RGBA blending needed by original Qt QNX raster backing store."""
import json,shutil,sys
from pathlib import Path
from qualify_runtime_services import RuntimeExperiment
from syncscan.package import ROOT
from syncscan.packages import digest_file
from syncscan.integrity import atomic_json

def runtime(ex,enabled):
 rt=ex.folder/('display-enumeration.elf' if enabled else 'display-enumeration-before.elf')
 ex.t.command([*ex.flags,'-static','-Wl,--build-id=none','-Wl,-T,runtime.ld','start.S','runtime.c','-DSS_COMPAT_SERVICES','-DSS_COMPAT_SCREEN_DISPLAY','-DSS_COMPAT_WINDOW_PRESENT',*(['-DSS_COMPAT_WINDOW_RGBA'] if enabled else []),'-o',rt],ex.folder,'display-enumeration-runtime-'+str(enabled),seconds=30);return rt

def before():
 ex=RuntimeExperiment();src=ROOT/'emulation/compat/window_rgba_probe.c';shutil.copyfile(src,ex.folder/src.name);p=ex.program(ex.folder/src.name,'window-rgba-client');out=ex.execute(p,runtime(ex,False),42,'window-rgba-before')
 if 'SS_RGBA_FORMAT_NOT_SUPPORTED' not in out:raise ValueError('Actual display query first import failure absent')
 record={'program_sha256':digest_file(p),'source_sha256':digest_file(src),'output':out};atomic_json(ex.t.root/'window-rgba-before.json',record);return record

def after():
 ex=RuntimeExperiment();src=ROOT/'emulation/compat/window_rgba_probe.c';record=json.loads((ex.t.root/'window-rgba-before.json').read_text());p=ex.folder/'window-rgba-client.elf'
 if digest_file(p)!=record['program_sha256'] or digest_file(src)!=record['source_sha256']:raise ValueError('Frozen original display caller changed')
 ex.owned[p]=digest_file(p);rt=runtime(ex,True);outputs=[ex.execute(p,rt,0,'window-rgba-after-'+str(i)) for i in range(3)]
 if not all('SS_ARM_RGBA_STRAIGHT_PREMULTIPLIED_ALPHA_GLOBAL_OPACITY_ACTUAL_PIXELS_PASS' in s for s in outputs):raise ValueError('Real display enumeration absent')
 report={'kind':'actual-ARM-virtual-window-rgba-rotation','before':record,'outputs':outputs,'runtime_sha256':digest_file(rt),'scope':'Actual ARGB32 straight and premultiplied alpha with global opacity, real framebuffer bytes; no GPU or factory pixels','QNX':False,'Ford_HMI':False,'source_sha256':{str(p.relative_to(ROOT)):digest_file(p) for p in [ROOT/'emulation/compat'/n for n in ['runtime.c','services.c','services.h','window_rgba_probe.c']]+[Path(__file__)]}};atomic_json(ex.t.root/'window-rgba-qualification.json',report);return report
if __name__=='__main__':print(json.dumps(after() if '--after' in sys.argv else before(),indent=2))
