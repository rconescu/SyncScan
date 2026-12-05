#!/usr/bin/env python3
"""Real Mesa decoder validation under host ASAN/UBSAN; not guest evidence."""
import json,shutil
from pathlib import Path
from syncscan.qnx_toolchain import Toolchain
from syncscan.package import ROOT
from syncscan.packages import digest_file
from syncscan.integrity import atomic_json
from syncscan.gles_transport import generate

def qualify():
 t=Toolchain(Path.home()/'Library/Caches/SyncScanEngineering/software-graphics');receipt=json.loads((t.root/'build-receipt.json').read_text());egl_receipt=json.loads((t.root/'EGL-build.json').read_text());egl=t.root/'build/egl-core/libSyncScanEGL.dylib';host=t.root/'build/bridge';host.mkdir(exist_ok=True);generate(host)
 if digest_file(egl)!=egl_receipt['library_sha256'] or any(digest_file(t.root/name)!=sha for name,sha in receipt['libraries'].items()):raise ValueError('Reviewed graphics dependencies changed')
 names=['bridge_host.c','bridge_protocol.h','egl_bridge_host.c','egl_offscreen.h','gles_bridge_host.c','gles_backend_probe.c']
 for name in names:shutil.copyfile(ROOT/'emulation/graphics'/name,host/name)
 mesa=next(t.root/p for p in receipt['libraries'] if 'OSMesa' in p);glapi=next(t.root/p for p in receipt['libraries'] if 'glapi' in p);program=host/'gles-decoder-probe'
 t.command([t.env['CC'],'-O1','-g','-std=c11','-Wall','-Wextra','-fsanitize=address,undefined','-fno-omit-frame-pointer','-I',t.root/'sources/mesa-24.3.4/include','-DSS_HAVE_EGL_ADAPTER','-DSS_HAVE_GLES_ADAPTER','-DSS_QEMU_PATH="unused-not-executed"',host/'gles_backend_probe.c',egl,mesa,glapi,'-Wl,-rpath,'+str(egl.parent),'-Wl,-rpath,'+str(mesa.parent),'-Wl,-rpath,'+str(glapi.parent),'-o',program],host,'GLES-decoder-build',seconds=30)
 t.env.update(GALLIUM_DRIVER='softpipe',MESA_SHADER_CACHE_DISABLE='true',MESA_GLTHREAD='false',ASAN_OPTIONS='detect_leaks=0:abort_on_error=1:halt_on_error=1',UBSAN_OPTIONS='halt_on_error=1:print_stacktrace=0');out=t.command([program],host,'GLES-decoder-actual-errors',seconds=30)
 if 'SS_HOST_GLES_ACTUAL_DECODER_BOUNDS_AND_ERRORS_PASS' not in out or 'contexts=0 surfaces=0' not in out or 'ERROR: AddressSanitizer' in out or 'runtime error:' in out:raise ValueError('Host real decoder negative acceptance failed')
 report={'kind':'actual-host-Mesa-decoder-negative-acceptance','ASAN_UBSAN_decoder_and_probe':True,'Mesa_and_EGL_library_instrumented':False,'output':out,'program_sha256':digest_file(program),'EGL_library_sha256':digest_file(egl),'source_sha256':{str((ROOT/'emulation/graphics'/name).relative_to(ROOT)):digest_file(ROOT/'emulation/graphics'/name) for name in names},'guest':False,'QNX':False,'factory_SYNC':False};atomic_json(t.root/'GLES-decoder-qualification.json',report);return report
if __name__=='__main__':print(json.dumps(qualify(),indent=2))
