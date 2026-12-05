#!/usr/bin/env python3
"""Same ARM caller, unchanged GNU emutls source, independently adapted gthreads.
The single-context helper actually fails before replacement. No QNX SDK/TCB.
"""
import json,shutil,sys
from pathlib import Path
from qualify_compiler_tls import prepare as compiler_prepare
from qualify_large_modules import execute
from syncscan.package import ROOT
from syncscan.packages import digest_file
from syncscan.integrity import atomic_json

def prepare():
 ex,single,unused,provenance=compiler_prepare();folder=ex.folder/'compiler-threaded-tls';folder.mkdir(exist_ok=True)
 for name in ['emutls.c','gthr-single.h','COPYING3','COPYING.RUNTIME','tconfig.h','tsystem.h','coretypes.h','tm.h','libgcc_tm.h','gthr.h']:shutil.copyfile(single/name,folder/name)
 (folder/'tsystem.h').write_text((folder/'tsystem.h').read_text()+'extern void *calloc(size_t,size_t);extern void *realloc(void *,size_t);\n')
 for n in ['threads.c','threads.S','modules.c']:shutil.copyfile(ROOT/'emulation/compat'/n,ex.folder/n)
 return ex,folder,provenance
def helper(ex,folder,threaded):
 if threaded:shutil.copyfile(ROOT/'emulation/compat/gthr_cooperative.h',folder/'gthr.h')
 target=folder/('thread-aware.so.1' if threaded else 'single-context.so.1');ex.t.command([*ex.flags,'-I',folder,'-fPIC','-shared','-Wl,-soname,libssmiddle.so.1','-Wl,--no-undefined',*(['-DSS_GTHREAD_STRESS_YIELD'] if threaded else []),folder/'emutls.c',ex.link_folder/'libc-link-view.so.3','-o',target],ex.folder,'compiler-TLS-helper-'+str(threaded),seconds=30);return target
def runtime(ex):
 target=ex.folder/'threaded-compiler-tls-runtime.elf';ex.t.command([*ex.flags,'-static','-Wl,--build-id=none','-Wl,-T,runtime.ld','start.S','runtime.c','threads.S','-DSS_COMPAT_SERVICES','-DSS_COMPAT_THREADS','-DSS_COMPAT_MULTI','-DSS_COMPAT_LARGE_LOADER','-o',target],ex.folder,'threaded-compiler-TLS-runtime',seconds=30);return target
