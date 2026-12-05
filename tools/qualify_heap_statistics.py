#!/usr/bin/env python3
"""Actual ARM accounting, capacity/canary refusal and owned metadata corruption."""
import json,shutil
from pathlib import Path
from qualify_runtime_services import RuntimeExperiment
from syncscan.package import ROOT
from syncscan.packages import digest_file
from syncscan.integrity import atomic_json
def qualify():
 ex=RuntimeExperiment();source=ROOT/'emulation/compat/heap_statistics_probe.c';shutil.copyfile(source,ex.folder/source.name)
 for name in ['threads.c','threads.S']:shutil.copyfile(ROOT/'emulation/compat'/name,ex.folder/name)
 asm=ex.folder/'heap-statistics-view.S';asm.write_text('.text\n.file "syncscan-heap-statistics-view.S"\n.global ss_compat_heap_statistics\n.type ss_compat_heap_statistics,%function\nss_compat_heap_statistics:\n udf #0\n');view=ex.folder/'heap-statistics-view.so.1';ex.t.command([*ex.flags,'-shared','-Wl,-soname,libsyncscan-lab.so.1',asm,'-o',view],ex.folder,'heap-statistics-view',seconds=30)
 rt=ex.folder/'heap-statistics-runtime.elf';ex.t.command([*ex.flags,'-static','-Wl,--build-id=none','-Wl,-T,runtime.ld','start.S','runtime.c','threads.S','-DSS_COMPAT_SERVICES','-DSS_COMPAT_THREADS','-o',rt],ex.folder,'heap-statistics-runtime',seconds=30)
 p=ex.program(ex.folder/source.name,'heap-statistics',[view]);out=ex.execute(p,rt,0,'heap-statistics')
 if 'SS_HEAP_ACTUAL_COUNTS_CAPACITY_CANARIES_COALESCE_PASS' not in out:raise ValueError('Actual heap statistics/refusals absent')
 ex.flags+=['-DSS_HEAP_CORRUPT'];bad=ex.program(ex.folder/source.name,'heap-statistics-corrupt',[view]);ex.flags.pop();negative=ex.execute(bad,rt,80,'heap-statistics-corrupt')
 if 'heap statistics metadata' not in negative:raise ValueError('Corrupted owned heap metadata accepted')
 report={'kind':'actual-ARM-heap-ownership-statistics','program_sha256':digest_file(p),'runtime_sha256':digest_file(rt),'output':out,'corrupted_metadata':{'program_sha256':digest_file(bad),'output':negative},'allocation_context_not_logical_ownership':True,'QNX':False,'physical_APIM':False,'source_sha256':{str(p.relative_to(ROOT)):digest_file(p) for p in [source,ROOT/'emulation/compat/threads.c',ROOT/'emulation/compat/runtime.c',Path(__file__)]}};atomic_json(ex.t.root/'heap-statistics-qualification.json',report);return report
if __name__=='__main__':print(json.dumps(qualify(),indent=2))
