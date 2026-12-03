#!/usr/bin/env python3
"""Measured host resource regression receipt; not embedded hardware qualification."""
import hashlib
import json
from pathlib import Path
import resource
import subprocess
import sys
import time
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'tools'))
from syncscan.integrity import atomic_json,read_json

def measure():
    limits=read_json(ROOT/'data/storage.json')['budgets']
    begin=time.perf_counter()
    run=subprocess.run([str(ROOT/'build/resource_probe')],capture_output=True,text=True,check=True,timeout=30)
    report=json.loads(run.stdout);report['wall_seconds']=round(time.perf_counter()-begin,6)
    report['peak_child_rss_bytes']=resource.getrusage(resource.RUSAGE_CHILDREN).ru_maxrss*(1 if sys.platform=='darwin' else 1024)
    report['host']=sys.platform
    library=ROOT/'build'/('libsyncscan.dylib' if sys.platform=='darwin' else 'libsyncscan.so')
    report['shared_engine_bytes']=library.stat().st_size
    report['dynamic_product_runtime_bytes']=library.stat().st_size+(ROOT/'build/syncscan_app').stat().st_size
    report['portable_bytes']={name:(ROOT/'build'/name).stat().st_size for name in ('syncscan_app','syncscan_simulator')}
    if report['application_state_bytes']>limits['application_state_ceiling_bytes'] or any(n>limits['portable_binary_ceiling_bytes'] for n in report['portable_bytes'].values()):raise ValueError('Release resource regression ceiling exceeded')
    if report['peak_child_rss_bytes']>256*1048576 or report['wall_seconds']>30:raise ValueError('Host probe resource ceiling exceeded')
    report['internal_runtime_policy_bytes']={k:v for k,v in limits.items() if k.startswith(('runtime_','journal_','discovery_'))}
    report['source_sha256']={p:hashlib.sha256((ROOT/p).read_bytes()).hexdigest() for p in ('core/src/assurance.c','core/src/application.c','core/resource_probe.c','data/storage.json','tools/resource_budget.py')}
    atomic_json(ROOT/'var/qa/resource-budget.json',report)
    print(json.dumps(report,sort_keys=True))
    return report
if __name__=='__main__':measure()