def before():
 ex,folder,provenance=prepare();old=helper(ex,folder,False);source=ROOT/'emulation/compat/compiler_thread_tls_probe.c';shutil.copyfile(source,ex.folder/source.name)
 many=folder/'many.c';many.write_text(''.join('static __thread unsigned v'+str(i)+';\n' for i in range(80))+'int ss_tls_many(unsigned tag,unsigned round){\n'+''.join('if(!round){if(v%d)return 1;v%d=tag*1000+%d;}else if(v%d!=tag*1000+%d)return 2;\n'%(i,i,i,i,i) for i in range(80))+'return 0;}\n')
 obj=folder/'many.o';ex.t.command([*ex.flags,'-c',many,'-o',obj],ex.folder,'threaded-TLS-many-build',seconds=30)
 legacy=ex.program(ex.folder/source.name,'threaded-compiler-tls-legacy',[obj,old]);original=source.read_text();search='memory=malloc(8*1024*1024-4096);if(!memory)return 4;free(memory);';replacement='''unsigned stats[12],after[12];extern int ss_compat_heap_statistics(unsigned *,unsigned);
 if(ss_compat_heap_statistics(stats,12)||!stats[0]||stats[2]<1024*1024)return 4;
 for(unsigned owner=1;owner<8;owner++)if(stats[4+owner])return 5;
 memory=malloc(stats[2]-64);if(!memory)return 6;free(memory);
 if(ss_compat_heap_statistics(after,12)||after[0]!=stats[0]||after[4]!=stats[4])return 7;
 printf("SS_TLS_HEAP_LIVE:%u FREE:%u LARGEST:%u ROOT:%u\\n",stats[0],stats[1],stats[2],stats[4]);'''
 if original.count(search)!=1:raise ValueError('Reviewed heap-check correction no longer matches')
 corrected=folder/'corrected-client.c';corrected.write_text(original.replace(search,replacement))
 asm=folder/'heap-statistics-view.S';asm.write_text('.text\n.file "syncscan-heap-statistics-view.S"\n.global ss_compat_heap_statistics\n.type ss_compat_heap_statistics,%function\nss_compat_heap_statistics:\n udf #0\n');view=folder/'lab-view.so.1';ex.t.command([*ex.flags,'-shared','-Wl,-soname,libsyncscan-lab.so.1',asm,'-o',view],ex.folder,'threaded-TLS-heap-view',seconds=30)
 p=ex.program(corrected,'threaded-compiler-tls-client',[obj,old,view]);unused=folder/'unused.c';unused.write_text('int ss_unused_owned_object;\n');leaf=folder/'unused.so.1';ex.t.command([*ex.flags,'-fPIC','-shared','-Wl,-soname,libssleaf.so.1',unused,ex.link_folder/'libc-link-view.so.3','-o',leaf],ex.folder,'threaded-TLS-owned-placeholder',seconds=30)
 built=runtime(ex);rt=folder/'frozen-runtime.elf';shutil.copyfile(built,rt);out=execute(ex,[p,old,leaf],rt,'threaded-TLS-before',42)
 if 'SS_COMPILER_TLS_CROSS_CONTEXT_MISMATCH' not in out:raise ValueError('Actual single-context helper isolation failure absent')
 record={'kind':'actual-ARM-GNU-single-context-helper-isolation-failure','program_sha256':digest_file(p),'source_sha256':digest_file(source),'corrected_client_source_sha256':digest_file(corrected),'legacy_client_sha256':digest_file(legacy),'single_helper_sha256':digest_file(old),'runtime_sha256':digest_file(rt),'runtime_source_sha256':{str(p.relative_to(ROOT)):digest_file(p) for p in [ROOT/'emulation/compat'/n for n in ['runtime.c','start.S','runtime.ld','threads.c','threads.S','pthread_keys.c','services.c','modules.c']]},'output':out,'provenance':provenance,'QNX':False};atomic_json(ex.t.root/'threaded-compiler-tls-before.json',record);return record
def refresh_runtime():
 # Preserve the original R24 pair. A semantic service change requires a new
 # actual failing-helper/successful-helper comparison, not a relaxed hash check.
 ex,folder,provenance=prepare();prior_path=ex.t.root/'threaded-compiler-tls-before.json';record=json.loads(prior_path.read_text());p=ex.folder/'threaded-compiler-tls-client.elf';source=ROOT/'emulation/compat/compiler_thread_tls_probe.c'
 if digest_file(p)!=record['program_sha256'] or digest_file(source)!=record['source_sha256'] or digest_file(folder/'single-context.so.1')!=record['single_helper_sha256'] or digest_file(folder/'frozen-runtime.elf')!=record['runtime_sha256']:raise ValueError('Original paired experiment changed')
 built=runtime(ex);sha=digest_file(built);target=folder/('frozen-runtime-'+sha[:16]+'.elf')
 if target.exists() and digest_file(target)!=sha:raise ValueError('Existing frozen current runtime changed')
 if not target.exists():shutil.copyfile(built,target)
 out=execute(ex,[p,folder/'single-context.so.1',folder/'unused.so.1'],target,'threaded-TLS-current-runtime-before',42)
 if 'SS_COMPILER_TLS_CROSS_CONTEXT_MISMATCH' not in out:raise ValueError('Current runtime did not reproduce unadapted helper failure')
 updated={**record,'runtime_sha256':sha,'runtime_file':target.name,'runtime_source_sha256':{str(p.relative_to(ROOT)):digest_file(p) for p in [ROOT/'emulation/compat'/n for n in ['runtime.c','start.S','runtime.ld','threads.c','threads.S','pthread_keys.c','services.c','modules.c']]},'output':out,'previous_experiment_record_sha256':digest_file(prior_path),'previous_runtime_sha256':record['runtime_sha256'],'reason':'Actual semantic runtime change; original caller/helper/experiment preserved. New frozen whole-runtime pair, no relaxed comparison.'};atomic_json(ex.t.root/'threaded-compiler-tls-current-before.json',updated);return updated
