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
def after():
 ex=RuntimeExperiment();original=json.loads((ex.t.root/'pthread-keys-before.json').read_text());program=ex.folder/'pthread-keys.elf'
 if digest_file(program)!=original['program_sha256'] or digest_file(ROOT/'emulation/compat/pthread_keys_probe.c')!=original['source_sha256']:raise ValueError('Original POSIX key caller changed')
 ex.owned[program]=digest_file(program);runtime=ex.runtime(True);outputs=[]
 for i in range(3):
  out=ex.execute(program,runtime,0,'pthread-keys-after-'+str(i))
  if not all(s in out for s in ['SS_POSIX_KEYS_CAPACITY_STALE_DELETE_VALUE_PASS','SS_POSIX_KEYS_ACTUAL_DESTRUCTOR_LIMIT_PASS iterations=4','SS_COMPAT_PROCESS_EXIT']):raise ValueError('Actual POSIX key values/destructors absent')
  outputs.append(out)
 variants={}
 for variant,code,marker in [('NORMAL_EXIT',0,'SS_POSIX_KEYS_PROCESS_EXIT_NO_THREAD_DESTRUCTOR_PASS'),('CREATE_UNSUPPORTED',80,'pthread_createSS_COMPAT_REJECT:unsupported import')]:
  ex.flags+=['-DSS_KEYS_'+variant];candidate=ex.program(ex.folder/'pthread_keys_probe.c','pthread-keys-'+variant.lower());ex.flags.pop();out=ex.execute(candidate,runtime,code,'pthread-keys-'+variant.lower())
  if marker not in out:raise ValueError('POSIX key exit/fail-closed control missing')
  variants[variant]={'program_sha256':digest_file(candidate),'output':out}
 report={'kind':'actual-ARM-POSIX-keys-main-context-only','same_original_failing_caller':digest_file(program)==original['program_sha256'],'program_sha256':digest_file(program),'runtime_sha256':digest_file(runtime),'before':original,'outputs':outputs,'variants':variants,'reference_limits':{'keys':128,'destructor_passes':4},'cross_thread_isolation_demonstrated':False,'thread_creation_implemented':False,'QNX_TLS_layout_implemented':False,'QNX':False,'Qt_executed':False,'source_sha256':{str(p.relative_to(ROOT)):digest_file(p) for p in [ROOT/'emulation/compat'/n for n in ['runtime.c','services.c','pthread_keys.c','pthread_keys_probe.c']]+[ROOT/'tools/qualify_runtime_services.py',Path(__file__)]}}
 atomic_json(ex.t.root/'pthread-keys-qualification.json',report);return report
if __name__=='__main__':print(json.dumps(after() if '--after' in sys.argv else before(),indent=2))
