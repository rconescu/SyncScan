#!/usr/bin/env python3
"""Actual counter evidence for the default delay minimum, not coarse timestamps."""
import json,shutil,sys
from pathlib import Path
from qualify_runtime_services import RuntimeExperiment
from syncscan.package import ROOT
from syncscan.packages import digest_file
from syncscan.integrity import atomic_json
def before():
 ex=RuntimeExperiment();source=ROOT/'emulation/compat/delay_precision_probe.c';shutil.copyfile(source,ex.folder/source.name);p=ex.program(ex.folder/source.name,'delay-precision-client');rt=ex.runtime(True);out=ex.execute(p,rt,42,'delay-precision-before');saved=ex.folder/'delay-precision-before-runtime.elf';shutil.copyfile(rt,saved)
 if 'SS_ARM_DELAY_OBSERVED_MIN_NS:' not in out:raise ValueError('Actual premature delay absent')
 record={'kind':'actual-ARM-default-delay-too-short','program_sha256':digest_file(p),'source_sha256':digest_file(source),'runtime_sha256':digest_file(saved),'output':out,'QNX':False};atomic_json(ex.t.root/'delay-precision-before.json',record);return record
def after():
 ex=RuntimeExperiment();record=json.loads((ex.t.root/'delay-precision-before.json').read_text());p=ex.folder/'delay-precision-client.elf';source=ROOT/'emulation/compat/delay_precision_probe.c'
 if digest_file(p)!=record['program_sha256'] or digest_file(source)!=record['source_sha256']:raise ValueError('Frozen duration caller changed')
 rt=ex.runtime(True);ex.owned[p]=digest_file(p);outputs=[]
 for i in range(3):
  out=ex.execute(p,rt,0,'delay-precision-after-'+str(i))
  if 'SS_ARM_DEFAULT_DELAY_REAL_COUNTER_MINIMUM_32_CALLS_PASS' not in out:raise ValueError('Default minimum delay contract absent')
  outputs.append(out)
 report={'kind':'actual-ARM-default-delay-architectural-minimum','same_original_failing_caller':True,'before':record,'outputs':outputs,'runtime_sha256':digest_file(rt),'samples_per_run':32,'QNX':False,'physical_APIM_performance':False,'source_sha256':{str(p.relative_to(ROOT)):digest_file(p) for p in [source,ROOT/'emulation/compat/services.c',ROOT/'emulation/compat/runtime.c',Path(__file__)]}};atomic_json(ex.t.root/'delay-precision-qualification.json',report);return report
if __name__=='__main__':print(json.dumps(after() if '--after' in sys.argv else before(),indent=2))
