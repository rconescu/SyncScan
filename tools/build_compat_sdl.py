#!/usr/bin/env python3
"""Pinned existing SDL source, actual upstream QNX software backend, own runtime.
No SDK, downloaded binary execution, factory UI, installer or physical device.
Modified upstream sources remain private and are plainly marked as altered.
"""
import argparse,json,shutil
from pathlib import Path
from qualify_runtime_services import RuntimeExperiment
from syncscan.native_ui import sdl_source
from syncscan.package import ROOT
from syncscan.packages import digest_file
from syncscan.integrity import atomic_json

def build(production=False,window=False,gles=False):
 if window and not production:raise ValueError('Engineering window requires the actual production source')
 ex=RuntimeExperiment()
 source,spec=sdl_source(Path.home()/'Library/Application Support/SyncScan Manager')
 folder=ex.t.root/('build/sdl-gles' if gles else 'build/sdl-compat');folder.mkdir(exist_ok=True)
 # Read only the already verified source tree in the compiler sandbox.
 ex.t.profile.write_text(ex.t.profile.read_text().replace('(allow file-read* ', '(allow file-read* (subpath '+json.dumps(str(source))+') ',1))
 inc=folder/'include';shutil.copytree(source/'include',inc,dirs_exist_ok=True)
 shutil.copyfile(ROOT/'emulation/compat/sdl_config.h',inc/'SDL_config.h')
 if gles:
  config=(inc/'SDL_config.h').read_text().replace('#define SDL_VIDEO_RENDER_SW 1','#define SDL_VIDEO_RENDER_SW 1\n#define SDL_VIDEO_OPENGL_ES2 1\n#define SDL_VIDEO_RENDER_OGL_ES2 1');(inc/'SDL_config.h').write_text(config)
  mesa=Path.home()/'Library/Caches/SyncScanEngineering/software-graphics/sources/mesa-24.3.4/include'
  for name in ['EGL','GLES2','KHR']:shutil.copytree(mesa/name,inc/name,dirs_exist_ok=True)
 shutil.copytree(ROOT/'emulation/compat/include',inc,dirs_exist_ok=True)
 (inc/'stdlib.h').write_text('#include <stddef.h>\nvoid *malloc(size_t);void *calloc(size_t,size_t);void *realloc(void *,size_t);void free(void *);unsigned long long strtoull(const char *,char **,int);\n')
 (inc/'screen').mkdir(exist_ok=True)
 header='#include <stdint.h>\n'+(ROOT/'emulation/compat/services.h').read_text()
 header+='\n#define SCREEN_PROPERTY_BUFFERS SCREEN_PROPERTY_RENDER_BUFFERS\n'
 if gles:header+='\n#define SCREEN_USAGE_OPENGL_ES2 32\n#define SCREEN_FORMAT_RGB888 9991\n#define SCREEN_FORMAT_RGBX4444 9992\n#define SCREEN_FORMAT_RGBA5551 9993\n#define SCREEN_FORMAT_RGB565 9994\n' # Non-RGBX formats are refused by the real runtime.
 (inc/'screen/screen.h').write_text(header)
 # Existing upstream backend, narrow software-only adaptation. Preserve notice.
 backend=(source/'src/video/qnx/video.c').read_text()
 backend='/* ALTERED for SyncScan independent compatibility runtime; no EGL/GPU support. */\n'+backend
 backend=backend.replace('#include "../../SDL_internal.h"','#include "SDL_internal.h"').replace('#include "../SDL_sysvideo.h"','#include "video/SDL_sysvideo.h"')
 if gles:
  qnx_header=(source/'src/video/qnx/sdl_qnx.h').read_text().replace('#include "../SDL_sysvideo.h"','#include "video/SDL_sysvideo.h"');(folder/'sdl_qnx.h').write_text(qnx_header)
  gl=(source/'src/video/qnx/gl.c').read_text().replace('#include "../../SDL_internal.h"','#include "SDL_internal.h"');(folder/'qnx_gl.c').write_text('/* ALTERED include paths only for independent runtime build. */\n'+gl)
 else:backend=backend.replace('#include "sdl_qnx.h"','#include <screen/screen.h>\ntypedef struct {screen_window_t window;} window_impl_t;')
 if gles:backend=backend.replace('#include "sdl_qnx.h"','#include "sdl_qnx.h"\n#include "events/SDL_mouse_c.h"\n#include "events/SDL_events_c.h"')
 backend=backend.replace('#include <screen/screen.h>','#include <screen/screen.h>\n#include "events/SDL_mouse_c.h"\n#include "events/SDL_events_c.h"')
 begin=backend.index('    if (window->flags & SDL_WINDOW_OPENGL) {')
 end=backend.index('    // Set pixel format.',begin)
 if not gles:backend=backend[:begin]+'''    if (window->flags & SDL_WINDOW_OPENGL) {SDL_SetError("EGL is not implemented");goto fail;}
    format=SCREEN_FORMAT_RGBX8888;numbufs=1;
'''+backend[end:]
 backend=backend.replace('    screen_post_window(impl->window, buffer, numrects, (int *)rects, 0);\n    screen_flush_context(context, 0);\n    return 0;', '    if(screen_post_window(impl->window, buffer, numrects, (int *)rects, 0)<0)return SDL_SetError("Screen presentation failed");\n    return screen_flush_context(context,0);')
 backend=backend.replace('            handleKeyboardEvent(event);','            SDL_SetError("Keyboard input unsupported");')
 backend=backend.replace('        case SCREEN_EVENT_KEYBOARD:', '''        case SCREEN_EVENT_POINTER: {
            int position[2],buttons;static int previous;
            SDL_Window *window=_this->windows;
            if(!window || screen_get_event_property_iv(event,SCREEN_PROPERTY_POSITION,position)<0 || screen_get_event_property_iv(event,SCREEN_PROPERTY_BUTTONS,&buttons)<0)break;
            SDL_SendMouseMotion(window,0,0,position[0],position[1]);
            if((buttons&1)!=previous)SDL_SendMouseButton(window,0,(buttons&1)?SDL_PRESSED:SDL_RELEASED,SDL_BUTTON_LEFT);
            previous=buttons&1;break;
        }
        case SCREEN_EVENT_KEYBOARD:''')
 # Bounded internal acceptance workload, not synthetic touchscreen input.
 # This source is never installed in the consumer Simulator or physical radio.
 backend=backend.replace('static void pumpEvents(_THIS)\n{', 'static void pumpEvents(_THIS)\n{\n    if(SDL_GetTicks64()>'+('120000' if window else '8000')+')SDL_SendQuit();')
 backend=backend.replace('static SDL_VideoDevice *createDevice(int devindex)','static SDL_VideoDevice *createDevice(void)')
 begin=backend.index('    device->GL_LoadLibrary =');end=backend.index('    device->free =',begin)
 if not gles:backend=backend[:begin]+backend[end:]
 backend=backend.replace('static void videoQuit(_THIS)\n{\n}', 'static void videoQuit(_THIS)\n{\n screen_destroy_event(event);screen_destroy_context(context);event=0;context=0;\n}')
 backend=backend.replace('        window->driverdata = NULL;','        SDL_free(impl);window->driverdata = NULL;')
 (folder/'qnx_software.c').write_text(backend)
 shutil.copyfile(ROOT/'emulation/compat/sdl_platform.c',folder/'platform.c')
 shutil.copyfile(ROOT/'emulation/compat/sdl_probe.c',folder/'client.c')
 if gles:
  client=(folder/'client.c').read_text().replace('SDL_RENDERER_SOFTWARE','SDL_RENDERER_ACCELERATED').replace('SDL_CreateRenderer(w,-1,','SDL_CreateRenderer(w,0,').replace('SS_SDL_ACTUAL_SOFTWARE_RENDERER_PRESENTED','SS_SDL_ACTUAL_GLES_RENDERER_PRESENTED');(folder/'client.c').write_text(client)
 shutil.copyfile(ROOT/'emulation/compat/compiler_support.c',folder/'compiler_support.c')
 patterns=['src/*.c','src/atomic/*.c','src/audio/*.c','src/cpuinfo/*.c','src/events/*.c','src/file/*.c',
 'src/joystick/*.c','src/haptic/*.c','src/sensor/*.c','src/stdlib/*.c','src/libm/*.c',
 'src/render/*.c','src/render/software/*.c','src/thread/*.c','src/video/*.c','src/video/yuv2rgb/*.c',
 'src/thread/generic/SDL_syssem.c','src/thread/generic/SDL_syscond.c','src/thread/generic/SDL_systhread.c','src/thread/generic/SDL_systls.c',
 'src/loadso/dummy/*.c','src/filesystem/dummy/*.c','src/locale/*.c','src/locale/dummy/*.c','src/misc/*.c','src/misc/dummy/*.c','src/power/*.c']
 if gles:patterns+=['src/render/opengles2/*.c']
 files=sorted({p for pattern in patterns for p in source.glob(pattern) if p.name!='SDL_steam_virtual_gamepad.c'})+[folder/'qnx_software.c',folder/'platform.c']+([folder/'qnx_gl.c'] if gles else [])
 if gles:
  # Reuse upstream's existing VBO path (also used for WebGL), so cross-process
  # drawing transports checked offsets instead of dereferencing guest pointers.
  original=source/'src/render/opengles2/SDL_render_gles2.c'
  renderer=original.read_text().replace('#if defined(__EMSCRIPTEN__)','#if defined(__EMSCRIPTEN__) || defined(SS_GLES_WIRE_VBO)').replace('#include "../SDL_sysrender.h"','#include "render/SDL_sysrender.h"').replace('#include "../../video/SDL_blit.h"','#include "video/SDL_blit.h"')
  derived=folder/'SDL_render_gles2_wire.c';derived.write_text('/* ALTERED for bounded cross-process VBO transport; original notices retained. */\n'+renderer);files=[derived if p==original else p for p in files]

 flags=[*ex.flags,'-U__QNXNTO__','-DDYNAPI_NEEDS_DLOPEN=1','-DSYNCSCAN_INERT_LINK_ANALYSIS=1',
 '-I',inc,'-I',folder,'-I',source/'src','-I',source/'include','-ffunction-sections','-fdata-sections']
 # The copied SDL include/config precedes independent ISO declarations.
 flags[flags.index('-I'):flags.index('-I')]=['-I',inc]
 if gles:flags+=['-DSS_GLES_WIRE_VBO','-I',source/'src/render/opengles2']
 objects=[]
 for i,p in enumerate(files):
  obj=folder/('sdl-'+str(i)+'.o');objects.append(obj)
  stamp=folder/('sdl-'+str(i)+'.json');identity={'source':str(p),'sha256':digest_file(p),'config':digest_file(inc/'SDL_config.h'),'service_header':digest_file(inc/'screen/screen.h'),'flags':[str(f) for f in flags]}
  if not obj.exists() or not stamp.exists() or json.loads(stamp.read_text())!=identity:
   ex.t.command([*flags,'-c',p,'-o',obj],folder,'sdl-compile-'+str(i),seconds=30);atomic_json(stamp,identity)
 ar=Path(ex.cc).with_name('arm-fmods-nto-qnx6.5.0eabi-ar');lib=folder/'libSDL2-compat.a'
 if lib.exists():lib.unlink()
 ex.t.command([ar,'rcs',lib,*objects],folder,'sdl-archive',seconds=30)
 # Normal independent CRT and retained libraries as linker symbol views only.
 for name in ('S','c'):shutil.copyfile(ROOT/('platforms/qnx/startup.'+name),ex.folder/('process.'+name))
 (folder/'clock-import.S').write_text('.text\n.global ss_compat_milliseconds\n.type ss_compat_milliseconds,%function\nss_compat_milliseconds:\n udf #0\n.size ss_compat_milliseconds,.-ss_compat_milliseconds\n')
 if gles:
  from qualify_compat_egl import APIS
  with (folder/'clock-import.S').open('a') as handle:handle.write(''.join('.global '+name+'\n.type '+name+',%function\n'+name+':\n udf #0\n.size '+name+',.-'+name+'\n' for name in APIS if name!='ss_compat_milliseconds'))
 imports=folder/'libsyncscan-compat.so.1'
 ex.t.command([*flags,'-shared','-Wl,-soname,libsyncscan-compat.so.1',folder/'clock-import.S','-o',imports],folder,'sdl-service-import-view',seconds=30)
 program=folder/('syncscan-graphics-window.elf' if window else 'syncscan-graphics.elf' if production else 'sdl-client.elf')
 inputs=[folder/'client.c']
 if production:
  from build_products import CORE
  from generate_catalog import generate
  catalog=generate(folder/'catalog.c')
  shutil.copyfile(ROOT/'emulation/compat/unavailable_fs.c',folder/'unavailable_fs.c')
  flags+=([ '-DSS_NATIVE_GLES2' ] if gles else [])+['-DSYNCSCAN_COMPAT_RUNTIME=1','-I',ROOT/'core/include','-I',ROOT/'platforms/simulation','-I',ROOT/'platforms/native']
  # Preserve real native frontend and engine source; keep default physical
  # capabilities unknown and writes locked. No --simulate flag or fake profile.
  inputs=[ROOT/p for p in CORE+['platforms/native/journal.c','apps/syncscan/native/main.c']]+[catalog,folder/'unavailable_fs.c']
  reads=' '.join('(subpath '+json.dumps(str(ROOT/p))+')' for p in ('core','platforms','apps/syncscan'))
  ex.t.profile.write_text(ex.t.profile.read_text().replace('(allow file-read* ', '(allow file-read* '+reads+' ',1))
 ex.t.command([*flags,'-DSYNCSCAN_QNX_STARTUP_RESEARCH=1',ex.folder/'process.S',ex.folder/'process.c',*inputs,folder/'compiler_support.c',lib,
               imports,ex.screen_link_view(),ex.link_folder/'libc-link-view.so.3',
               '-Wl,--gc-sections','-Wl,-e,_start','-Wl,--no-undefined','-o',program],folder,'sdl-client-link',seconds=30)
 report={'kind':'SDL-independent-compatibility-build','source':spec,'binary_sha256':digest_file(program),
 'bytes':program.stat().st_size,'QNX':False,'factory':False,'original_source_unchanged':True,
 'production_source':production,'GLES_renderer':gles,'simulated_vehicle':False,'physical_operations':False,'internal_interactive_window':window,
 'source_sha256':{str(p.relative_to(ROOT)):digest_file(p) for p in
 [*sorted((ROOT/'emulation/compat/include').rglob('*')),
 *[ROOT/'emulation/compat'/p for p in ['services.h','sdl_config.h','sdl_platform.c','compiler_support.c','unavailable_fs.c' if production else 'sdl_probe.c']],
 ROOT/'platforms/qnx/startup.S',ROOT/'platforms/qnx/startup.c',ROOT/'tools/build_compat_sdl.py',ROOT/'tools/generate_catalog.py',ROOT/'data/application.json',ROOT/'data/knowledge.json',*([ROOT/p for p in CORE+['platforms/native/journal.c','apps/syncscan/native/main.c']] if production else [])] if p.is_file()},
 'derived_upstream_backend_sha256':digest_file(folder/'qnx_software.c'),
 'derived_GLES_renderer_sha256':digest_file(folder/'SDL_render_gles2_wire.c') if gles else None,
 'QNX_GL_backend_sha256':digest_file(folder/'qnx_gl.c') if gles else None}
 atomic_json(folder/('production-window-build.json' if window else 'production-build.json' if production else 'build.json'),report);return report
if __name__=='__main__':
 parser=argparse.ArgumentParser();parser.add_argument('--production',action='store_true');parser.add_argument('--window',action='store_true');parser.add_argument('--gles',action='store_true');args=parser.parse_args()
 print(json.dumps(build(args.production,args.window,args.gles),indent=2))
