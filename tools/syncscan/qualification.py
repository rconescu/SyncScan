"""Source-bound qualification orchestration; no physical dispatch or networking."""
import hashlib
import json
from pathlib import Path
from .native_lab import NativeLab,PROFILE
from .package import ROOT
from .assurance import bounded_read

class QualificationCenter:
    def __init__(self,home,repository=None,progress=lambda *_:None):
        self.home=Path(home);self.repository=Path(repository) if repository else ROOT
        self.lab=NativeLab(home,progress)
    def close(self):self.lab.close()
    def report(self):
        lab=self.lab.report();evidence=lab.get('evidence') or {};current=evidence.get('status')=='passed'
        stages=[]
        host=self.repository/'docs/verification.json';valid=False;receipt={}
        if host.is_file():
            try:
                receipt=bounded_read(host,8*1024**2);sources=receipt.get('source_sha256',{})
                valid=bool(sources) and receipt.get('result')=='passed' and all(not Path(name).is_absolute() and '..' not in Path(name).parts and (self.repository/name).is_file() and hashlib.sha256((self.repository/name).read_bytes()).hexdigest()==sha for name,sha in sources.items())
            except (OSError,ValueError):pass
        stages.append({'kind':'host','title':'Source-bound local host regression','status':'passed' if valid else 'unrecorded-or-stale','evidence':{'python_tests':receipt.get('python_tests'),'browser_checks':receipt.get('browser_checks')} if valid else {},'blocker':None if valid else 'Current source-bound host receipt is required'})
        stages.extend({'kind':'ARM Linux guest','title':s['stage'],'status':s['status'] if current else 'historical-source','evidence':s.get('evidence',{}),'blocker':None if current else 'Current source requires execution'} for s in evidence.get('stages',[]))
        stages.extend([{'kind':'QNX guest','title':'Genuine QNX execution','status':'blocked','blocker':'Matching licensed ARM SDK/runtime/BSP and compatible board implementation unavailable'}, {'kind':'factory SYNC','title':'Factory software execution','status':'blocked','blocker':'Off-device execution rights and runtime/peripherals unqualified'}, {'kind':'physical APIM','title':'Physical integration','status':'blocked','blocker':'No physical discovery or qualified transport receipt'}])
        return {'schema_version':1,'release':'0.7.0','status':'reference-qualified' if current else 'qualification-required','summary':'Host, actual ARM Linux, QNX, factory and physical results remain separate. No stage creates vehicle execution authority.','stages':stages,'resources':lab['resources'],'evidence':evidence,'offline_radio':True,'physical_execution':False,'deployment_ready':False}
    def run(self,memory_mib=256,cpus=1):
        result=self.lab.qualify(PROFILE,memory_mib,cpus)
        report=self.report();report['run_status']=result['status'];return report
