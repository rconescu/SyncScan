#!/usr/bin/env python3
"""Actual own ARM caller of required QtCore POSIX key interfaces, not QNX."""
import json,shutil,sys
from pathlib import Path
from qualify_runtime_services import RuntimeExperiment
from syncscan.package import ROOT
from syncscan.packages import digest_file
from syncscan.integrity import atomic_json

def before():
 ex=RuntimeExperiment();src=ROOT/'emulation/compat/pthread_keys_probe.c';frozen=ex.folder/'pthread-keys.elf';record=ex.t.root/'pthread-keys-before.json'
 if record.exists():
  result=json.loads(record.read_text())
  if result['program_sha256']!=digest_file(frozen) or result['source_sha256']!=digest_file(src):raise ValueError('Frozen pthread key experiment changed')
  return result
 shutil.copyfile(src,ex.folder/src.name);program=ex.program(ex.folder/src.name,'pthread-keys');output=ex.execute(program,ex.runtime(True),80,'pthread-keys-before')
 if 'unsupported import' not in output:raise ValueError('Actual missing POSIX key interface not observed')
 result={'kind':'actual-ARM-POSIX-key-first-import-failure','program_sha256':digest_file(program),'source_sha256':digest_file(src),'output':output,'QNX':False,'Qt_executed':False};atomic_json(record,result);return result
if __name__=='__main__':print(json.dumps(before(),indent=2))
