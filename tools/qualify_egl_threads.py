#!/usr/bin/env python3
"""Frozen ARM contexts -> actual Mesa thread-local state, ownership and pixels."""
import json,shutil,sys
from pathlib import Path
from qualify_compat_egl import prepare_after,APIS
from qualify_egl_queries import QUERIES
from syncscan.package import ROOT
from syncscan.packages import digest_file
from syncscan.integrity import atomic_json
def setup(thread_backend=False):
 if thread_backend:
  from build_egl_backend import build
  build(context_limit=4)
 # Reuse the established renderer/bridge recipe; do not clone Mesa or firmware.
 ex,graphics,wrapper,unused,p,prior,library,stamp=prepare_after(sanitize=True,query=True,**({'execution_threads':True} if thread_backend else {}))
 for n in ['threads.c','threads.S']:shutil.copyfile(ROOT/'emulation/compat'/n,ex.folder/n)
 paths=[wrapper.parent,library.parent,graphics.root/'build/softpipe/src/gallium/targets/osmesa',graphics.root/'build/softpipe/src/mapi/shared-glapi']
 ex.t.profile.write_text(ex.t.profile.read_text().replace('(allow file-read* ','(allow file-read* '+' '.join('(subpath '+json.dumps(str(p))+')' for p in paths)+' ',1).replace('(subpath "/dev")','(literal "/dev/null") (literal "/dev/random") (literal "/dev/urandom") (subpath "/dev/fd")'))
 ex.t.env.update(GALLIUM_DRIVER='softpipe',MESA_SHADER_CACHE_DISABLE='true',MESA_GLTHREAD='false',ASAN_OPTIONS='detect_leaks=0:abort_on_error=1:halt_on_error=1',UBSAN_OPTIONS='halt_on_error=1:print_stacktrace=0');ex.qemu=wrapper
 source=ROOT/'emulation/compat/egl_thread_probe.c';shutil.copyfile(source,ex.folder/source.name);return ex,graphics,source,wrapper
def program(ex,source):
 assembly=ex.folder/'egl-thread-import.S';names=APIS+QUERIES+['glClearColor','glClear','glReadPixels','glGetError','glFinish'];assembly.write_text('.text\n'+''.join('.global '+n+'\n.type '+n+',%function\n'+n+':\n udf #0\n.size '+n+',.-'+n+'\n' for n in dict.fromkeys(names)));view=ex.folder/'libsyncscan-egl-thread.so.1';ex.t.command([*ex.flags,'-shared','-Wl,-soname,libsyncscan-egl-thread.so.1',assembly,'-o',view],ex.folder,'EGL-thread-import-view',seconds=30);return ex.program(ex.folder/source.name,'egl-thread-client',[view])
def runtime(ex):
 rt=ex.folder/'egl-thread-runtime.elf';ex.t.command([*ex.flags,'-static','-Wl,--build-id=none','-Wl,-T,runtime.ld','start.S','runtime.c','threads.S','-DSS_COMPAT_SERVICES','-DSS_COMPAT_THREADS','-DSS_COMPAT_GRAPHICS','-DSS_COMPAT_EGL','-DSS_COMPAT_GLES','-DSS_COMPAT_THREAD_GRAPHICS','-o',rt],ex.folder,'EGL-thread-runtime',seconds=30);return rt
def before():
 ex,graphics,source,wrapper=setup();p=program(ex,source);rt=runtime(ex);out=ex.execute(p,rt,42,'EGL-thread-before');saved=ex.folder/'egl-thread-before-runtime.elf';shutil.copyfile(rt,saved)
 if 'SS_ARM_EGL_CONTEXT_WRONG_RESULTS:' not in out:raise ValueError('Actual cross-context EGL state failure absent')
 record={'kind':'actual-ARM-EGL-single-host-thread-context-error-ownership-failure','program_sha256':digest_file(p),'source_sha256':digest_file(source),'runtime_sha256':digest_file(saved),'wrapper_sha256':digest_file(wrapper),'output':out,'QNX':False};atomic_json(ex.t.root/'EGL-thread-before.json',record);return record
def corrected_before():
 ex,graphics,source,wrapper=setup();original=json.loads((ex.t.root/'EGL-thread-original-error-assumption-before.json').read_text());p=program(ex,source);rt=ex.folder/'egl-thread-before-runtime.elf'
 if digest_file(rt)!=original['runtime_sha256']:raise ValueError('Original pre-routing runtime changed')
 out=ex.execute(p,rt,42,'EGL-thread-corrected-before')
 if 'SS_ARM_EGL_CONTEXT_WRONG_RESULTS:' not in out:raise ValueError('Corrected caller did not retain actual context failure')
 record={'kind':'actual-ARM-EGL-single-host-thread-context-error-ownership-failure','program_sha256':digest_file(p),'source_sha256':digest_file(source),'runtime_sha256':digest_file(rt),'wrapper_sha256':digest_file(wrapper),'output':out,'QNX':False,'original_candidate':original,'fixture_correction':'Original expected a pending error to survive successful EGL query calls. Khronos documents last-call error. Read error before those calls; original source/ELF and its still-failing42 result retained privately, not mislabeled fixed.'};atomic_json(ex.t.root/'EGL-thread-before.json',record);return record
