#!/usr/bin/env python3
"""Host ASAN/UBSAN on the independent registry/guard C implementation.
Only ARM DMB instructions become host atomic fences; APIs are prefixed to avoid
interposing on the host runtime. Not ARM/QNX, Mesa or factory qualification.
"""
import json,shutil
from pathlib import Path
from syncscan.package import ROOT
from syncscan.qnx_toolchain import Toolchain
from syncscan.integrity import atomic_json
from syncscan.packages import digest_file
NAMES=['atexit','exit','__cxa_atexit','__aeabi_atexit','__cxa_finalize','__cxa_guard_acquire','__cxa_guard_release','__cxa_guard_abort','__cxa_pure_virtual','abort']
def qualify():
 t=Toolchain(Path.home()/'Library/Caches/SyncScanEngineering/omap5-lab');folder=t.root/'build/cxx-sanitizers';folder.mkdir(exist_ok=True);t.env['ASAN_OPTIONS']='halt_on_error=1:detect_leaks=0';t.env['UBSAN_OPTIONS']='halt_on_error=1';t.spec['resource_limits']['maximum_output_bytes']=65536
 source=ROOT/'emulation/compat/cxx.c';cc='/Library/Developer/CommandLineTools/usr/bin/clang'
 # Explicitly select the previously qualified single-context branch before
 # adapting instructions; the new cooperative branch is ARM-executed separately.
 canonical=folder/'cxx-canonical.c';shutil.copyfile(source,canonical)
 original=t.command([cc,'-E','-P','-x','c',canonical],folder,'cxx-host-preprocess-single-context',seconds=30);barrier='__asm__ volatile("dmb sy":::"memory");'
 if original.count(barrier)!=4:raise ValueError('Reviewed host barrier adaptation no longer matches')
 (folder/'cxx-under-test.c').write_text(original.replace(barrier,'__atomic_thread_fence(__ATOMIC_SEQ_CST);'))
 wrapper=folder/'host-runtime.c';wrapper.write_text('''#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
static void finish(int code) __attribute__((noreturn));
static void finish(int code){exit(code);}
static void fail(const char *s){fprintf(stderr,"SS_HOST_CXX_REFUSAL:%s\\n",s);finish(80);}
static void ss_abort(void){finish(134);}
'''+''.join('#define '+n+' ss_'+n+'\n' for n in NAMES)+'#include "cxx-under-test.c"\n')
 edge=folder/'edges.c';shutil.copyfile(ROOT/'emulation/compat/cxx_lifecycle_edges.c',edge)
 flags=[cc,'-std=c99','-O1','-g','-fsanitize=address,undefined','-fno-omit-frame-pointer'];runtime=folder/'host-runtime.o'
 t.command([*flags,'-c',wrapper,'-o',runtime],folder,'cxx-host-sanitizer-build',seconds=30)
 controls={}
 for variant,expected,marker in [('SS_CXX_CAPACITY',0,'SS_CXX_CAPACITY_REAL_CALLBACKS_REUSE_PASS'),('SS_CXX_REENTRANT',0,'SS_CXX_REENTRANT_FINALIZE_ONCE_AND_C_ATEXIT_PASS'),('SS_CXX_INVALID_GUARD',80,'SS_HOST_CXX_REFUSAL:C++ guard state')]:
  obj=folder/(variant+'.o');program=folder/variant
  t.command([*flags,*['-D'+n+'=ss_'+n for n in NAMES if n!='abort'],'-D'+variant,'-c',edge,'-o',obj],folder,'cxx-host-edge-build-'+variant,seconds=30)
  t.command([*flags,obj,runtime,'-o',program],folder,'cxx-host-edge-link-'+variant,seconds=30)
  out=t.command([program],folder,'cxx-host-edge-execute-'+variant,seconds=15,expected=expected)
  if marker not in out or 'ERROR: AddressSanitizer' in out or 'runtime error:' in out:raise ValueError('Actual C++ host sanitizer edge failed')
  controls[variant]={'program_sha256':digest_file(program),'output':out,'exit_status':expected}
 report={'kind':'actual-host-CXX-registry-guard-ASAN-UBSAN','canonical_source_sha256':digest_file(source),'derived_source_sha256':digest_file(folder/'cxx-under-test.c'),'adaptation':'Single-context branch preprocessed with thread profile disabled; exactly four ARM DMB operations replaced with host sequentially consistent atomic fences; public APIs prefixed, no host runtime interposition.','controls':controls,'ARM_instrumented':False,'QNX':False,'factory_SYNC':False,'source_sha256':digest_file(Path(__file__))};atomic_json(t.root/'cxx-sanitizer-qualification.json',report);return report
if __name__=='__main__':print(json.dumps(qualify(),indent=2))
