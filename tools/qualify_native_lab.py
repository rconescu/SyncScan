#!/usr/bin/env python3
"""Execute the isolated ARM reference pipeline, never a physical vehicle."""
import argparse,json
from pathlib import Path
from syncscan.native_lab import NativeLab,PROFILE

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--home',type=Path,default=Path.home()/'Library/Application Support/SyncScan Manager')
    parser.add_argument('--memory-mib',type=int,default=256)
    parser.add_argument('--cpus',type=int,default=1)
    parser.add_argument('--endurance-seconds',type=int,choices=(60,300,600),default=60)
    parser.add_argument('--output',type=Path)
    args=parser.parse_args()
    lab=None
    try:
        lab=NativeLab(args.home,lambda d,t,a:print(f'{d}/{t}: {a}',flush=True))
        report=lab.qualify(PROFILE,args.memory_mib,args.cpus,args.endurance_seconds)
    except (OSError,ValueError,RuntimeError) as error:
        report={'schema_version':1,'kind':'native-reference-qualification','status':'failed','error':str(error)[:2000],'arm_guest_executed':False,'qnx_executed':False,'factory_sync_executed':False,'fmods_executed':False,'physical_hardware':False,'deployment_ready':False}
    finally:
        if lab:lab.close()
    if args.output:
        from syncscan.integrity import atomic_json
        atomic_json(args.output,report)
    print(json.dumps(report,indent=2))
    return 0 if report['status']=='passed' else 1
if __name__=='__main__':raise SystemExit(main())
