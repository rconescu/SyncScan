#!/usr/bin/env python3
"""Actual isolated host CPU shader rendering. Not guest EGL/QNX/Ford evidence."""
import json,shutil,sys
from pathlib import Path
from syncscan.qnx_toolchain import Toolchain
from syncscan.package import ROOT
from syncscan.packages import digest_file
from syncscan.integrity import atomic_json

def qualify(gles=False):
 t=Toolchain(Path.home()/'Library/Caches/SyncScanEngineering/software-graphics');receipt=json.loads((t.root/'build-receipt.json').read_text())
 for name,sha in receipt['libraries'].items():
  if digest_file(t.root/name)!=sha:raise ValueError('Source-built renderer changed')
 folder=t.root/'build/acceptance';folder.mkdir(exist_ok=True);source=ROOT/'emulation/graphics/renderer_probe.c';shutil.copyfile(source,folder/source.name)
 library=next(t.root/name for name in receipt['libraries'] if 'OSMesa' in name);program=folder/'renderer-probe';pixels=folder/'actual-softpipe.rgba'
 t.env.update(GALLIUM_DRIVER='softpipe',MESA_SHADER_CACHE_DISABLE='true',MESA_GLTHREAD='false')
 t.profile.write_text(t.profile.read_text().replace('(subpath "/dev")','(literal "/dev/null") (literal "/dev/random") (literal "/dev/urandom") (subpath "/dev/fd")'))
 t.command([t.env['CC'],'-O2','-Wall','-Wextra','-I',t.root/'sources/mesa-24.3.4/include',folder/source.name,library,'-Wl,-rpath,'+str(library.parent),'-o',program],folder,'renderer-probe-build',seconds=30)
 output=t.command([program,pixels,*(['--gles'] if gles else [])],folder,'renderer-real-shaders',seconds=30)
 if 'SS_MESA_REAL_SHADER_PIXELS_CONTEXTS_AND_ERRORS_PASS' not in output or pixels.stat().st_size!=800*480*4:raise ValueError('Actual render acceptance absent')
 result={'kind':'actual-host-CPU-OSMesa-shader-rendering','actual_Mesa_GLES_profile':gles,'output':output,'pixels_sha256':digest_file(pixels),'pixel_bytes':pixels.stat().st_size,'width':800,'height':480,'ESSL_100_shader_compile_and_link':True,'actual_draw_and_context_isolation':True,'invalid_shader_and_GL_enum_refused':True,'binary_sha256':digest_file(program),'renderer_sha256':digest_file(library),'source_sha256':{str(p.relative_to(ROOT)):digest_file(p) for p in [source,Path(__file__)]},'guest_GL':False,'EGL':False,'Qt_executed':False,'QNX':False,'factory_SYNC':False}
 atomic_json(t.root/'renderer-qualification.json',result);return result
if __name__=='__main__':print(json.dumps(qualify('--gles' in sys.argv),indent=2))
