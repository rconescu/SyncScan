#!/usr/bin/env python3
"""Reuse verified GNU emutls; execute own compiler TLS caller, never a QNX SDK.

GCC emutls.c and gthr-single.h remain unchanged, private, and retain their
GPL3-or-later/GCC Runtime Library Exception3.1 notices and license files.
The generated configuration declares ISO functions only; it is not a sysroot.
"""
import hashlib,json,shutil,sys,tarfile
from pathlib import Path
from qualify_runtime_services import RuntimeExperiment
from syncscan.integrity import atomic_json
from syncscan.package import ROOT
from syncscan.packages import digest_file
from syncscan.qnx_toolchain import recipe

def prepare():
 ex=RuntimeExperiment();base=ex.prefix.parent;spec=next(s for s in recipe()['sources'] if s['id']=='gcc-qnx-11.2.0');archive=base/spec['archive']
 if archive.stat().st_size!=spec['bytes'] or digest_file(archive)!=spec['sha256']:raise ValueError('Existing GCC source archive identity changed')
 folder=ex.folder/'compiler-tls';folder.mkdir(exist_ok=True);hashes={}
 with tarfile.open(archive) as tar:
  for name in ['libgcc/emutls.c','libgcc/gthr-single.h','COPYING3','COPYING.RUNTIME']:
   content=tar.extractfile(spec['prefix']+'/'+name).read();source=base/'sources'/spec['prefix']/name
   if source.read_bytes()!=content:raise ValueError('Existing GNU runtime source changed: '+name)
   target=folder/Path(name).name;target.write_bytes(content);hashes[name]=hashlib.sha256(content).hexdigest()
 for name in ['tconfig.h','coretypes.h','tm.h','libgcc_tm.h']:(folder/name).write_text('/* Independent empty configuration for this standalone GNU emutls build. */\n')
 (folder/'gthr.h').write_text('/* Exactly one context. No thread scheduler or active gthreads. */\n#include "gthr-single.h"\n')
 (folder/'tsystem.h').write_text('/* Independent ISO declarations; no target SDK headers. */\ntypedef __SIZE_TYPE__ size_t;\n#define NULL ((void *)0)\nextern void *malloc(size_t); extern void free(void *);\nextern void *memcpy(void *,const void *,size_t); extern void *memset(void *,int,size_t);\nextern void abort(void) __attribute__((noreturn));\n')
 for name in ['compiler_tls_probe.c','compiler_tls_other.c']:shutil.copyfile(ROOT/'emulation/compat'/name,folder/name)
 obj=folder/'emutls.o';ex.t.command([*ex.flags,'-I',folder,'-c',folder/'emutls.c','-o',obj],ex.folder,'compiler-tls-GNU-runtime-build',seconds=30)
 return ex,folder,obj,{'source_archive_sha256':spec['sha256'],'source_url':spec['url'],'unchanged_reused_file_sha256':hashes,'license':'GPL-3.0-or-later WITH GCC-exception-3.1','single_context_configuration':True,'QNX_sysroot':False}

def before():
 ex,folder,obj,provenance=prepare();record=ex.t.root/'compiler-tls-before.json';program=ex.folder/'compiler-tls.elf'
 if record.exists():
  result=json.loads(record.read_text())
  if digest_file(program)!=result['program_sha256']:raise ValueError('Frozen TLS caller changed')
  return result
 source=folder/'compiler_tls_probe.c';raw=folder/'caller.o'
 ex.t.command([*ex.flags,'-DSYNCSCAN_INERT_LINK_ANALYSIS=1','-c',source,'-o',raw],ex.folder,'compiler-tls-original-object',seconds=30)
 imports=ex.t.command([ex.prefix/'bin'/(ex.t.target+'-nm'),'-u',raw],ex.folder,'compiler-tls-object-imports',seconds=30)
 if '__emutls_get_address' not in imports:raise ValueError('Actual compiler TLS helper requirement absent')
 try:ex.program(source,'compiler-tls-no-helper',[folder/'compiler_tls_other.c'])
 except ValueError as error:
  missing=str(error)
  if 'undefined reference to `__emutls_get_address' not in missing:raise
 else:raise ValueError('Expected actual missing GNU helper link failure absent')
 program=ex.program(source,'compiler-tls',[folder/'compiler_tls_other.c',obj]);output=ex.execute(program,ex.runtime(True),80,'compiler-tls-runtime-before')
 if 'abortSS_COMPAT_REJECT:unsupported import' not in output:raise ValueError('Actual next runtime failure absent')
 result={'kind':'actual-GNU-compiler-TLS-link-and-runtime-failure','program_sha256':digest_file(program),'source_sha256':{n:digest_file(folder/n) for n in ['compiler_tls_probe.c','compiler_tls_other.c']},'actual_object_undefined_symbols':imports,'actual_link_failure':'undefined reference to __emutls_get_address','output':output,'provenance':provenance,'QNX':False};atomic_json(record,result);return result

def after():
 ex,folder,obj,provenance=prepare();record=json.loads((ex.t.root/'compiler-tls-before.json').read_text());program=ex.folder/'compiler-tls.elf'
 if digest_file(program)!=record['program_sha256'] or any(digest_file(folder/n)!=h for n,h in record['source_sha256'].items()):raise ValueError('Frozen GNU TLS caller changed')
 ex.owned[program]=digest_file(program);runtime=ex.runtime(True);outputs=[]
 for i in range(3):
  output=ex.execute(program,runtime,0,'compiler-tls-after-'+str(i))
  if 'SS_GNU_COMPILER_TLS_INITIALIZED_ZERO_ALIGNED_CONSTRUCTOR_CROSS_TU_PASS' not in output:raise ValueError('Actual compiler TLS results absent')
  outputs.append(output)
 ex.flags+=['-DSS_TLS_OOM'];oom=ex.program(folder/'compiler_tls_probe.c','compiler-tls-oom',[obj]);ex.flags.pop();failure=ex.execute(oom,runtime,134,'compiler-tls-oom')
 if 'SS_TLS_OOM_ATTEMPT' not in failure or 'SS_COMPAT_ABORT' not in failure or 'SS_TLS_UNEXPECTED_ATEXIT' in failure:raise ValueError('GNU allocator failure did not terminate without atexit')
 report={'kind':'actual-ARM-GNU-compiler-TLS-main-context-only','same_original_failing_caller':True,'program_sha256':digest_file(program),'runtime_sha256':digest_file(runtime),'before':record,'outputs':outputs,'allocation_failure':{'program_sha256':digest_file(oom),'output':failure,'exit_status':134,'atexit_not_called':True},'provenance':provenance,'QNX':False,'Qt_executed':False,'cross_thread_isolation':False,'QNX_TLS_layout':False,'SIGABRT_delivery':False,'source_sha256':{str(p.relative_to(ROOT)):digest_file(p) for p in [ROOT/'emulation/compat'/n for n in ['compiler_tls_probe.c','compiler_tls_other.c','runtime.c']]+[Path(__file__)]}}
 atomic_json(ex.t.root/'compiler-tls-qualification.json',report);return report
if __name__=='__main__':print(json.dumps(after() if '--after' in sys.argv else before(),indent=2))
