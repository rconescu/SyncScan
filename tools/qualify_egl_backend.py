#!/usr/bin/env python3
"""Execute stock Mesa EGL validation/lifetimes with own CPU backend. Host only."""
import json,shutil
from pathlib import Path
from syncscan.qnx_toolchain import Toolchain
from syncscan.package import ROOT
from syncscan.packages import digest_file
from syncscan.integrity import atomic_json

def qualify():
 t=Toolchain(Path.home()/'Library/Caches/SyncScanEngineering/software-graphics');folder=t.root/'build/egl-core';record=json.loads((t.root/'EGL-build.json').read_text());library=folder/'libSyncScanEGL.dylib'
 if digest_file(library)!=record['library_sha256']:raise ValueError('EGL library identity changed')
 if digest_file(ROOT/'emulation/graphics/egl_osmesa_driver.c')!=record['driver_source_sha256'] or digest_file(ROOT/'tools/build_egl_backend.py')!=record['build_recipe_sha256']:raise ValueError('EGL source changed; rebuild the backend before qualification')
 source=ROOT/'emulation/graphics/egl_backend_probe.c';shutil.copyfile(source,folder/source.name);renderer=json.loads((t.root/'build-receipt.json').read_text());mesa=t.root/next(x for x in renderer['libraries'] if 'OSMesa' in x);glapi=t.root/next(x for x in renderer['libraries'] if 'glapi' in x);program=folder/'egl-backend-probe'
 t.command([t.env['CC'],'-O2','-std=c11',*(['-fsanitize=address,undefined','-fno-omit-frame-pointer'] if record.get('ASAN_UBSAN_core_and_driver') else []),'-I',t.root/'sources/mesa-24.3.4/include',folder/source.name,library,mesa,glapi,'-Wl,-rpath,'+str(folder),'-Wl,-rpath,'+str(mesa.parent),'-Wl,-rpath,'+str(glapi.parent),'-o',program],folder,'EGL-backend-probe-build',seconds=30)
 t.env.update(EGL_PLATFORM='surfaceless',GALLIUM_DRIVER='softpipe',MESA_SHADER_CACHE_DISABLE='true',MESA_GLTHREAD='false',ASAN_OPTIONS='detect_leaks=0:abort_on_error=1:halt_on_error=1',UBSAN_OPTIONS='halt_on_error=1:print_stacktrace=0')
 output=t.command([program],folder,'EGL-backend-actual-execution',seconds=30)
 if 'ERROR: AddressSanitizer' in output or 'runtime error:' in output:raise ValueError('Actual EGL sanitizer failure')
 if 'SS_MESA_EGL_CORE_HANDLES_PIXELS_BUDGETS_DEFERRED_DELETE_PASS' not in output:raise ValueError('Actual EGL acceptance absent')
 result={'kind':'actual-Mesa-EGL-core-offscreen-CPU-execution','output':output,'ASAN_UBSAN_core_and_driver':record.get('ASAN_UBSAN_core_and_driver',False),'serialized_host_caller':True,'live_pending_counts_1_1_then_released_0_0':True,'driver':'own OSMesa/GLES backing; stock Mesa API validation/handles/thread bindings/lifetimes','invalid_handles_refused':True,'actual_GLES_pixels':True,'allocation_budgets_and_deferred_deletion':True,'upstream_EGL_core_unmodified':True,'library_sha256':digest_file(library),'program_sha256':digest_file(program),'source_sha256':{str(p.relative_to(ROOT)):digest_file(p) for p in [source,ROOT/'emulation/graphics/egl_osmesa_driver.c',ROOT/'emulation/graphics/egl_offscreen.h',ROOT/'tools/build_egl_backend.py',Path(__file__)]},'ARM_guest_EGL':False,'QNX':False,'Qt_executed':False,'factory_SYNC':False}
 atomic_json(t.root/'EGL-backend-qualification.json',result);return result
if __name__=='__main__':print(json.dumps(qualify(),indent=2))