def after(current=False):
 ex,folder,provenance=prepare();record=json.loads((ex.t.root/('threaded-compiler-tls-current-before.json' if current else 'threaded-compiler-tls-before.json')).read_text());p=ex.folder/'threaded-compiler-tls-client.elf';source=ROOT/'emulation/compat/compiler_thread_tls_probe.c'
 if digest_file(p)!=record['program_sha256'] or digest_file(source)!=record['source_sha256'] or digest_file(folder/'corrected-client.c')!=record['corrected_client_source_sha256'] or digest_file(folder/'single-context.so.1')!=record['single_helper_sha256']:raise ValueError('Frozen TLS client/single helper changed')
 adapted=helper(ex,folder,True);name=record['runtime_file'] if current else 'frozen-runtime.elf'
 if Path(name).name!=name or not name.startswith('frozen-runtime') or not name.endswith('.elf'):raise ValueError('Unsafe frozen-runtime name')
 rt=folder/name
 if digest_file(folder/'emutls.c')!=provenance['unchanged_reused_file_sha256']['libgcc/emutls.c']:raise ValueError('GNU emutls source changed')
 if digest_file(rt)!=record['runtime_sha256']:raise ValueError('Frozen OS compatibility runtime changed; helper comparison is no longer isolated')
 source_identity='matches-frozen-build'
 if any(digest_file(ROOT/n)!=h for n,h in record['runtime_source_sha256'].items()):
  # Reproducible builds allow excluded-feature source edits to reuse the exact
  # qualified executable. A fresh complete rebuild must match its WHOLE hash;
  # no relaxed loadable-segment comparison or imported receipt grants authority.
  rebuilt=runtime(ex)
  if digest_file(rebuilt)!=record['runtime_sha256']:raise ValueError('Current source rebuild differs from frozen runtime; prepare a new paired experiment')
  source_identity='changed-but-independent-whole-ELF-rebuild-identical'
 outputs=[]
 for i in range(3):
  out=execute(ex,[p,adapted,folder/'unused.so.1'],rt,'threaded-TLS-after-'+str(i))
  if 'SS_GNU_TLS_ACTUAL_CONTEXT_ISOLATION_GROWTH_ALIGNMENT_RECLAIM_PASS' not in out:raise ValueError('Actual GNU compiler TLS context isolation absent')
  outputs.append(out)
 legacy=ex.folder/'threaded-compiler-tls-legacy.elf'
 if digest_file(legacy)!=record['legacy_client_sha256']:raise ValueError('Original contiguous-allocation fixture changed')
 legacy_failure=execute(ex,[legacy,adapted,folder/'unused.so.1'],rt,'threaded-TLS-legacy-contiguous-refusal',4)
 report={'kind':'actual-ARM-GNU-emutls-cooperative-context-execution','same_original_failing_client':True,'same_OS_compatibility_runtime':True,'new_current_runtime_pair':current,'current_runtime_source_identity':source_identity,'before':record,'outputs':outputs,'program_sha256':digest_file(p),'threaded_helper_sha256':digest_file(adapted),'runtime_sha256':digest_file(rt),'GNU_emutls_source_unchanged':True,'provenance':provenance,'independent_adapter_sha256':digest_file(ROOT/'emulation/compat/gthr_cooperative.h'),'stress_yields_in_once_and_mutex':True,'additional_compiler_TLS_variables_per_worker':80,'legacy_contiguous_allocation_fixture':{'sha256':digest_file(legacy),'output':legacy_failure,'exit_status':4,'corrected_check':'Actual per-context live allocation totals and largest free extent; not near-total contiguous capacity.'},'QNX':False,'QNX_native_TLS_layout':False,'CXX_thread_local_destructors':False,'preemption':False,'source_sha256':{str(p.relative_to(ROOT)):digest_file(p) for p in [source,ROOT/'emulation/compat/gthr_cooperative.h',Path(__file__)]}};atomic_json(ex.t.root/('threaded-compiler-tls-current-qualification.json' if current else 'threaded-compiler-tls-qualification.json'),report);return report
if __name__=='__main__':print(json.dumps(refresh_runtime() if '--refresh-runtime' in sys.argv else after('--current-runtime' in sys.argv) if '--after' in sys.argv else before(),indent=2))
