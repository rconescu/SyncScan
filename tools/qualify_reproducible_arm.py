#!/usr/bin/env python3
"""Independent complete compiler/link invocations must yield identical ELFs.
Qualifies the owned ARM runtime and research process entry, not QNX execution.
"""
import json,shutil
from pathlib import Path
from qualify_runtime_services import RuntimeExperiment
from syncscan.package import ROOT
from syncscan.packages import digest_file
from syncscan.integrity import atomic_json
def qualify():
 ex=RuntimeExperiment();source=ex.folder/'repro-console.c';source.write_text('extern int printf(const char *,...);static int ready;static void begin(void) __attribute__((constructor));static void begin(void){ready=17;}int main(void){if(ready!=17)return 9;printf("SS_REPRODUCIBLE_ARM_PROCESS_EXECUTED\\n");return 0;}\n')
 for n in ['threads.c','threads.S','modules.c']:shutil.copyfile(ROOT/'emulation/compat'/n,ex.folder/n)
 runtimes=[];programs=[]
 for i in range(2):
  rt=ex.folder/('repro-runtime-'+str(i)+'.elf');ex.t.command([*ex.flags,'-static','-Wl,--build-id=none','-Wl,-T,runtime.ld','start.S','runtime.c','threads.S','-DSS_COMPAT_SERVICES','-DSS_COMPAT_THREADS','-DSS_COMPAT_MULTI','-DSS_COMPAT_LARGE_LOADER','-o',rt],ex.folder,'repro-runtime-build-'+str(i),seconds=30);runtimes.append(rt)
  programs.append(ex.program(source,'repro-process-'+str(i)))
 if runtimes[0].read_bytes()!=runtimes[1].read_bytes() or programs[0].read_bytes()!=programs[1].read_bytes():raise ValueError('Independent ARM rebuilds are not byte-identical')
 outputs=[]
 for p,rt in zip(programs,runtimes):
  out=ex.execute(p,rt,0,'repro-execute-'+p.stem)
  if 'SS_REPRODUCIBLE_ARM_PROCESS_EXECUTED' not in out:raise ValueError('Rebuilt executable did not actually run')
  outputs.append(out)
 report={'kind':'actual-independent-reproducible-owned-ARM-ELF-builds','runtime_sha256':digest_file(runtimes[0]),'runtime_bytes':runtimes[0].stat().st_size,'process_sha256':digest_file(programs[0]),'process_bytes':programs[0].stat().st_size,'complete_compiler_and_link_invocations_each':2,'whole_ELF_files_identical':True,'outputs':outputs,'QNX':False,'factory_SYNC':False,'source_sha256':{str(p.relative_to(ROOT)):digest_file(p) for p in [ROOT/'emulation/compat'/n for n in ['start.S','threads.S','runtime.c','threads.c','modules.c','services.c','pthread_keys.c']]+[ROOT/'platforms/qnx/startup.S',ROOT/'platforms/qnx/startup.c',Path(__file__)]}};atomic_json(ex.t.root/'reproducible-ARM-qualification.json',report);return report
if __name__=='__main__':print(json.dumps(qualify(),indent=2))
