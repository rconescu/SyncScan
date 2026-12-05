#!/usr/bin/env python3
"""Exact reviewed original QtGui+QtCore component APIs. Not Ford HMI startup."""
import json,shutil,struct,sys,time
from pathlib import Path
from qualify_retained_qt import prepare as core_prepare,runtime
from syncscan.integrity import atomic_json
from syncscan.package import ROOT
from syncscan.packages import digest_file
SHA="80be64ebe279b36b4890db5962503144683ec3d0a431af0cc7d7608df3facb14"
def prepare():
 ex,core,original_core,core_review=core_prepare();review=json.loads((ROOT/'data/qtgui-component-review.json').read_text())
 for name,row in review['upstream_review'].items():
  path=Path.home()/'Library/Caches/SyncScanEngineering/qt-cpu-review'/name
  if path.is_symlink() or digest_file(path)!=row['sha256']:raise ValueError('Reviewed QtGui source changed')
 root=Path.home()/'Library/Caches/SyncScanEngineering/ifs-tools';image=json.loads((root/'nested-analysis.json').read_text())['images']['fordhmi/fordhmi.ifs'];row=next(e for e in image['entries'] if e.get('sha256')==SHA);original=root/'build/images'/('objects-'+image['source_sha256'][:16])/row['elf']
 if original.is_symlink() or review['sha256']!=SHA or digest_file(original)!=SHA:raise ValueError('Original QtGui identity changed')
 target=ex.folder/'reviewed-qtgui.elf';shutil.copyfile(original,target);target.chmod(0o600);ex.owned[target]=SHA
 return ex,core,target,original,review

