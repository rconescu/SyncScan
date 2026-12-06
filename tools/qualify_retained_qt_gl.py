#!/usr/bin/env python3
"""Reviewed original Qt OpenGL platform execution, not factory HMI or QNX."""
import json,sys
from pathlib import Path
from qualify_retained_qt_gui import prepare,reviewed_plugin,reviewed_graphics,execute
from qualify_retained_qt import runtime
from qualify_retained_qt_input import source_identity
from syncscan.integrity import atomic_json
from syncscan.package import ROOT
from syncscan.packages import digest_file

def qualify(attempt=False,rtti=False,paint=False,expected_failure=80,client_arrays=False,client_edge=0):
 if expected_failure not in (70,80,84,91,134):raise ValueError("Unsupported failure acceptance code")
 ex,core,gui,original,review=prepare();plugin=reviewed_plugin(ex);wrapper=reviewed_graphics(ex)
 rt=runtime(ex,True,True,True,True,True,True,True,True,True,True,True,True,False,False,False,True,rtti,paint,client_arrays,client_edge)
 outputs=[]
 for i in range(1 if attempt else 3):
  outputs.append(execute(ex,core,gui,rt,'original-Qt-GL-'+str(i),expected_failure if attempt else 0,plugin,wrapper,rtc=True))
 report={'kind':'actual-original-Qt-OpenGL-platform-attempt' if attempt else 'actual-original-Qt-OpenGL-platform-execution','outputs':outputs,'exit_status':expected_failure if attempt else 0,'runtime_sha256':digest_file(rt),'QtCore_sha256':digest_file(core),'QtGui_sha256':digest_file(gui),'Qt_QNX_plugin_sha256':digest_file(plugin),'host_bridge_sha256':digest_file(wrapper),'QNX':False,'factory_HMI':False,'consumer_Simulator_mode':False,'original_GL_painter_profile':paint,'client_arrays_profile':client_arrays,'client_edge':client_edge,'source_sha256':source_identity()}
 report['GNU_RTTI']=getattr(ex,'rtti_provenance',None)
 report['source_sha256']['tools/build_gnu_rtti.py']=digest_file(ROOT/'tools/build_gnu_rtti.py')
 report['source_sha256']['tools/qualify_retained_qt_gl.py']=digest_file(Path(__file__))
 atomic_json(ex.t.root/('original-Qt-GL-first-attempt.json' if attempt else 'original-Qt-GL-qualification.json'),report)
 if not attempt and not all('SS_ORIGINAL_QT_GL_CONTEXT_WINDOW_SWAP_800X480_PIXELS_PASS' in s and 'SS_ORIGINAL_QT_GL_FULL_LIFECYCLE_PASS' in s and 'SS_HOST_EGL_RESOURCES contexts=0 surfaces=0' in s for s in outputs):raise ValueError('Actual original Qt OpenGL pixels/lifecycle absent')
 return report
if __name__=='__main__':print(json.dumps(qualify('--attempt' in sys.argv,'--rtti' in sys.argv,'--paint' in sys.argv,int(sys.argv[sys.argv.index('--expected')+1]) if '--expected' in sys.argv else 80,'--client-arrays' in sys.argv,int(sys.argv[sys.argv.index('--client-edge')+1]) if '--client-edge' in sys.argv else 0),indent=2))
