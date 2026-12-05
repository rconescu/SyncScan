#!/usr/bin/env python3
"""Actual own Screen multiwindow client and before/after guest composition."""
import json,shutil,sys,subprocess
from pathlib import Path
from qualify_runtime_services import RuntimeExperiment
from syncscan.package import ROOT
from syncscan.packages import digest_file
from syncscan.integrity import atomic_json
from syncscan.boot_trace import summarize

def qualify(before=False):
 ex=RuntimeExperiment();source=ex.folder/'screen_compositor_probe.c';shutil.copyfile(ROOT/'emulation/compat/screen_compositor_probe.c',source)
 inc=ex.folder/'compositor-include';shutil.copytree(ROOT/'emulation/compat/include',inc,dirs_exist_ok=True);ex.flags[ex.flags.index('-I'):ex.flags.index('-I')]=['-I',inc]
 frozen=ex.folder/'compositor-unchanged-client.elf';baseline=None
 if before:
  program=ex.program(source,'screen-compositor');shutil.copyfile(program,frozen)
  baseline=subprocess.check_output(['git','show','4d5d3c5:emulation/compat/services.c'],cwd=ROOT)
  (ex.folder/'services.c').write_bytes(baseline)
 else:
  original=json.loads((ex.t.root/'compositor-before.json').read_text());program=frozen
  if program.is_symlink() or digest_file(program)!=original['client_sha256']:raise ValueError('Original failing client was changed')
  ex.owned[program]=original['client_sha256']
 runtime=ex.runtime(True);output=ex.execute(program,runtime,15 if before else 0,'compositor-before' if before else 'compositor-after')
 if before:
  if 'SS_COMPOSITOR_STEP_FAILED' not in output or 'SS_COMPAT_PROCESS_EXIT' in output:raise ValueError('No actual geometry failure')
 elif 'SS_SCREEN_ACTUAL_SOFTWARE_COMPOSITION_PASS' not in output:raise ValueError('No actual compositor evidence')
 report={'kind':'actual-own-Screen-window-composition','initial_unsupported_geometry':before,'client_sha256':digest_file(program),'runtime_sha256':digest_file(runtime),'output':output,'trace':summarize(output.encode()),'QNX':False,'factory':False,'native_display_acceptance':False,'source_sha256':{str(p.relative_to(ROOT)):digest_file(p) for p in [ROOT/'emulation/compat'/n for n in ['runtime.c','start.S','runtime.ld','services.c','services.h','screen_compositor_probe.c']]+[Path(__file__)]}}
 if before:
  report['baseline_services_commit']='4d5d3c5';report['source_sha256']['emulation/compat/services.c']=__import__('hashlib').sha256(baseline).hexdigest()
 else:report['original_failing_client_unchanged']=True
 atomic_json(ex.t.root/('compositor-before.json' if before else 'compositor-qualification.json'),report);return report
if __name__=='__main__':print(json.dumps(qualify('--before' in sys.argv),indent=2))