def execute(ex,core,gui,rt,label,expected=0,plugin=None,wrapper=None,rtc=False):
 if ex.owned.get(core)!=digest_file(core) or ex.owned.get(gui)!=digest_file(gui):raise ValueError('Reviewed component changed')
 table=ex.folder/'reviewed-Qt-component-table.bin';rows=[struct.pack('<4I64s',0x88000000,gui.stat().st_size,0xc00000,0,b'libQt5Gui.so.5')]
 if plugin:
  if ex.owned.get(plugin)!=digest_file(plugin):raise ValueError('Reviewed original Qt plugin changed')
  rows.append(struct.pack('<4I64s',0x88800000,plugin.stat().st_size,0x1800000,0,b'libqqnx.so'))
 table.write_bytes(struct.pack('<4I',0x31504d53,1,len(rows),16+80*len(rows))+b''.join(rows))
 args=[wrapper if wrapper else ex.qemu,'-M','syncscan-omap5-components','-m','256M','-smp','1','-accel','tcg,thread=single','-nodefaults','-nic','none','-display','none','-monitor','none','-serial','stdio','-d','int,unimp,guest_errors','-semihosting-config','enable=on,target=native','-device','loader,file='+str(rt)+',cpu-num=0','-device','loader,file='+str(core)+',addr=0x82000000,force-raw=on','-device','loader,addr=0x81fff000,data='+str(core.stat().st_size)+',data-len=4','-device','loader,file='+str(table)+',addr=0x81fff200,force-raw=on','-device','loader,file='+str(gui)+',addr=0x88000000,force-raw=on']
 if plugin:args+=['-device','loader,file='+str(plugin)+',addr=0x88800000,force-raw=on']
 if rtc:
  now=time.time_ns();seed=ex.folder/(label+'-rtc.bin');seed.write_bytes(struct.pack('<4I',0x31544352,1,now//1_000_000_000,(now//1000)%1_000_000));args+=['-device','loader,file='+str(seed)+',addr=0x81fff400,force-raw=on']
 return ex.t.command(args,ex.folder,label,seconds=20,expected=expected)

def reviewed_plugin(ex):
 review=json.loads((ROOT/'data/qt-qnx-plugin-review.json').read_text());base=Path.home()/'Library/Caches/SyncScanEngineering/qt-cpu-review'
 for name,row in review['upstream_review'].items():
  if (base/name).is_symlink() or digest_file(base/name)!=row['sha256']:raise ValueError('QNX plugin source/license review changed')
 root=Path.home()/'Library/Caches/SyncScanEngineering/ifs-tools';im=json.loads((root/'nested-analysis.json').read_text())['images']['fordhmi/fordhmi.ifs'];row=next(e for e in im['entries'] if e.get('sha256')==review['sha256']);original=root/'build/images'/('objects-'+im['source_sha256'][:16])/row['elf']
 if original.is_symlink() or digest_file(original)!=review['sha256']:raise ValueError('Original plugin identity changed')
 target=ex.folder/'reviewed-qt-qnx-plugin.elf';shutil.copyfile(original,target);target.chmod(0o600);ex.owned[target]=review['sha256'];return target

def reviewed_graphics(ex):
 from syncscan.qnx_toolchain import Toolchain
 g=Toolchain(Path.home()/'Library/Caches/SyncScanEngineering/software-graphics');r=json.loads((ex.t.root/'EGL-threads-qualification.json').read_text());wrapper=g.root/'build/bridge/syncscan-graphics-bridge'
 if digest_file(wrapper)!=r['wrapper_sha256']:raise ValueError('Last qualified actual Mesa wrapper changed; rebuild through existing EGL qualifier')
 if any(digest_file(ROOT/p)!=h for p,h in r['source_sha256'].items() if p.startswith('emulation/graphics/') or p=='tools/syncscan/gles_transport.py'):raise ValueError('Actual Mesa source identity changed')
 deps=json.loads((g.root/'build-receipt.json').read_text());egl=json.loads((g.root/'EGL-threaded-build.json').read_text())
 if any(digest_file(g.root/p)!=h for p,h in deps['libraries'].items()) or digest_file(g.root/'build/egl-core/libSyncScanEGL-threaded.dylib')!=egl['library_sha256']:raise ValueError('Reviewed Mesa dependencies changed')
 # Explicit read scope for these already qualified owned graphics resources.
 # No physical/private vehicle path is granted and no policy rejection retried.
 ex.t.profile.write_text(ex.t.profile.read_text().replace('(allow file-read* ','(allow file-read* (subpath '+json.dumps(str(g.root))+') ',1))
 ex.t.profile.write_text(ex.t.profile.read_text().replace('(subpath "/dev")','(literal "/dev/null") (literal "/dev/random") (literal "/dev/urandom") (subpath "/dev/fd")'))
 ex.t.env.update(GALLIUM_DRIVER='softpipe',MESA_SHADER_CACHE_DISABLE='true',MESA_GLTHREAD='false',ASAN_OPTIONS='detect_leaks=0:abort_on_error=1:halt_on_error=1',UBSAN_OPTIONS='halt_on_error=1:print_stacktrace=0')
 return wrapper

def qualify(initialize=False,application=False,qnx_plugin=False,graphics=False,attempt=False,window=False,paint=False,updates=False):
 if updates and not paint:raise ValueError('Original update profile requires actual Qt paint profile')
 if paint and not window:raise ValueError('Original backing store requires original window profile')
 if window and not (application and qnx_plugin and graphics):raise ValueError('Original QWindow requires reviewed GUI/plugin/graphics profile')
 ex,core,gui,original,review=prepare();before_rt=runtime(ex,True,True,True,True,True,True,False)
 control_path=ex.t.root/'QtGui-no-initialization-control.json';identity={'runtime_sha256':digest_file(before_rt),'QtCore_sha256':digest_file(core),'QtGui_sha256':digest_file(gui)}
 saved=json.loads(control_path.read_text()) if control_path.exists() else {}
 if all(saved.get(k)==v for k,v in identity.items()):before=saved['output']
 else:
  before=execute(ex,core,gui,before_rt,'original-QtGui-before-global-init',91)
  atomic_json(control_path,{**identity,'exit_status':91,'output':before})
 if 'SS_ORIGINAL_QTGUI_IMAGE_CONSTRUCTOR_ENTER' not in before or 'pc=00CD11B8' not in before or 'dfar=00000008' not in before:raise ValueError('Original primaryScreen initialization fault changed')
 plugin=reviewed_plugin(ex) if qnx_plugin else None
 rt=runtime(ex,True,True,True,True,True,True,initialize,application,qnx_plugin,graphics,window,paint,updates)
 wrapper=reviewed_graphics(ex) if graphics else None
 if attempt:
  if not application or not qnx_plugin:raise ValueError('Focused attempt requires reviewed actual Qt QNX GUI profile')
  output=execute(ex,core,gui,rt,'original-QtGui-focused-attempt',80,plugin,wrapper,rtc=window)
  if 'SS_ORIGINAL_QT_QNX_STATIC_PLUGIN_REGISTER_RETURN' not in output or 'SS_COMPAT_REJECT:' not in output or (wrapper and 'SS_HOST_GL_BRIDGE_REAPED' not in output):raise ValueError('Expected actual original Qt failure/owned cleanup absent')
  report={'kind':'actual-original-Qt-QNX-platform-first-failure','QtCore_sha256':digest_file(core),'QtGui_sha256':SHA,'Qt_QNX_plugin_sha256':digest_file(plugin),'runtime_sha256':digest_file(rt),'host_bridge_sha256':digest_file(wrapper) if wrapper else None,'exit_status':80,'output':output,'QNX':False,'factory_HMI':False,'GUI_application_constructor_returned':'SS_ORIGINAL_QGUIAPPLICATION_CONSTRUCTOR_RETURN' in output,'GUI_application_shutdown':False,'source_sha256':{str(p.relative_to(ROOT)):digest_file(p) for p in [*sorted((ROOT/'emulation/compat').glob('*.c')),*sorted((ROOT/'emulation/compat').glob('*.h')),ROOT/'emulation/compat/start.S',ROOT/'emulation/compat/threads.S',ROOT/'emulation/compat/runtime.ld',ROOT/'tools/qualify_retained_qt.py',ROOT/'data/qt-qnx-plugin-review.json',Path(__file__)]}}
  atomic_json(ex.t.root/'Qt-QNX-platform-last-attempt.json',report);return report
 outputs=[execute(ex,core,gui,rt,'original-QtGui-'+str(i),plugin=plugin,wrapper=wrapper,rtc=window) for i in range(3)]
 if not all('SS_ORIGINAL_QTGUI_800X480_SOFTWARE_IMAGE_FILL_PIXEL_READ_RECLAIM_PASS' in s for s in outputs):raise ValueError('Actual QtGui pixels absent')
 if application:
  if not all("SS_ORIGINAL_QGUIAPPLICATION_CONSTRUCT_DESTROY_PASS" in s for s in outputs):raise ValueError("Original QGuiApplication initialization absent")
 if updates and not all('SS_ORIGINAL_QT_THREE_DIRTY_REGION_UPDATES_ACTUAL_SCANOUT_PRESERVATION_PASS' in s for s in outputs):raise ValueError('Actual original Qt update pixels absent')
 if paint and not all('SS_ORIGINAL_QT_QPAINTER_BACKING_STORE_800X480_ACTUAL_SCANOUT_PIXELS_PASS' in s for s in outputs):raise ValueError('Actual original Qt backing-store scanout pixels absent')
 if window and not all('SS_ORIGINAL_QWINDOW_CONSTRUCT_SHOW_DESTROY_PASS' in s for s in outputs):raise ValueError('Actual original QWindow lifecycle absent')
 if initialize:
  for output in outputs:
   sequence=['SS_ORIGINAL_QT_MODULE_INIT_RETURN:libQt5Core.so.5','SS_ORIGINAL_QT_MODULE_INIT_RETURN:libQt5Gui.so.5','SS_ORIGINAL_QTGUI_800X480_SOFTWARE_IMAGE_FILL_PIXEL_READ_RECLAIM_PASS','SS_ORIGINAL_QT_MODULE_FINI_RETURN:libQt5Gui.so.5','SS_ORIGINAL_QT_MODULE_FINI_RETURN:libQt5Core.so.5','SS_COMPAT_PROCESS_EXIT']
   positions=[output.index(s) for s in sequence]
   if positions!=sorted(positions):raise ValueError('Original Qt module lifecycle ordering absent')
 if digest_file(original)!=SHA:raise ValueError('Original QtGui changed')
 report={'kind':'actual-original-QtGui-QtCore-ARM-software-image-execution','first_actual_failure_without_module_initialization':before,'QtGui_sha256':SHA,'QtCore_sha256':digest_file(core),'QtGui_bytes':gui.stat().st_size,'outputs':outputs,'runtime_sha256':digest_file(rt),'original_Qt_instructions':True,'GUI_application_lifecycle':application,'original_QNX_QPA_lifecycle':qnx_plugin and application,'original_QWindow_lifecycle':window,'original_Qt_dirty_region_updates':updates,'native_window_rendering':paint,'original_module_constructors':initialize,'pixel_source':('Original Qt painter/backing store/QNX QPA -> independently implemented Screen buffer/compositor -> actual OMAP-addressed scanout' if paint else 'Actual original QImage constructor/fill/pixel code, not factory Ford HMI'),'factory_HMI':False,'QNX':False,'displayed_in_consumer_Simulator':False,'actual_QNX_Qt_plugin':digest_file(plugin) if plugin else None,'actual_Mesa_host_bridge':digest_file(wrapper) if wrapper else None,'omitted_not_loaded_dependencies':review['unmapped_dependency_names'],'source_sha256':{str(p.relative_to(ROOT)):digest_file(p) for p in [ROOT/'emulation/compat'/name for name in ['runtime.c','start.S','runtime.ld','modules.c','services.c','services.h','pthread_keys.c','qtcore_api.c','qtgui_api.c','cxx.c','cxx_allocate.c','process_identity.c','environment.c','c_locale.c','component_string.c','charset_lookup.c','native_pipe_flags.c','pipes.c','pipes_api.h','threads.c','threads.S','once.c','mutex.c','condition.c','thread_attributes.c','cancel_state.c','thread_names.c','reference_rtc.c','component_prng.c']]+[ROOT/'tools/qualify_retained_qt.py',ROOT/'tools/analyze_qt_license.py',ROOT/'data/qtcore-component-review.json',ROOT/'data/qtgui-component-review.json',ROOT/'data/qt-qnx-plugin-review.json',Path(__file__)]}}
 atomic_json(ex.t.root/'original-QtGui-qualification.json',report);return report
if __name__=='__main__':print(json.dumps(qualify("--initialize" in sys.argv,"--application" in sys.argv,"--qnx-plugin" in sys.argv,"--graphics" in sys.argv,"--attempt" in sys.argv,"--window" in sys.argv,"--paint" in sys.argv,"--updates" in sys.argv),indent=2))