def after():
 ex,graphics,source,wrapper=setup(True);record=json.loads((ex.t.root/'EGL-thread-before.json').read_text());p=ex.folder/'egl-thread-client.elf'
 if digest_file(p)!=record['program_sha256'] or digest_file(source)!=record['source_sha256']:raise ValueError('Frozen EGL context caller changed')
 rt=runtime(ex);ex.owned[p]=digest_file(p);outputs=[]
 for i in range(3):
  out=ex.execute(p,rt,0,'EGL-thread-after-'+str(i))
  if not all(s in out for s in ['SS_ARM_EGL_REAL_THREAD_CURRENT_ERRORS_OWNERSHIP_AND_COLORED_PIXELS_PASS','contexts=0 surfaces=0','SS_HOST_EXECUTION_THREADS_JOINED']) or 'ERROR: AddressSanitizer' in out or 'runtime error:' in out:raise ValueError('Actual thread-local graphics or cleanup failed')
  outputs.append(out)
 edge=ROOT/'emulation/compat/egl_thread_edges.c';shutil.copyfile(edge,ex.folder/edge.name);assembly=ex.folder/'EGL-edge-import.S';assembly.write_text('.text\n.global ss_gl_call\n.type ss_gl_call,%function\nss_gl_call: udf #0\n.size ss_gl_call,.-ss_gl_call\n');view=ex.folder/'libsyncscan-graphics-reference.so.1';ex.t.command([*ex.flags,'-shared','-Wl,-soname,libsyncscan-graphics-reference.so.1',assembly,'-o',view],ex.folder,'EGL-edge-import-view',seconds=30);edges={}
 for variant,expected,marker in [('',0,'SS_ARM_EGL_FOUR_CONTEXT_LIMIT_REFUSAL_AND_REUSE_PASS'),('SS_EGL_BAD_TAG',70,'SS_HOST_GL_UNSUPPORTED operation=128'),('SS_EGL_BAD_TAG_LENGTH',70,'SS_HOST_GL_UNSUPPORTED operation=128'),('SS_EGL_THREADED_LEGACY',70,'SS_HOST_GL_UNSUPPORTED operation=1')]:
  ex.flags+=(['-D'+variant] if variant else []);candidate=ex.program(ex.folder/edge.name,variant.lower() or 'egl-four-context-budget',[ex.folder/'libsyncscan-egl-thread.so.1',view]);ex.flags=ex.flags[:-1] if variant else ex.flags
  out=ex.execute(candidate,rt,expected,'EGL-thread-edge-'+(variant or 'budget'))
  if marker not in out or 'SS_HOST_EXECUTION_THREADS_JOINED' not in out or 'ERROR: AddressSanitizer' in out or 'runtime error:' in out:raise ValueError('Actual rendering limit/route refusal absent')
  edges[variant or 'budget']={'program_sha256':digest_file(candidate),'output':out,'exit_status':expected}
 report={'kind':'actual-ARM-cooperative-contexts-real-host-Mesa-EGL-threads','same_corrected_frozen_failing_caller':True,'before':record,'outputs':outputs,'edge_cases':edges,'program_sha256':digest_file(p),'runtime_sha256':digest_file(rt),'wrapper_sha256':digest_file(wrapper),'host_bridge_ASAN_UBSAN':True,'offscreen_reference_context_limit':4,'default_offscreen_context_limit_unchanged':2,'Mesa_instrumented':False,'preemption':False,'QNX':False,'Qt':False,'factory_SYNC':False,'source_sha256':{str(p.relative_to(ROOT)):digest_file(p) for p in [source,edge,*[ROOT/'emulation/compat'/n for n in ['runtime.c','threads.c','graphics.c','egl.c']],*[ROOT/'emulation/graphics'/n for n in ['execution_threads.c','bridge_host.c','bridge_protocol.h']],ROOT/'tools/qualify_compat_egl.py',Path(__file__)]}};atomic_json(ex.t.root/'EGL-threads-qualification.json',report);return report
if __name__=='__main__':print(json.dumps(after() if '--after' in sys.argv else corrected_before() if '--corrected-before' in sys.argv else before(),indent=2))
