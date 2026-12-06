#!/usr/bin/env python3
"""Actual original Quick integration; never a factory screen/QNX substitute."""
import json,struct,sys,time
from pathlib import Path
from qualify_retained_qt_gui import prepare,reviewed_plugin,reviewed_graphics
from qualify_retained_qml import components
from qualify_retained_qt import runtime
from qualify_retained_qt_input import source_identity
from build_gnu_streams import build_streams
from syncscan.package import ROOT
from syncscan.packages import digest_file
from syncscan.integrity import atomic_json

def execute(ex,core,rows,rt,wrapper,label,expected,packed=False):
 if ex.owned.get(core)!=digest_file(core):raise ValueError('Reviewed core identity changed')
 descriptors=[]
 for i,(path,name,bias) in enumerate(rows):
  if ex.owned.get(path)!=digest_file(path):raise ValueError('Reviewed Quick dependency changed')
  descriptors.append(struct.pack('<4I64s',0x88000000+i*0x800000,path.stat().st_size,bias,0,name.encode()))
 table=ex.folder/'reviewed-Quick-table.bin';table.write_bytes(struct.pack('<4I',0x31504d53,1,len(rows),16+80*len(rows))+b''.join(descriptors))
 seed=ex.folder/(label+'-rtc.bin');now=time.time_ns();seed.write_bytes(struct.pack('<4I',0x31544352,1,now//1_000_000_000,(now//1000)%1_000_000))
 args=[wrapper,'-M','syncscan-omap5-components','-m','256M','-smp','1','-accel','tcg,thread=single','-nodefaults','-nic','none','-display','none','-monitor','none','-serial','stdio','-d','int,unimp,guest_errors','-semihosting-config','enable=on,target=native','-device','loader,file='+str(rt)+',cpu-num=0','-device','loader,file='+str(core)+',addr=0x82000000,force-raw=on','-device','loader,addr=0x81fff000,data='+str(core.stat().st_size)+',data-len=4','-device','loader,file='+str(table)+',addr=0x81fff200,force-raw=on','-device','loader,file='+str(seed)+',addr=0x81fff400,force-raw=on']
 for i,(path,_,_) in enumerate(rows):args+=['-device','loader,file='+str(path)+',addr='+hex(0x88000000+i*0x800000)+',force-raw=on']
 if packed:
  from syncscan.guest_bundle import bundle
  descriptor=bytearray(4096);struct.pack_into('<I',descriptor,0,core.stat().st_size)
  descriptor[0x200:0x200+table.stat().st_size]=table.read_bytes();descriptor[0x400:0x410]=seed.read_bytes()
  image=ex.folder/'reviewed-Quick-load-container.elf'
  image.write_bytes(bundle(rt.read_bytes(),[(0x81fff000,bytes(descriptor)),(0x82000000,core.read_bytes()),*[(0x88000000+i*0x800000,p.read_bytes()) for i,(p,_,_) in enumerate(rows)]]))
  args=args[:args.index('-device')]+['-device','loader,file='+str(image)+',cpu-num=0']
  ex.quick_container={'sha256':digest_file(image),'bytes':image.stat().st_size,'raw_components_sha256':[digest_file(core),*[digest_file(p) for p,_,_ in rows]],'source_sha256':digest_file(ROOT/'tools/syncscan/guest_bundle.py')}
 started=time.monotonic();started_ns=time.time_ns()
 identity={'kind':'owned-reviewed-Quick-execution-attempt','runtime_sha256':digest_file(rt),'components_sha256':[digest_file(core),*[digest_file(p) for p,_,_ in rows]],'source_sha256':source_identity(),'expected_exit':expected,'label':label}
 atomic_json(ex.t.root/'Quick-attempt-start.json',identity)
 try:output=ex.t.command(args,ex.folder,label,seconds=60,expected=expected)
 except Exception as error:
  log=ex.t.root/'logs'/label;current=log.is_file() and log.stat().st_mtime_ns>=started_ns
  atomic_json(ex.t.root/'Quick-attempt-failure.json',{**identity,'error':str(error)[-4096:],'current_log':current,'log_sha256':digest_file(log) if current else None,'output':log.read_text(errors='replace')[-65536:] if current else None,'QNX':False,'factory_HMI':False});raise
 ex.quick_execution_times=getattr(ex,'quick_execution_times',[])+[round(time.monotonic()-started,3)];return output

def qualify(attempt=False,expected=80,scene=False,qml_scene=False,clip=False,wide=False,packed=False):
 if expected not in (70,80,84,91,134):raise ValueError('Unsupported explicit failure code')
 ex,core,gui,_,_=prepare();network,qml,quick=components(ex,('QtNetwork','QtQml','QtQuick'));streams=build_streams(ex,time_support=True,numeric_support=True,math_support=True,console_support=scene);plugin=reviewed_plugin(ex);wrapper=reviewed_graphics(ex)
 rows=[(gui,'libQt5Gui.so.5',0xc00000),(network,'libQt5Network.so.5',0x800000),(qml,'libQt5Qml.so.5',0x1200000),(streams,'libsyncscan-cxx-streams.so.1',0xa00000),(plugin,'libqqnx.so',0x1800000),(quick,'libQt5Quick.so.5',0x1a00000)]
 rt=runtime(ex,True,strings=True,application=True,events=True,timer=True,gui=True,initialize=True,gui_application=True,qnx_plugin=True,graphics=True,window=True,paint=True,gl=True,rtti=True,client_arrays=clip,qml=True,streams=True,maps=True,timezone=True,nan=True,strtod=True,math=True,quick=True,quick_scene=scene,quick_qml=qml_scene,quick_clip=clip,quick_wide=wide)
 outputs=[execute(ex,core,rows,rt,wrapper,'original-Quick-'+str(i),expected if attempt else 0,packed) for i in range(1 if attempt else 3)]
 report={'kind':'actual-original-Quick-attempt' if attempt else 'actual-original-QtQuick-scenegraph-execution' if scene else 'actual-original-Quick-control-window-execution','outputs':outputs,'exit_status':expected if attempt else 0,'guest_deadline_seconds':60,'command_wall_seconds':ex.quick_execution_times,'runtime_sha256':digest_file(rt),'components':{'libQt5Core.so.5':digest_file(core),**{name:digest_file(p) for p,name,_ in rows}},'host_bridge_sha256':digest_file(wrapper),'GNU_RTTI':ex.rtti_provenance,'free_runtime':ex.stream_provenance,'QNX':False,'Ford_HMI':False,'Quick_scenegraph_pixels':bool(scene and not attempt),'owned_scene':scene,'pixels_verified_per_run':384000 if scene and not attempt else 0,'factory_graphics':False,'QML_source_component':qml_scene and not attempt,'rotated_clipping':clip and not attempt,'wide_transformed_quad':wide,'consumer_Simulator_mode':False,'source_sha256':source_identity()}
 if packed:report['single_ELF_load_container']=ex.quick_container
 for p in [Path(__file__),ROOT/'tools/qualify_retained_qml.py',ROOT/'tools/build_gnu_streams.py',ROOT/'data/qt-declarative-component-review.json']:report['source_sha256'][str(p.relative_to(ROOT))]=digest_file(p)
 atomic_json(ex.t.root/('original-Quick-attempt.json' if attempt else 'original-Quick-clip-qualification.json' if clip else 'original-Quick-QML-qualification.json' if qml_scene else 'original-Quick-scene-qualification.json' if scene else 'original-Quick-control-qualification.json'),report)
 if not attempt and not all('SS_ORIGINAL_QUICK_CONTROL_WINDOW_CONSTRUCT_DESTROY_PASS' in s and 'SS_ORIGINAL_QT_GL_FULL_LIFECYCLE_PASS' in s and 'SS_HOST_EGL_RESOURCES contexts=0 surfaces=0' in s for s in outputs):raise ValueError('Actual Quick/context lifecycle absent')
 if clip and not attempt and not all('SS_ORIGINAL_QUICK_ROTATED_CLIP_384000_PIXELS_PASS' in out for out in outputs):raise ValueError('Actual rotated clipping pixels absent')
 if qml_scene and not attempt and not all(all(k in out for k in ['SS_ORIGINAL_QUICK_QML_SYNTAX_ERROR_PASS','SS_ORIGINAL_QUICK_QML_COMPILED_OBJECT_CREATED_PASS','SS_ORIGINAL_QUICK_QML_OBJECT_ENGINE_MODULE_CLEANUP_PASS']) for out in outputs):raise ValueError('Actual QML source compilation/recovery/cleanup absent')
 if scene and not attempt and not all('SS_ORIGINAL_QUICK_SCENE_RENDER_INVALIDATE_DESTROY_PASS' in s for s in outputs):raise ValueError('Actual Quick scene rendering absent')
 return report
if __name__=='__main__':print(json.dumps(qualify('--attempt' in sys.argv,int(sys.argv[sys.argv.index('--expected')+1]) if '--expected' in sys.argv else 80,'--scene' in sys.argv or '--qml' in sys.argv or '--clip' in sys.argv or '--wide-clip' in sys.argv,'--qml' in sys.argv or '--clip' in sys.argv or '--wide-clip' in sys.argv,'--clip' in sys.argv or '--wide-clip' in sys.argv,'--wide-clip' in sys.argv,'--bundle' in sys.argv),indent=2))
