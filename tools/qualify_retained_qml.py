#!/usr/bin/env python3
"""Exact reviewed original QtQml engine attempt, not Ford/QNX/network execution."""
import json,shutil,struct,sys,time
from pathlib import Path
from qualify_retained_qt_gui import prepare
from qualify_retained_qt import runtime
from qualify_retained_qt_input import source_identity
from syncscan.package import ROOT
from syncscan.packages import digest_file
from syncscan.integrity import atomic_json

def components(ex,names=('QtNetwork','QtQml')):
 review=json.loads((ROOT/'data/qt-declarative-component-review.json').read_text());base=Path.home()/'Library/Caches/SyncScanEngineering/qt-cpu-review'
 for name,row in review['upstream_review'].items():
  if (base/name).is_symlink() or digest_file(base/name)!=row['sha256']:raise ValueError('Declarative source/license review changed')
 root=Path.home()/'Library/Caches/SyncScanEngineering/ifs-tools';im=json.loads((root/'nested-analysis.json').read_text())['images']['fordhmi/fordhmi.ifs'];result=[]
 for name in names:
  spec=review['components'][name];row=next(r for r in im['entries'] if r.get('sha256')==spec['sha256']);original=root/'build/images'/('objects-'+im['source_sha256'][:16])/row['elf']
  if original.is_symlink() or original.stat().st_size!=spec['bytes'] or digest_file(original)!=spec['sha256']:raise ValueError('Reviewed retained declarative identity changed')
  path=ex.folder/('reviewed-'+name+'.elf');shutil.copyfile(original,path);path.chmod(0o600);ex.owned[path]=spec['sha256'];result.append(path)
 return result

def execute(ex,core,gui,extra,rt,label,expected):
 if ex.owned.get(core)!=digest_file(core):raise ValueError("Reviewed original QtCore changed")
 paths=[gui,*extra];names=['libQt5Gui.so.5','libQt5Network.so.5','libQt5Qml.so.5'];biases=[0xc00000,0x800000,0x1200000];rows=[]
 if len(extra)==3:names.append('libsyncscan-cxx-streams.so.1');biases.append(0xa00000)
 for i,p in enumerate(paths):
  if ex.owned.get(p)!=digest_file(p):raise ValueError('Reviewed original QML component changed')
  rows.append(struct.pack('<4I64s',0x88000000+i*0x800000,p.stat().st_size,biases[i],0,names[i].encode()))
 table=ex.folder/'reviewed-QML-table.bin';table.write_bytes(struct.pack('<4I',0x31504d53,1,len(rows),16+80*len(rows))+b''.join(rows))
 args=[ex.qemu,'-M','syncscan-omap5-components','-m','256M','-smp','1','-accel','tcg,thread=single','-nodefaults','-nic','none','-display','none','-monitor','none','-serial','stdio','-d','int,unimp,guest_errors','-semihosting-config','enable=on,target=native','-device','loader,file='+str(rt)+',cpu-num=0','-device','loader,file='+str(core)+',addr=0x82000000,force-raw=on','-device','loader,addr=0x81fff000,data='+str(core.stat().st_size)+',data-len=4','-device','loader,file='+str(table)+',addr=0x81fff200,force-raw=on']
 for i,p in enumerate(paths):args+=['-device','loader,file='+str(p)+',addr='+hex(0x88000000+i*0x800000)+',force-raw=on']
 now=time.time_ns();seed=ex.folder/(label+'-rtc.bin');seed.write_bytes(struct.pack('<4I',0x31544352,1,now//1_000_000_000,(now//1000)%1_000_000));args+=['-device','loader,file='+str(seed)+',addr=0x81fff400,force-raw=on']
 return ex.t.command(args,ex.folder,label,seconds=20,expected=expected)

def qualify(attempt=False,streams=False,expected=80,maps=False,timezone=False,nan=False,javascript=False,strtod=False,math=False,math_edge=False):
 ex,core,gui,original,review=prepare();extra=components(ex)
 if streams:
  from build_gnu_streams import build_streams
  extra.append(build_streams(ex,time_support=timezone,numeric_support=strtod,math_support=math))
 ex.t.profile.write_text(ex.t.profile.read_text().replace('(subpath "/dev")','(literal "/dev/null") (literal "/dev/random") (literal "/dev/urandom") (subpath "/dev/fd")'))
 rt=runtime(ex,True,strings=True,application=True,gui=True,initialize=True,qnx_plugin=True,rtti=True,qml=True,streams=streams,maps=maps,timezone=timezone,nan=nan,javascript=javascript,strtod=strtod,math=math,math_edge=math_edge)
 outputs=[execute(ex,core,gui,extra,rt,'original-QML-'+str(i),expected if attempt else 0) for i in range(1 if attempt else 3)]
 report={'kind':'actual-original-QtQml-attempt' if attempt else 'actual-original-QtQml-engine-execution','outputs':outputs,'runtime_sha256':digest_file(rt),'components_sha256':{p.name:digest_file(p) for p in [core,gui,*extra]},'GNU_RTTI':ex.rtti_provenance,'free_standard_streams':getattr(ex,'stream_provenance',None),'QNX':False,'Ford_HMI':False,'QtQuick_loaded':False,'QNX_QPA_loaded':False,'networking_provider':False,'actual_JavaScript_evaluation':all('SS_ORIGINAL_QJSENGINE_REAL_EVALUATION_VALUE_RECLAIM_PASS' in s for s in outputs),'constructor_returned':all('SS_ORIGINAL_QQMLENGINE_CONSTRUCTOR_RETURN' in s for s in outputs),'source_sha256':source_identity()}
 for p in [Path(__file__),ROOT/'data/qt-declarative-component-review.json',ROOT/'tools/build_gnu_rtti.py',ROOT/'tools/build_gnu_streams.py',ROOT/'data/native-cxx-runtime.json']:report['source_sha256'][str(p.relative_to(ROOT))]=digest_file(p)
 atomic_json(ex.t.root/('original-QML-first-attempt.json' if attempt else 'original-QML-qualification.json'),report)
 if not attempt and not all('SS_ORIGINAL_QQMLENGINE_CONSTRUCT_DESTROY_PASS' in s for s in outputs):raise ValueError('Actual original QML engine lifecycle absent')
 return report
if __name__=='__main__':print(json.dumps(qualify('--attempt' in sys.argv,'--streams' in sys.argv,int(sys.argv[sys.argv.index('--expected')+1]) if '--expected' in sys.argv else 80,'--maps' in sys.argv,'--timezone' in sys.argv,'--nan' in sys.argv,'--javascript' in sys.argv,'--strtod' in sys.argv,'--math' in sys.argv,'--math-edge' in sys.argv),indent=2))
