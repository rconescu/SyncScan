#!/usr/bin/env python3
"""Actual compiler-emitted down/cross/virtual/ambiguous casts using GNU RTTI."""
import json,shutil,sys
from pathlib import Path
from qualify_runtime_services import RuntimeExperiment
from build_gnu_rtti import build
from qualify_module_table import execute
from syncscan.integrity import atomic_json
from syncscan.package import ROOT
from syncscan.packages import digest_file
NAMES=['_ZTVN10__cxxabiv117__class_type_infoE','_ZTVN10__cxxabiv120__si_class_type_infoE','_ZTVN10__cxxabiv121__vmi_class_type_infoE']
def qualify():
 ex=RuntimeExperiment();objects,provenance=build(ex)
 src=ROOT/'emulation/compat/cxx_rtti_probe.cpp';shutil.copyfile(src,ex.folder/src.name);shutil.copyfile(ROOT/'emulation/compat/cxx_allocate.c',ex.folder/'cxx_allocate.c');shutil.copyfile(ROOT/'emulation/compat/gnu_rtti_binding.c',ex.folder/'gnu_rtti_binding.c')
 asm=ex.folder/'rtti-link-view.S';asm.write_text('.text\n.global __dynamic_cast\n.type __dynamic_cast,%function\n__dynamic_cast:\nudf #0\n.global _ZdlPv\n.type _ZdlPv,%function\n_ZdlPv:\nudf #0\n.data\n'+''.join('.global '+n+'\n.type '+n+',%object\n'+n+':\n.space 64\n.size '+n+',64\n' for n in NAMES))
 view=ex.folder/'rtti-link-view.so';ex.t.command([*ex.flags,'-shared','-Wl,-soname,libsyncscan-cxx.so.1',asm,'-o',view],ex.folder,'RTTI-link-view',seconds=20)
 flags=[str(v) for v in ex.flags];flags[0]=flags[0].replace('-gcc','-g++');flags[flags.index('-std=c99')]='-std=c++11';obj=ex.folder/'rtti-probe.o';ex.t.command([*flags,'-fPIC','-fno-exceptions','-fno-sized-deallocation','-c',ex.folder/src.name,'-o',obj],ex.folder,'RTTI-actual-caller',seconds=20)
 # RTTI data is tested in a PIC DSO, matching the actual Qt integration. The
 # earlier executable COPY/PIE/nocopy failures remain in private evidence; no
 # relocation or validation rule is weakened to make those fixtures run.
 dso=ex.folder/'rtti-client.so.1';ex.t.command([*ex.flags,'-fPIC','-shared','-Wl,-soname,libsschain0.so.1','-Wl,--no-undefined',obj,view,ex.link_folder/'libc-link-view.so.3','-o',dso],ex.folder,'RTTI-actual-DSO',seconds=20)
 main=ex.folder/'rtti-main.c';main.write_text('extern int ss_rtti_run(void);int main(void){return ss_rtti_run();}\n');program=ex.program(main,'actual-rtti-main',[dso,view]);rt=ex.folder/'actual-rtti-runtime.elf';shutil.copyfile(ROOT/'emulation/compat/modules.c',ex.folder/'modules.c')
 ex.t.command([*ex.flags,'-static','-Wl,--build-id=none','-Wl,-T,runtime.ld','start.S','runtime.c',*objects,'-DSS_COMPAT_SERVICES','-DSS_COMPAT_CXX','-DSS_COMPAT_CXX_ALLOC','-DSS_COMPAT_GNU_RTTI','-DSS_COMPAT_MULTI','-DSS_COMPAT_MODULE_TABLE','-DSS_COMPAT_LARGE_LOADER','-o',rt],ex.folder,'RTTI-actual-runtime',seconds=30)
 outputs=[execute(ex,[program,dso],rt,'actual-GNU-RTTI-'+str(i)) for i in range(3)]
 if not all('SS_GNU_RTTI_ACTUAL_DOWN_CROSS_VIRTUAL_DIAMOND_REPEATED_AMBIGUOUS_NULL_PASS' in s for s in outputs):raise ValueError('Actual compiler RTTI cases absent')
 report={'kind':'actual-ARM-GNU-RTTI-casts','program_sha256':digest_file(program),'caller_DSO_sha256':digest_file(dso),'runtime_sha256':digest_file(rt),'outputs':outputs,'GNU_provenance':provenance,'exceptions':False,'QNX':False,'factory':False,'source_sha256':{str(p.relative_to(ROOT)):digest_file(p) for p in [src,ROOT/'emulation/compat/gnu_rtti_binding.c',ROOT/'emulation/compat/runtime.c',ROOT/'tools/build_gnu_rtti.py',Path(__file__)]}}
 atomic_json(ex.t.root/'GNU-RTTI-qualification.json',report);return report
if __name__=='__main__':print(json.dumps(qualify(),indent=2))
