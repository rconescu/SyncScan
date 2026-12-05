#!/usr/bin/env python3
"""Actual ARM C++ allocator calls required by retained QtCore constructor."""
import json,shutil,sys
from pathlib import Path
from qualify_runtime_services import RuntimeExperiment
from syncscan.integrity import atomic_json
from syncscan.package import ROOT
from syncscan.packages import digest_file

def prepare():
    ex=RuntimeExperiment();src=ROOT/'emulation/compat/cxx_allocate_probe.cpp';shutil.copyfile(src,ex.folder/src.name)
    asm=ex.folder/'cxx-allocate-imports.S';asm.write_text('.text\n.file "owned-cxx-allocate-import-view.S"\n'+''.join('.global '+n+'\n.type '+n+',%function\n'+n+':\n udf #0\n' for n in ['_Znwj','_Znaj','_ZdlPv','_ZdaPv','_ZnwjRKSt9nothrow_t','_ZnajRKSt9nothrow_t'])+'.data\n.global _ZSt7nothrow\n.type _ZSt7nothrow,%object\n_ZSt7nothrow:\n.byte 0\n.size _ZSt7nothrow,1\n')
    view=ex.folder/'cxx-allocate-view.so.1';ex.t.command([*ex.flags,'-shared','-Wl,-soname,libsyncscan-cxx.so.1',asm,'-o',view],ex.folder,'cxx-allocate-view',seconds=30)
    empty=ex.folder/'cxx-allocate-empty.c';empty.write_text('void * volatile ss_escaped_allocation; void ss_observe_allocation(void *p){ss_escaped_allocation=p;}\n');return ex,src,view,empty

def program(ex,src,view,empty,name,oom=False,pic=True):
    flags=[str(x) for x in ex.flags];flags[0]=flags[0].replace('-gcc','-g++');flags[flags.index('-std=c99')]='-std=c++11';obj=ex.folder/(name+'.o')
    ex.t.command([*flags,'-fno-exceptions','-fno-rtti','-fno-sized-deallocation',*(['-fPIC'] if pic else []),*(['-DSS_CPP_ALLOC_OOM'] if oom else []),'-c',ex.folder/src.name,'-o',obj],ex.folder,name+'-compile',seconds=30)
    return ex.program(empty,name,[obj,view])

def runtime(ex,enabled):
    rt=ex.folder/('cxx-allocate-runtime.elf' if enabled else 'cxx-allocate-before-runtime.elf')
    if enabled:shutil.copyfile(ROOT/'emulation/compat/cxx_allocate.c',ex.folder/'cxx_allocate.c')
    ex.t.command([*ex.flags,'-static','-Wl,--build-id=none','-Wl,-T,runtime.ld','start.S','runtime.c','-DSS_COMPAT_SERVICES','-DSS_COMPAT_CXX',*(['-DSS_COMPAT_CXX_ALLOC'] if enabled else []),'-o',rt],ex.folder,'cxx-allocate-runtime-'+str(enabled),seconds=30);return rt

def before():
    ex,src,view,empty=prepare();control=program(ex,src,view,empty,'cxx-allocate-copy-reloc',pic=False);rt=runtime(ex,False);copy_failure=ex.execute(control,rt,80,'cxx-allocate-copy-reloc-refusal')
    if 'SS_COMPAT_REJECT:unsupported relocation' not in copy_failure:raise ValueError('Original non-PIC copy-relocation refusal absent')
    p=program(ex,src,view,empty,'cxx-allocate-observed-client');out=ex.execute(p,rt,80,'cxx-allocate-before')
    if 'SS_COMPAT_REJECT:unsupported import' not in out:raise ValueError('Missing C++ allocation interface not observed')
    record={'kind':'actual-ARM-CXX-allocation-first-import-refusal','program_sha256':digest_file(p),'source_sha256':digest_file(src),'output':out,'fixture_correction':'Use PIC as observed in retained Qt; original non-PIC copy relocation remains unsupported and its actual refusal is preserved.','nonPIC_program_sha256':digest_file(control),'nonPIC_failure':copy_failure};atomic_json(ex.t.root/'cxx-allocate-observed-before.json',record);return record

def after():
    ex,src,view,empty=prepare();record=json.loads((ex.t.root/'cxx-allocate-observed-before.json').read_text());p=ex.folder/'cxx-allocate-observed-client.elf'
    if digest_file(p)!=record['program_sha256'] or digest_file(src)!=record['source_sha256']:raise ValueError('Original C++ allocation caller changed')
    rt=runtime(ex,True);ex.owned[p]=digest_file(p);outputs=[ex.execute(p,rt,0,'cxx-allocate-after-'+str(i)) for i in range(3)]
    if not all('SS_ARM_COMPILER_CXX_REAL_NEW_DELETE_ARRAY_LIFETIME_ZERO_NOTHROW_PASS' in s for s in outputs):raise ValueError('Actual compiler C++ lifetime absent')
    oom=program(ex,src,view,empty,'cxx-allocate-observed-oom',True);failure=ex.execute(oom,rt,134,'cxx-allocate-no-unwinder-oom')
    if 'SS_CPP_THROWING_ALLOCATION_WITHOUT_UNWINDER_ATTEMPT' not in failure or 'SS_COMPAT_ABORT_NO_SIGNAL_DELIVERY' not in failure:raise ValueError('Unsupported throwing OOM did not fail explicitly')
    report={'kind':'actual-ARM-CXX-allocation-and-lifetime','before':record,'same_original_failing_caller':True,'outputs':outputs,'throwing_OOM_failure':failure,'throwing_bad_alloc_unwinding':False,'nothrow_OOM_returns_null':True,'QNX':False,'source_sha256':{str(p.relative_to(ROOT)):digest_file(p) for p in [src,ROOT/'emulation/compat/cxx_allocate.c',ROOT/'emulation/compat/runtime.c',Path(__file__)]},'runtime_sha256':digest_file(rt)};atomic_json(ex.t.root/'cxx-allocate-qualification.json',report);return report

if __name__=='__main__':print(json.dumps(after() if '--after' in sys.argv else before(),indent=2))
