#!/usr/bin/env python3
"""Exact reviewed OpenSource-build QtCore APIs in isolated ARM execution.
Original module constructors, proprietary libc and Ford HMI startup remain excluded.
"""
import json,shutil,sys
from pathlib import Path
from analyze_qt_license import analyze,retained,SHA
from qualify_runtime_services import RuntimeExperiment
from syncscan.elf_dynamic import dynamic_view,observed_relocations
from syncscan.integrity import atomic_json
from syncscan.package import ROOT
from syncscan.packages import digest_file

def prepare():
    ex=RuntimeExperiment();review=json.loads((ROOT/'data/qtcore-component-review.json').read_text())
    observed=analyze()
    if observed!=review['observed_license_build']:raise ValueError('Exact QtCore compiled license evidence changed')
    for filename,row in review['upstream_review'].items():
        path=Path.home()/'Library/Caches/SyncScanEngineering/qt-cpu-review'/filename
        if path.is_symlink() or digest_file(path)!=row['sha256']:raise ValueError('Reviewed Qt source/license changed')
    source=retained();binary=ex.folder/'reviewed-qtcore.elf';shutil.copyfile(source,binary);binary.chmod(0o600);ex.owned[binary]=SHA
    return ex,binary,source,review

def runtime(ex,enabled,strings=False,application=False,events=False,timer=False,gui=False,initialize=False,gui_application=False,qnx_plugin=False,graphics=False,window=False,paint=False,updates=False,usb_input=False,event_window=False,gl=False,rtti=False,gl_painter=False,client_arrays=False,client_edge=0,latch_test=False,qml=False,streams=False,maps=False,timezone=False,nan=False,javascript=False,strtod=False,math=False,math_edge=False,quick=False,quick_scene=False,quick_qml=False,quick_clip=False,quick_wide=False):
    rt=ex.folder/('qtcore-api-runtime.elf' if enabled else 'qtcore-before-runtime.elf')
    if client_arrays:shutil.copyfile(ROOT/"emulation/compat/gles_client_arrays.c",ex.folder/"gles_client_arrays.c")
    if client_edge:
        if not client_arrays or client_edge not in (1,2,3,4,5):raise ValueError("Unknown/unavailable client-array edge")
        shutil.copyfile(ROOT/"emulation/compat/gles_client_edges.c",ex.folder/"gles_client_edges.c")
    if gl:
        for n in ["qtgl_api.c","pps_client_lifetime.c"]:shutil.copyfile(ROOT/"emulation/compat"/n,ex.folder/n)
    if quick_qml:
        for name in ["qtquick_qml.c","native_case.c"]:shutil.copyfile(ROOT/"emulation/compat"/name,ex.folder/name)
    if quick_scene:shutil.copyfile(ROOT/"emulation/compat/native_console.c",ex.folder/"native_console.c")
    if quick:shutil.copyfile(ROOT/"emulation/compat/qtquick_api.c",ex.folder/"qtquick_api.c")
    if math:shutil.copyfile(ROOT/"emulation/compat/math_provider.c",ex.folder/"math_provider.c")
    if strtod:shutil.copyfile(ROOT/"emulation/compat/number_provider.c",ex.folder/"number_provider.c")
    if javascript:shutil.copyfile(ROOT/"emulation/compat/qtqml_javascript.c",ex.folder/"qtqml_javascript.c")
    if nan:shutil.copyfile(ROOT/"emulation/compat/native_nan.c",ex.folder/"native_nan.c")
    if timezone:
        for name in ["timezone.c","timezone_provider.c"]:shutil.copyfile(ROOT/"emulation/compat"/name,ex.folder/name)
    if maps:shutil.copyfile(ROOT/"emulation/compat/memory_maps.c",ex.folder/"memory_maps.c")
    if qml:shutil.copyfile(ROOT/"emulation/compat/qtqml_api.c",ex.folder/"qtqml_api.c")
    if enabled:shutil.copyfile(ROOT/'emulation/compat/qtcore_api.c',ex.folder/'qtcore_api.c')
    if window or qml:
        for name in ["reference_rtc.c","component_prng.c"]:shutil.copyfile(ROOT/"emulation/compat"/name,ex.folder/name)
    if gui:
        for name in ["modules.c","qtgui_api.c"]:shutil.copyfile(ROOT/"emulation/compat"/name,ex.folder/name)
    if qnx_plugin:
        for name in ["thread_attributes.c","cancel_state.c","thread_names.c"]:shutil.copyfile(ROOT/"emulation/compat"/name,ex.folder/name)
    if graphics:
        from syncscan.gles_transport import generate
        generate(ex.folder)
        for name in ['graphics.c','graphics_api.h','egl.c','gles.c']:shutil.copyfile(ROOT/'emulation/compat'/name,ex.folder/name)
        shutil.copyfile(ROOT/'emulation/graphics/bridge_protocol.h',ex.folder/'bridge_protocol.h')
        mesa=Path.home()/'Library/Caches/SyncScanEngineering/software-graphics/sources/mesa-24.3.4/include';inc=ex.folder/'egl-include';inc.mkdir(exist_ok=True)
        for name in ['EGL','GLES2','KHR']:shutil.copytree(mesa/name,inc/name,dirs_exist_ok=True)
        iso=ex.folder/'runtime-iso-include';iso.mkdir(exist_ok=True);(iso/'stdint.h').write_text('/* Compiler ISO integer types only, not QNX SDK. */\n#include <stdint-gcc.h>\n')
        ex.flags[1:1]=['-I',iso,'-I',inc]
    if application:shutil.copyfile(ROOT/'emulation/compat/cxx_allocate.c',ex.folder/'cxx_allocate.c')
    if application:shutil.copyfile(ROOT/'emulation/compat/process_identity.c',ex.folder/'process_identity.c')
    if application:
        for name in ['threads.c','threads.S','once.c','mutex.c','condition.c','c_locale.c','component_string.c','charset_lookup.c','environment.c','pipes.c','pipes_api.h','native_pipe_flags.c']:shutil.copyfile(ROOT/'emulation/compat'/name,ex.folder/name)
    objects=[];extra_sources=[];linker='runtime.ld'
    if rtti:
        from build_gnu_rtti import build
        objects,ex.rtti_provenance=build(ex)
        shutil.copyfile(ROOT/'emulation/compat/gnu_rtti_binding.c',ex.folder/'gnu_rtti_binding.c')
    if usb_input:
        from build_compat_usb import build as usb_build
        shutil.copyfile(ROOT/'emulation/compat/pps_client_lifetime.c',ex.folder/'pps_client_lifetime.c')
        objects=usb_build(ex);extra_sources=['qt-input-components.S'];linker='qt-input-runtime.ld'
        if not all((ex.folder/p).is_file() for p in [*extra_sources,linker]):raise ValueError('Reviewed Qt input bootstrap was not prepared')
    ex.t.command([*ex.flags,'-static','-Wl,--build-id=none','-Wl,-T,'+linker,'start.S','runtime.c',*extra_sources,*objects,*(['threads.S'] if application else []),'-DSS_COMPAT_SERVICES','-DSS_COMPAT_LARGE_LOADER',*(['-DSS_COMPAT_QTCORE_API'] if enabled else []),*(['-DSS_COMPAT_QTGL_API','-DSS_COMPAT_PPS_CLIENT_LIFETIME'] if gl else []),*(['-DSS_COMPAT_GNU_RTTI'] if rtti else []),*(['-DSS_COMPAT_QTGL_PAINTER'] if gl_painter else []),*(['-DSS_COMPAT_GLES_CLIENT_ARRAYS'] if client_arrays else []),*(['-DSS_QTGL_CLIENT_EDGE='+str(client_edge)] if client_edge else []),*(['-DSS_COMPAT_SCANOUT_LATCH_TEST'] if latch_test else []),*(['-DSS_COMPAT_QML_API','-DSS_COMPAT_REFERENCE_RTC'] if qml else []),*(['-DSS_COMPAT_GNU_STREAMS'] if streams else []),*(['-DSS_COMPAT_ANON_MAPS'] if maps else []),*(['-DSS_COMPAT_NATIVE_TIMEZONE'] if timezone else []),*(['-DSS_COMPAT_IEEE_NAN'] if nan else []),*(['-DSS_COMPAT_QML_JAVASCRIPT','-DSS_COMPAT_GNU_DIVMOD'] if javascript else []),*(['-DSS_COMPAT_NATIVE_STRTOD'] if strtod else []),*(['-DSS_COMPAT_NATIVE_MATH'] if math else []),*(['-DSS_QML_MATH_POINTER_EDGE'] if math_edge else []),*(['-DSS_COMPAT_QTQUICK_API','-DSS_COMPAT_RELOCATION_CACHE'] if quick else []),*(['-DSS_COMPAT_QUICK_SCENE','-DSS_COMPAT_NATIVE_CONSOLE'] if quick_scene else []),*(['-DSS_COMPAT_QUICK_QML','-DSS_COMPAT_NATIVE_CASE_TABLE'] if quick_qml else []),*(['-DSS_COMPAT_QUICK_CLIP'] if quick_clip else []),*(['-DSS_COMPAT_QUICK_WIDE_CLIP'] if quick_wide else []),*(['-DSS_COMPAT_QTCORE_STRINGS'] if strings else []),*(['-DSS_COMPAT_QTCORE_APPLICATION','-DSS_COMPAT_CXX','-DSS_COMPAT_CXX_ALLOC','-DSS_COMPAT_PROCESS_IDENTITY','-DSS_COMPAT_C_LOCALE','-DSS_COMPAT_PROCESS_ENV','-DSS_COMPAT_THREADS','-DSS_COMPAT_THREAD_CXX','-DSS_COMPAT_THREAD_ONCE','-DSS_COMPAT_THREAD_MUTEX','-DSS_COMPAT_THREAD_COND','-DSS_COMPAT_PIPES'] if application else []),*(['-DSS_COMPAT_QTCORE_EVENTS'] if events else []),*(['-DSS_COMPAT_QTCORE_TIMER'] if timer else []),*(['-DSS_COMPAT_QTGUI_API','-DSS_COMPAT_MULTI','-DSS_COMPAT_MODULE_TABLE'] if gui else []),*(['-DSS_COMPAT_QT_MODULE_INIT'] if initialize else []),*(['-DSS_COMPAT_QTGUI_APPLICATION'] if gui_application else []),*(['-DSS_COMPAT_QT_QNX_PLUGIN','-DSS_COMPAT_THREAD_ATTR','-DSS_COMPAT_SCREEN_DISPLAY','-DSS_COMPAT_STACK_AVAIL','-DSS_COMPAT_SCREEN_USER_EVENTS','-DSS_COMPAT_THREAD_EVENTS','-DSS_COMPAT_CANCEL_STATE','-DSS_COMPAT_THREAD_NATIVE_TLS','-DSS_COMPAT_THREAD_NAMES'] if qnx_plugin else []),*(['-DSS_COMPAT_USB','-DSS_COMPAT_THREAD_SLEEP','-DSS_COMPAT_EMBEDDED_PROGRAM','-DSS_COMPAT_EMBEDDED_QT_COMPONENTS','-DSS_COMPAT_DISPLAY_HALT','-DSS_COMPAT_QTGUI_INPUT','-DSS_COMPAT_PPS_CLIENT_LIFETIME'] if usb_input else []),*(['-DSS_COMPAT_SCREEN_EVENT_WINDOW'] if event_window else []),*(['-DSS_COMPAT_QTGUI_UPDATES','-DSS_COMPAT_SCREEN_BLIT'] if updates else []),*(['-DSS_COMPAT_QTGUI_PAINT','-DSS_COMPAT_SCREEN_NATIVE_DIRTY','-DSS_COMPAT_WINDOW_RGBA','-DSS_COMPAT_GNU_DIVMOD','-DSS_COMPAT_WINDOW_BUFFER_INFO','-DSS_COMPAT_WINDOW_TRANSPARENCY','-DSS_COMPAT_SCREEN_FILL'] if paint else []),*(['-DSS_COMPAT_QTGUI_WINDOW','-DSS_COMPAT_REFERENCE_RTC','-DSS_COMPAT_WINDOW_GROUP','-DSS_COMPAT_WINDOW_PRESENT'] if window else []),*(['-DSS_COMPAT_GRAPHICS','-DSS_COMPAT_EGL','-DSS_COMPAT_GLES','-DSS_COMPAT_THREAD_GRAPHICS'] if graphics else []),'-o',rt],ex.folder,'qtcore-runtime-'+str(enabled),seconds=30);return rt

