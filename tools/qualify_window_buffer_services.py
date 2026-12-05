#!/usr/bin/env python3
"""Focused actual ARM caller failures and functional buffer/runtime operations."""
import json,shutil,sys
from pathlib import Path
from qualify_runtime_services import RuntimeExperiment
from syncscan.package import ROOT
from syncscan.packages import digest_file
from syncscan.integrity import atomic_json
CASES=[('gnu_div_probe.c','gnu-div',80,'SS_COMPAT_REJECT:unsupported import','SS_ARM_REAL_GNU_UNSIGNED_64BIT_DIVMOD_HELPER_QUOTIENT_REMAINDER_PASS'),('buffer_info_probe.c','buffer-info',42,'SS_BUFFER_INFO_NOT_SUPPORTED','SS_ARM_REAL_ALLOCATED_BUFFER_COUNT_DIMENSIONS_FORMAT_STRIDE_BOUNDS_PASS'),('transparency_probe.c','transparency',42,'SS_TRANSPARENCY_NOT_SUPPORTED','SS_ARM_REAL_SOURCE_OVER_SOURCE_REPLACE_OPAQUE_DISCARD_PIXEL_MODES_PASS')]

def runtime(ex,enabled):
 out=ex.folder/('buffer-services.elf' if enabled else 'buffer-services-before.elf')
 ex.t.command([*ex.flags,'-static','-Wl,--build-id=none','-Wl,-T,runtime.ld','start.S','runtime.c','-DSS_COMPAT_SERVICES','-DSS_COMPAT_SCREEN_DISPLAY','-DSS_COMPAT_WINDOW_PRESENT','-DSS_COMPAT_WINDOW_RGBA',*(['-DSS_COMPAT_GNU_DIVMOD','-DSS_COMPAT_WINDOW_BUFFER_INFO','-DSS_COMPAT_WINDOW_TRANSPARENCY'] if enabled else []),'-o',out],ex.folder,'buffer-services-runtime-'+str(enabled),seconds=30);return out

def before():
 ex=RuntimeExperiment();rt=runtime(ex,False);rows={}
 for src,name,code,first,last in CASES:
  source=ROOT/'emulation/compat'/src;shutil.copyfile(source,ex.folder/src);p=ex.program(ex.folder/src,name+'-caller');out=ex.execute(p,rt,code,name+'-before')
  if first not in out:raise ValueError('Actual first failure absent for '+name)
  rows[name]={'source_sha256':digest_file(source),'program_sha256':digest_file(p),'output':out,'exit_status':code}
 atomic_json(ex.t.root/'buffer-services-before.json',rows);return rows

def after():
 ex=RuntimeExperiment();before=json.loads((ex.t.root/'buffer-services-before.json').read_text());rt=runtime(ex,True);rows={}
 for src,name,code,first,last in CASES:
  p=ex.folder/(name+'-caller.elf');source=ROOT/'emulation/compat'/src;r=before[name]
  if digest_file(source)!=r['source_sha256'] or digest_file(p)!=r['program_sha256']:raise ValueError('Frozen caller changed '+name)
  ex.owned[p]=digest_file(p);outputs=[ex.execute(p,rt,0,name+'-after-'+str(i)) for i in range(3)]
  if not all(last in out for out in outputs):raise ValueError('Actual behavior absent '+name)
  rows[name]={'before':r,'outputs':outputs}
 report={'kind':'actual-ARM-GNU-division-buffer-properties-transparency','cases':rows,'QNX':False,'factory_HMI':False,'runtime_sha256':digest_file(rt),'source_sha256':{str(p.relative_to(ROOT)):digest_file(p) for p in [*[ROOT/'emulation/compat'/c[0] for c in CASES],ROOT/'emulation/compat/runtime.c',ROOT/'emulation/compat/services.c',ROOT/'emulation/compat/services.h',Path(__file__)]}};atomic_json(ex.t.root/'buffer-services-qualification.json',report);return report
if __name__=='__main__':print(json.dumps(after() if '--after' in sys.argv else before(),indent=2))
