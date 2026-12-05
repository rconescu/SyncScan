#!/usr/bin/env python3
"""Reuse unmodified MIT Mesa EGL core with a narrow own OSMesa backend.
No DRI/physical graphics access, second source tree, SDK or system installation.
"""
import json,shlex,shutil,re,sys
from pathlib import Path
from syncscan.qnx_toolchain import Toolchain
from syncscan.package import ROOT
from syncscan.packages import digest_file
from syncscan.integrity import atomic_json
from build_software_graphics import source

def build(sanitize=False,context_limit=2):
 if context_limit not in (2,4):raise ValueError("Only reviewed two/four-context reference budgets are supported")
 t=Toolchain(Path.home()/'Library/Caches/SyncScanEngineering/software-graphics');tree,provenance=source(t);base=t.root/'build/softpipe';folder=t.root/'build/egl-core';folder.mkdir(exist_ok=True)
 prior=json.loads((t.root/'build-receipt.json').read_text())
 if any(digest_file(t.root/name)!=sha for name,sha in prior['libraries'].items()):raise ValueError('Reviewed renderer dependency changed')
 recipe=next(x for x in json.loads((base/'compile_commands.json').read_text()) if x['file'].endswith('/frontends/osmesa/osmesa.c'));args=shlex.split(recipe['command']);flags=args[1:args.index('-MD')]
 flags += (['-fsanitize=address,undefined','-fno-omit-frame-pointer'] if sanitize else [])
 flags += ['-I',str(tree/'src/egl'),'-I',str(tree/'src/egl/main'),'-D_EGL_NATIVE_PLATFORM=_EGL_PLATFORM_SURFACELESS','-DHAVE_SURFACELESS_PLATFORM','-DEGL_NO_PLATFORM_SPECIFIC_TYPES']
 upstream=(tree/'src/egl/meson.build').read_text().split('g_egldispatchstubs_c',1)[0];names=re.findall(r"'main/([a-z0-9_]+\.c)'",upstream)
 if not 10<=len(names)<=24 or len(set(names))!=len(names):raise ValueError('Unexpected pinned EGL core file inventory')
 driver=ROOT/'emulation/graphics/egl_osmesa_driver.c';shutil.copyfile(driver,folder/driver.name);shutil.copyfile(ROOT/'emulation/graphics/egl_offscreen.h',folder/'egl_offscreen.h');flags+=['-I',str(folder)];paths=[tree/'src/egl/main'/name for name in names]+[folder/driver.name];objects=[]
 for index,file in enumerate(paths):
  actual_flags=flags+(['-DSS_EGL_CONTEXT_LIMIT='+str(context_limit)] if file.name==driver.name else [])
  obj=folder/(('driver-'+str(context_limit)) if file.name==driver.name else str(index));obj=obj.with_suffix('.o');stamp=obj.with_suffix('.json');key={'source_sha256':digest_file(file),'flags':actual_flags,'original_tree_sha256':provenance['tree_sha256'],'adapter_header_sha256':digest_file(folder/'egl_offscreen.h')}
  if not obj.exists() or not stamp.exists() or json.loads(stamp.read_text())!=key:
   t.command([t.env['CC'],*actual_flags,'-c',file,'-o',obj],base,'EGL-core-compile-'+str(index),seconds=30);atomic_json(stamp,key)
  objects.append(obj)
 library=folder/('libSyncScanEGL-threaded.dylib' if context_limit==4 else 'libSyncScanEGL.dylib');mesa=t.root/next(name for name in prior['libraries'] if 'OSMesa' in name);glapi=t.root/next(name for name in prior['libraries'] if 'glapi' in name)
 t.command([t.env['CXX'],'-dynamiclib',*(['-fsanitize=address,undefined'] if sanitize else []),*objects,base/'src/util/libmesa_util.a',base/'src/c11/impl/libmesa_util_c11.a',mesa,glapi,'-Wl,-rpath,'+str(mesa.parent),'-Wl,-rpath,'+str(glapi.parent),'-Wl,-install_name,@rpath/'+library.name,'-lz','-lzstd','-L/opt/homebrew/opt/zstd/lib','-o',library],base,'EGL-core-link',seconds=60)
 result={'kind':'source-built-Mesa-EGL-core-own-offscreen-driver','original_Mesa_core_unchanged':True,'upstream_tree_sha256':provenance['tree_sha256'],'upstream_core_files':names,'library_sha256':digest_file(library),'driver_source_sha256':digest_file(driver),'build_recipe_sha256':digest_file(Path(__file__)),'ASAN_UBSAN_core_and_driver':sanitize,'reference_context_limit':context_limit,'runtime_execution':False,'QNX':False,'factory_SYNC':False}
 atomic_json(t.root/('EGL-threaded-build.json' if context_limit==4 else 'EGL-build.json'),result);return result
if __name__=='__main__':print(json.dumps(build('--sanitize' in sys.argv),indent=2))