def before():
    ex,binary,source,review=prepare();out=ex.execute(binary,runtime(ex,False),80,'qtcore-first-refusal')
    if 'SS_COMPAT_REJECT:' not in out:raise ValueError('Original component first refusal absent')
    reloc=observed_relocations(binary.read_bytes());view=dynamic_view(binary.read_bytes())
    record={'kind':'actual-original-QtCore-first-API-refusal','component_sha256':SHA,'component_bytes':binary.stat().st_size,'output':out,'compiled_license_evidence':review['observed_license_build'],'relocation_count':reloc['count'],'relocation_types':reloc['types'],'dynamic_symbols':len(view['symbols']),'QNX':False,'Qt_code_executed':False};atomic_json(ex.t.root/'qtcore-before.json',record);return record

def after(strings=False,application=False,events=False,timer=False):
    ex,binary,source,review=prepare();record=json.loads((ex.t.root/'qtcore-before.json').read_text());rt=runtime(ex,True,strings,application,events,timer)
    if record['component_sha256']!=SHA:raise ValueError('Original Qt pairing changed')
    outputs=[ex.execute(binary,rt,0,'qtcore-api-'+str(i)) for i in range(3)]
    if not all('SS_ORIGINAL_QTCORE_VERSION_CHECKSUM_NATIVE_TIMER_APIS_PASS' in s for s in outputs):raise ValueError('Original Qt APIs not established')
    if digest_file(source)!=SHA:raise ValueError('Original retained QtCore changed')
    report={'kind':'actual-original-open-source-QtCore-ARM-component-API-execution','before':record,'component_sha256':SHA,'component_bytes':binary.stat().st_size,'review_path':'data/qtcore-component-review.json','review_sha256':digest_file(ROOT/'data/qtcore-component-review.json'),'outputs':outputs,'runtime_sha256':digest_file(rt),'original_Qt_instructions_executed':True,'recompiled_Qt_replacement':False,'original_module_constructors':False,'Qt_application_startup':False,'QNX':False,'Ford_HMI':False,'source_sha256':{str(p.relative_to(ROOT)):digest_file(p) for p in [ROOT/'emulation/compat'/name for name in ['runtime.c','start.S','runtime.ld','services.c','services.h','pthread_keys.c','qtcore_api.c',*(['cxx.c','cxx_allocate.c','process_identity.c','environment.c','c_locale.c','component_string.c','charset_lookup.c','native_pipe_flags.c','pipes.c','pipes_api.h','threads.c','threads.S','once.c','mutex.c','condition.c'] if application else [])]]+[ROOT/'tools/analyze_qt_license.py',Path(__file__)]}}
    if timer:
        if not all("SS_ORIGINAL_QT_TIMER_EVENTLOOP_METAOBJECT_QUIT_PASS" in s for s in outputs):raise ValueError("Actual Qt timer loop absent")
        report["original_Qt_timer_event_loop"]=True
    if events:
        if not all("SS_ORIGINAL_QT_POSTED_EVENT_REAL_DISPATCH_RECLAMATION_PASS" in s for s in outputs):raise ValueError("Actual Qt event dispatch absent")
        report["original_Qt_event_dispatch"]=True
    if application:
        if not all('SS_ORIGINAL_QTCORE_APPLICATION_CONSTRUCT_DESTROY_PASS' in s for s in outputs):raise ValueError('Original QtCore application construction/destruction absent')
        report['original_QCoreApplication_construct_destroy']=True
        report['native_filesystem_service']=False
        report['native_file_requests']='Empty stat pathname reports ENOENT; nonempty stat64/open64 explicitly report ENOSYS, never file success.'
    if strings:
        if not all('SS_ORIGINAL_QT_STRING_ALLOCATION_UTF8_UTF16_SURROGATE_ROUNDTRIP_RECLAIM_PASS' in s for s in outputs):raise ValueError('Actual original Qt string lifecycle absent')
        report['original_Qt_string_lifecycle']=True
    atomic_json(ex.t.root/('qtcore-timer-qualification.json' if timer else 'qtcore-events-qualification.json' if events else 'qtcore-application-qualification.json' if application else 'qtcore-strings-qualification.json' if strings else 'qtcore-qualification.json'),report);return report

if __name__=='__main__':print(json.dumps(after(any(x in sys.argv for x in ['--strings','--application','--events','--timer']),any(x in sys.argv for x in ['--application','--events','--timer']),any(x in sys.argv for x in ['--events','--timer']),'--timer' in sys.argv) if '--after' in sys.argv else before(),indent=2))
