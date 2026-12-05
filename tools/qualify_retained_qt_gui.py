#!/usr/bin/env python3
"""Exact reviewed original QtGui+QtCore component APIs. Not Ford HMI startup."""
import json,shutil,struct,sys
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

def execute(ex,core,gui,rt,label,expected=0):
 if ex.owned.get(core)!=digest_file(core) or ex.owned.get(gui)!=digest_file(gui):raise ValueError('Reviewed component changed')
 table=ex.folder/'reviewed-Qt-component-table.bin';table.write_bytes(struct.pack('<4I',0x31504d53,1,1,96)+struct.pack('<4I64s',0x88000000,gui.stat().st_size,0xc00000,0,b'libQt5Gui.so.5'))
 args=[ex.qemu,'-M','syncscan-omap5-components','-m','256M','-smp','1','-accel','tcg,thread=single','-nodefaults','-nic','none','-display','none','-monitor','none','-serial','stdio','-d','int,unimp,guest_errors','-semihosting-config','enable=on,target=native','-device','loader,file='+str(rt)+',cpu-num=0','-device','loader,file='+str(core)+',addr=0x82000000,force-raw=on','-device','loader,addr=0x81fff000,data='+str(core.stat().st_size)+',data-len=4','-device','loader,file='+str(table)+',addr=0x81fff200,force-raw=on','-device','loader,file='+str(gui)+',addr=0x88000000,force-raw=on']
 return ex.t.command(args,ex.folder,label,seconds=20,expected=expected)

def qualify(initialize=False,application=False):
 ex,core,gui,original,review=prepare();before=execute(ex,core,gui,runtime(ex,True,True,True,True,True,True,False),'original-QtGui-before-global-init',91)
 if 'SS_ORIGINAL_QTGUI_IMAGE_CONSTRUCTOR_ENTER' not in before or 'pc=00CD11B8' not in before or 'dfar=00000008' not in before:raise ValueError('Original primaryScreen initialization fault changed')
 rt=runtime(ex,True,True,True,True,True,True,initialize,application)
 outputs=[execute(ex,core,gui,rt,'original-QtGui-'+str(i)) for i in range(3)]
 if not all('SS_ORIGINAL_QTGUI_800X480_SOFTWARE_IMAGE_FILL_PIXEL_READ_RECLAIM_PASS' in s for s in outputs):raise ValueError('Actual QtGui pixels absent')
 if application:
  if not all("SS_ORIGINAL_QGUIAPPLICATION_CONSTRUCT_DESTROY_PASS" in s for s in outputs):raise ValueError("Original QGuiApplication initialization absent")
 if initialize:
  for output in outputs:
   sequence=['SS_ORIGINAL_QT_MODULE_INIT_RETURN:libQt5Core.so.5','SS_ORIGINAL_QT_MODULE_INIT_RETURN:libQt5Gui.so.5','SS_ORIGINAL_QTGUI_800X480_SOFTWARE_IMAGE_FILL_PIXEL_READ_RECLAIM_PASS','SS_ORIGINAL_QT_MODULE_FINI_RETURN:libQt5Gui.so.5','SS_ORIGINAL_QT_MODULE_FINI_RETURN:libQt5Core.so.5','SS_COMPAT_PROCESS_EXIT']
   positions=[output.index(s) for s in sequence]
   if positions!=sorted(positions):raise ValueError('Original Qt module lifecycle ordering absent')
 if digest_file(original)!=SHA:raise ValueError('Original QtGui changed')
 report={'kind':'actual-original-QtGui-QtCore-ARM-software-image-execution','first_actual_failure_without_module_initialization':before,'QtGui_sha256':SHA,'QtCore_sha256':digest_file(core),'QtGui_bytes':gui.stat().st_size,'outputs':outputs,'runtime_sha256':digest_file(rt),'original_Qt_instructions':True,'original_module_constructors':initialize,'pixel_source':'Actual original QImage constructor/fill/pixel code, not factory Ford HMI','factory_HMI':False,'QNX':False,'displayed_in_consumer_Simulator':False,'omitted_not_loaded_dependencies':review['unmapped_dependency_names'],'source_sha256':{str(p.relative_to(ROOT)):digest_file(p) for p in [ROOT/'emulation/compat'/name for name in ['runtime.c','start.S','runtime.ld','modules.c','services.c','services.h','pthread_keys.c','qtcore_api.c','qtgui_api.c','cxx.c','cxx_allocate.c','process_identity.c','environment.c','c_locale.c','component_string.c','charset_lookup.c','native_pipe_flags.c','pipes.c','pipes_api.h','threads.c','threads.S','once.c','mutex.c','condition.c']]+[ROOT/'tools/qualify_retained_qt.py',ROOT/'tools/analyze_qt_license.py',ROOT/'data/qtcore-component-review.json',ROOT/'data/qtgui-component-review.json',Path(__file__)]}}
 atomic_json(ex.t.root/'original-QtGui-qualification.json',report);return report
if __name__=='__main__':print(json.dumps(qualify("--initialize" in sys.argv,"--application" in sys.argv),indent=2))
