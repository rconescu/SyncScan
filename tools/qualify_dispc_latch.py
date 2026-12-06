#!/usr/bin/env python3
"""Actual latched frame vs transient GO bit in unchanged native Qt/RFB flow."""
import json,shutil,subprocess,sys,tempfile
from pathlib import Path
from qualify_retained_qt_gui import prepare,reviewed_plugin,reviewed_graphics
from qualify_retained_qt_input import bootstrap,run_owned_native,source_identity
from qualify_retained_qt import runtime
from syncscan.integrity import atomic_json
from syncscan.package import ROOT
from syncscan.packages import digest_file

def qualify(after=False):
 ex,core,gui,original,review=prepare();plugin=reviewed_plugin(ex);wrapper=reviewed_graphics(ex);boot=bootstrap(ex,core,gui,plugin)
 rt=runtime(ex,True,True,True,True,True,True,True,True,True,True,True,True,False,True,True,latch_test=True)
 subprocess.run(['/usr/bin/xcrun','swift','build','--package-path',ROOT/'manager','--product','RadioBridgeProbe'],check=True,capture_output=True,timeout=180)
 probe=Path(subprocess.check_output(['/usr/bin/xcrun','swift','build','--package-path',ROOT/'manager','--show-bin-path'],text=True).strip())/'RadioBridgeProbe';rows=[]
 for i in range(3):
  with tempfile.TemporaryDirectory(prefix='ss-Qt-latch-',dir='/private/tmp') as name:
   root=Path(name);shutil.copyfile(rt,root/'display.elf');(root/'keymaps').mkdir();shutil.copyfile(ex.t.root/'sources/qemu-10.1.2/pc-bios/keymaps/en-us',root/'keymaps/en-us');row=run_owned_native(probe,root,wrapper)
  rows.append(row)
  if 'SS_SCREEN_ACTUAL_GO_LATCHED_LCD_ACTIVE' not in row['output'] or row['forced_owned_group_cleanup']:raise ValueError('Actual bounded display latch/owned cleanup absent')
  if after:
   if row['exit_status'] or not json.loads(row['stdout']).get('RFB_USB_to_original_Qt_mouse_state'):raise ValueError('Actual latched Qt pixels/input/lifecycle absent')
  elif not row['exit_status'] or 'SS_QT_SCANOUT_FAILURE_REGISTERS control=00000001 base=83000000 attributes=00000011 status=00000003' not in row['output']:raise ValueError('Original observer failure not established on valid actual display')
 record={'kind':'actual-native-Qt-display-latch-observer-correction','after':after,'runs':rows,'runtime_sha256':digest_file(rt),'boot':boot,'native_probe_sha256':digest_file(probe),'source_sha256':source_identity(),'QNX':False,'factory_SYNC':False,'hardware_model_changed':False,'consumer_mode':False};atomic_json(ex.t.root/('Qt-latch-after.json' if after else 'Qt-latch-before.json'),record);return record
if __name__=='__main__':print(json.dumps(qualify('--after' in sys.argv),indent=2))
