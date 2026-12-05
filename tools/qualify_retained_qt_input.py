#!/usr/bin/env python3
"""Original reviewed Qt raster/input through actual native RFB and USB HID.
Only selected open-source components execute; no Ford HMI or original QNX libc.
The existing native harness is reused with one private, embedded-component ELF.
"""
import hashlib,json,os,shutil,signal,struct,subprocess,sys,tempfile,time
from pathlib import Path
from qualify_retained_qt_gui import prepare,reviewed_plugin,reviewed_graphics
from qualify_retained_qt import runtime
from syncscan.package import ROOT
from syncscan.packages import digest_file
from syncscan.integrity import atomic_json

def source_identity():
 return {str(p.relative_to(ROOT)):digest_file(p) for p in [*sorted((ROOT/'emulation/compat').glob('*.c')),*sorted((ROOT/'emulation/compat').glob('*.h')),ROOT/'emulation/compat/start.S',ROOT/'emulation/compat/runtime.ld',ROOT/'tools/qualify_retained_qt.py',ROOT/'data/qt-qnx-plugin-review.json',ROOT/'tools/build_compat_usb.py',ROOT/'manager/Sources/RadioBridgeProbe/main.swift',Path(__file__)]}

def bootstrap(ex,core,gui,plugin):
 table=ex.folder/'qt-input-table.bin';table.write_bytes(struct.pack('<4I',0x31504d53,1,2,176)+struct.pack('<4I64s',0x88000000,gui.stat().st_size,0xc00000,0,b'libQt5Gui.so.5')+struct.pack('<4I64s',0x88800000,plugin.stat().st_size,0x1800000,0,b'libqqnx.so'))
 now=time.time_ns();rtc=ex.folder/'qt-input-UTC-seed.bin';rtc.write_bytes(struct.pack('<4I',0x31544352,1,now//1_000_000_000,(now//1000)%1_000_000))
 parts=[('ss_program',core),('ss_qt_gui',gui),('ss_qt_plugin',plugin),('ss_qt_table',table),('ss_qt_rtc',rtc)]
 assembly='.section .rodata.qt_components,"a"\n.balign 8\n'
 for label,path in parts:
  if path.parent!=ex.folder or path.is_symlink():raise ValueError('Unowned embedded component path')
  assembly+='\n.balign 8\n.global '+label+'_start,'+label+'_end\n'+label+'_start:\n.incbin '+json.dumps(path.name)+'\n'+label+'_end:\n'
 assembly+='\n.section .note.GNU-stack,"",%progbits\n';(ex.folder/'qt-input-components.S').write_text(assembly)
 (ex.folder/'qt-input-runtime.ld').write_text((ROOT/'emulation/compat/runtime.ld').read_text()+'\nASSERT(__bss_end < 0x81d00000, "Embedded component image overlaps reserved boot stack")\n')
 return {'seed_sampled_host_UTC_ns':now,'embedded_components_sha256':{label:digest_file(path) for label,path in parts}}

def run_owned_native(probe,root,wrapper):
 process=subprocess.Popen([str(probe),str(root),str(wrapper),'--qt-input'],stdout=subprocess.PIPE,stderr=subprocess.PIPE,text=True,start_new_session=True)
 forced=False
 try:out,err=process.communicate(timeout=40)
 except subprocess.TimeoutExpired:
  forced=True
  try:os.killpg(process.pid,signal.SIGTERM)
  except ProcessLookupError:pass
  try:out,err=process.communicate(timeout=3)
  except subprocess.TimeoutExpired:
   os.killpg(process.pid,signal.SIGKILL);out,err=process.communicate(timeout=3)
 finally:
  # The native harness normally reaps its owned backend. A separate process
  # group makes the exceptional timeout path bounded without pkill/peer risk.
  try:os.killpg(process.pid,0)
  except ProcessLookupError:pass
  else:
   forced=True
   try:os.killpg(process.pid,signal.SIGTERM)
   except ProcessLookupError:pass
 return {'exit_status':process.returncode,'stdout':out[:65536],'output':err[-65536:],'forced_owned_group_cleanup':forced}

def qualify(after=False):
 if after:
  prior=json.loads((Path.home()/'Library/Caches/SyncScanEngineering/omap5-lab/original-Qt-input-before.json').read_text())
  for relative in ['emulation/compat/qtgui_api.c','manager/Sources/RadioBridgeProbe/main.swift']:
   if digest_file(ROOT/relative)!=prior['source_sha256'][relative]:raise ValueError('Original Qt input caller or native control changed')
 ex,core,gui,original,review=prepare();plugin=reviewed_plugin(ex);wrapper=reviewed_graphics(ex);boot=bootstrap(ex,core,gui,plugin)
 if after and any(boot['embedded_components_sha256'][n]!=prior['components']['embedded_components_sha256'][n] for n in ['ss_program','ss_qt_gui','ss_qt_plugin','ss_qt_table']):raise ValueError('Reviewed original components changed')
 rt=runtime(ex,True,True,True,True,True,True,True,True,True,True,True,True,False,True,after)
 subprocess.run(['/usr/bin/xcrun','swift','build','--package-path',ROOT/'manager','--product','RadioBridgeProbe'],check=True,capture_output=True,timeout=180)
 probe=Path(subprocess.check_output(['/usr/bin/xcrun','swift','build','--package-path',ROOT/'manager','--show-bin-path'],text=True).strip())/'RadioBridgeProbe'
 if rt.stat().st_size>32*1024*1024:raise ValueError('Native embedded image budget exceeded')
 rows=[]
 for i in range(3 if after else 1):
  with tempfile.TemporaryDirectory(prefix='ss-qt-input-',dir='/private/tmp') as name:
   root=Path(name);shutil.copyfile(rt,root/'display.elf');(root/'keymaps').mkdir();shutil.copyfile(ex.t.root/'sources/qemu-10.1.2/pc-bios/keymaps/en-us',root/'keymaps/en-us');row=run_owned_native(probe,root,wrapper)
  rows.append(row);(ex.t.root/'logs'/('original-Qt-USB-input-'+str(after)+'-'+str(i))).write_text(row['output'])
 report={'kind':'actual-original-Qt-native-RFB-USB-input','after_event_window_services':after,'components':boot,'runtime_sha256':digest_file(rt),'runtime_file_bytes':rt.stat().st_size,'host_bridge_sha256':digest_file(wrapper),'native_probe_sha256':digest_file(probe),'runs':rows,'USB_enumerated':all('SS_USB_ACTUAL_TABLET_ENUMERATED' in row['output'] for row in rows),'QNX':False,'Ford_HMI':False,'consumer_Simulator_mode':False,'source_sha256':source_identity()}
 atomic_json(ex.t.root/('original-Qt-input-qualification.json' if after else 'original-Qt-input-before.json'),report)
 if after:
  for row in rows:
   if row['exit_status'] or row['forced_owned_group_cleanup']:raise ValueError('Original Qt native input/lifecycle failed: '+row['output'][-3200:])
   evidence=json.loads(row['stdout'])
   if not evidence.get('RFB_USB_to_original_Qt_mouse_state'):raise ValueError('Original Qt input state evidence absent')
 else:
  output=rows[0]['output']
  if not rows[0]['exit_status'] or 'SS_ORIGINAL_QT_QPAINTER_BACKING_STORE_800X480_ACTUAL_SCANOUT_PIXELS_PASS' not in output or 'SS_COMPAT_REJECT:' not in output:raise ValueError('Expected actual post-render/USB first failure absent: '+output[-3200:])
 return report
if __name__=='__main__':print(json.dumps(qualify('--after' in sys.argv),indent=2))
