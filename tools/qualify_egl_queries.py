#!/usr/bin/env python3
"""Frozen own ARM caller of actual Qt-observed EGL interface requirements."""
import json,shutil,sys
from pathlib import Path
from qualify_runtime_services import RuntimeExperiment
from qualify_compat_egl import APIS
from syncscan.package import ROOT
from syncscan.packages import digest_file
from syncscan.integrity import atomic_json
QUERIES=['eglBindAPI','eglQueryAPI','eglQueryString','eglQuerySurface','eglQueryContext','eglGetCurrentContext','eglGetCurrentDisplay','eglGetCurrentSurface','eglReleaseThread','eglCreatePbufferSurface']

def before():
 ex=RuntimeExperiment();ex.flags+=['-I',ex.folder/'egl-include'];src=ROOT/'emulation/compat/egl_query_probe.c';shutil.copyfile(src,ex.folder/src.name);assembly=ex.folder/'egl-query-imports.S';assembly.write_text('.text\n'+''.join('.global '+n+'\n.type '+n+',%function\n'+n+':\n udf #0\n.size '+n+',.-'+n+'\n' for n in dict.fromkeys(APIS+QUERIES)));view=ex.folder/'libsyncscan-egl-queries.so.1';ex.t.command([*ex.flags,'-shared','-Wl,-soname,libsyncscan-egl-queries.so.1',assembly,'-o',view],ex.folder,'EGL-query-imports',seconds=30);program=ex.program(ex.folder/src.name,'egl-queries',[view]);out=ex.execute(program,ex.runtime(True),80,'EGL-query-before')
 if 'unsupported import' not in out:raise ValueError('Original required EGL interface failure absent')
 report={'kind':'actual-ARM-EGL-query-first-import-failure','program_sha256':digest_file(program),'source_sha256':digest_file(src),'output':out,'Qt_executed':False,'QNX':False,'factory_SYNC':False};atomic_json(ex.t.root/'EGL-query-before.json',report);return report
def after():
 from qualify_compat_egl import prepare_after
 ex,graphics,wrapper,runtime,program,previous,library,_=prepare_after(sanitize=True,query=True)
 paths=[wrapper.parent,library.parent,graphics.root/'build/softpipe/src/gallium/targets/osmesa',graphics.root/'build/softpipe/src/mapi/shared-glapi']
 ex.t.profile.write_text(ex.t.profile.read_text().replace('(allow file-read* ','(allow file-read* '+' '.join('(subpath '+json.dumps(str(p))+')' for p in paths)+' ',1).replace('(subpath "/dev")','(literal "/dev/null") (literal "/dev/random") (literal "/dev/urandom") (subpath "/dev/fd")'))
 ex.t.env.update(GALLIUM_DRIVER='softpipe',MESA_SHADER_CACHE_DISABLE='true',MESA_GLTHREAD='false',ASAN_OPTIONS='detect_leaks=0:abort_on_error=1:halt_on_error=1',UBSAN_OPTIONS='halt_on_error=1:print_stacktrace=0');actual_qemu=ex.qemu;ex.qemu=wrapper;outputs=[]
 for i in range(3):
  out=ex.execute(program,runtime,0,'EGL-queries-after-'+str(i))
  if 'SS_EGL_QUERY_CURRENT_INVALID_HANDLE_PBUFFER_PASS' not in out or 'contexts=0 surfaces=0' not in out or 'ERROR: AddressSanitizer' in out or 'runtime error:' in out:raise ValueError('Actual EGL query/state/pbuffer acceptance failed')
  outputs.append(out)
 report={'kind':'actual-ARM-EGL-query-current-invalidated-handles-pbuffer','same_original_failing_caller':digest_file(program)==previous['program_sha256'],'program_sha256':digest_file(program),'runtime_sha256':digest_file(runtime),'host_bridge_sha256':digest_file(wrapper),'emulator_sha256':digest_file(actual_qemu),'host_bridge_ASAN_UBSAN':True,'outputs':outputs,'QNX':False,'Qt_executed':False,'factory_SYNC':False,'source_sha256':{str(p.relative_to(ROOT)):digest_file(p) for p in [ROOT/'emulation/compat'/n for n in ['runtime.c','services.c','pthread_keys.c','graphics.c','egl.c','gles.c','egl_query_probe.c']]+[ROOT/'emulation/graphics'/n for n in ['bridge_host.c','egl_bridge_host.c','bridge_protocol.h','egl_osmesa_driver.c','gles_bridge_host.c']]+[ROOT/'tools/qualify_compat_egl.py',ROOT/'tools/syncscan/gles_transport.py',Path(__file__)]}}
 atomic_json(graphics.root/'EGL-queries-qualification.json',report);return report
if __name__=='__main__':print(json.dumps(after() if '--after' in sys.argv else before(),indent=2))
