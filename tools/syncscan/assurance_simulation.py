"""Deterministic virtual partitions; real shared policies and isolated file adapter."""
import hashlib
import tempfile
from pathlib import Path
from .assurance import Policies, SandboxFiles
from .recovery import FixtureDeployment

class AssuranceSimulation:
    def __init__(self,application,storage=None,target_context=None):
        self.application=application
        self.observed_partitions=(target_context or {}).get('partitions',[])
        self.temporary=tempfile.TemporaryDirectory(prefix='syncscan-storage-fixture-') if storage is None else None
        self.root=Path(self.temporary.name if self.temporary else str(storage)+'.rig').resolve()
        self.root.mkdir(parents=True,exist_ok=True)
        self.deployment=FixtureDeployment(self.root/'versions',target=application.target,ledger=application.ledger)
        self.files=SandboxFiles(self.root/'scratch',ledger=application.ledger)
        self.last_install=self.deployment.recovery_candidate();self.last_cleanup=None;self.fault='normal';self.reset_partitions()
    def close(self):
        if self.temporary:self.temporary.cleanup()
    def reset_partitions(self):
        self.partition_sources={}
        self.partitions={name:{'total':total,'available':free,'minimum_free':reserve,'recovery_reserve':reserve,'writable':1,'policy_qualified':1} for name,total,free,reserve in (
            ('rwdata',128*1048576,64*1048576,8*1048576),('images',512*1048576,64*1048576,16*1048576),('tmpfs',8*1048576,4*1048576,1048576),('usb',256*1048576,128*1048576,2*1048576))}
        for key,mount in (('rwdata','/fs/rwdata'),('images','/fs/images')):
            observations=[p for p in self.observed_partitions if p.get('mount')==mount]
            if len(observations)!=1:continue
            p=observations[0];total=p.get('total_bytes');free=p.get('available_bytes')
            if type(total) is not int or type(free) is not int or not 0<=free<=total<2**63 or total==0:raise ValueError('Invalid saved partition measurement')
            self.partitions[key].update(total=total,available=free)
            self.partition_sources[key]={'observed_mount':mount,'capacity_source':'saved rounded Ford observation','physical_policy_qualified':False}
        self.application.storage_model(self.partitions['rwdata']['total'],self.partitions['rwdata']['available'])
        self.budget={'compressed':1024,'installed':4096,'extraction':65536,'existing':0,'rollback':4096,'journal':1048576,'overhead':4096,'runtime':98304,'external_staging':1}
    def scenario(self,name):
        choices=('normal','low-rwdata','full-images','usb-removed','active-log','obsolete-log','interrupted-cleanup','extraction-full','storage-exhaustion','interrupted-replacement','readback','reboot','startup','factory-interface','dependency','new-dtc')
        if name not in choices:raise ValueError('Unknown assurance scenario')
        self.fault=name;self.reset_partitions()
        if name=='low-rwdata':self.partitions['rwdata']['available']=0
        if name in ('full-images','extraction-full'):self.partitions['images']['available']=1024 if name=='extraction-full' else 0
        if name=='usb-removed':self.partitions['usb']['available']=0;self.partitions['usb']['writable']=0
        self.application.storage_available(self.partitions['rwdata']['available'])
        return self.report()
    def execute(self,operation):
        self.application.require('storage' if operation=='cleanup' else 'install')
        self.deployment.target=self.application.target
        if operation=='install':
            if self.application.snapshot().get('apim_only'):self.application.homebrew_permission()
            if not Policies().storage(self.partitions['usb'],self.budget)['allowed']:raise ValueError('External staging USB unavailable; no internal fallback')
            self.last_install=self.deployment.install(b'SyncScan isolated version fixture\n',self.partitions['images'],self.budget,authorized=True,parked=True,fault=self.fault)
        elif operation=='restore':
            # The durable journal, rather than a lost in-memory pointer, owns
            # recovery selection. An unresolved cleanup takes precedence over
            # a previous completed installation. No restoration is automatic.
            self.last_install=self.deployment.recovery_candidate()
            if self.last_install is None:
                pending=next((r for r in reversed(self.application.ledger.records) if r['operation']=='storage-cleanup' and r['state']=='indeterminate'),None)
                if pending is None:raise ValueError('No deployment transaction to recover')
                name=pending['before']['name']
                if '/' in name or not name.startswith('syncscan-temp-'):raise ValueError('Unsupported cleanup recovery scope')
                path=self.files.root/name
                if path.is_symlink():raise ValueError('Protected recovery target')
                if path.exists():
                    if path.stat().st_size>1048576 or hashlib.sha256(path.read_bytes()).hexdigest()!=pending['before']['sha256']:raise ValueError('Temporary file identity changed')
                    current=pending['before']
                else:current=pending['intended']
                self.application.ledger.reconcile(pending,current);self.application.ledger.acknowledge_reconciled(pending)
                return self.report()
            self.deployment.restore(self.deployment.manifest(self.last_install),authorized=True,parked=True)
        elif operation=='cleanup':
            path=self.files.root/'syncscan-temp-fixture';raw=b'nonprivate synthetic temporary evidence\n';path.write_bytes(raw)
            self.last_cleanup=self.files.cleanup(path.name,hashlib.sha256(raw).hexdigest(),active=self.fault=='active-log',authorized=True,interrupt=self.fault=='interrupted-cleanup')
        else:raise ValueError('Unsupported fixture operation')
        return self.report()
    def report(self):
        self.deployment.target=self.application.target
        self.last_install=self.deployment.recovery_candidate()
        components=[] if self.observed_partitions else [{'name':'Navigation','bytes':240*1048576,'essential':True,'removable':False},{'name':'Gracenote','bytes':32*1048576,'essential':False,'removable':False},{'name':'Voice','bytes':64*1048576,'essential':True,'removable':False}]
        return {'kind':'isolated-storage-and-recovery-model','capacity_origin':'saved Ford scan' if self.observed_partitions else 'authored fixture','reserve_policy':'authored simulation only; physical reserves and writable mounts remain unqualified','physical_execution':False,'scenario':self.fault,'partitions':[{'mount':'/fixture/'+k,**v,**self.partition_sources.get(k,{}),'budget':Policies().storage(v,self.budget)} for k,v in self.partitions.items()],'observed_radio_partitions':self.observed_partitions,'components':components, 'last_cleanup':self.last_cleanup,'recovery_transactions':[r for r in self.deployment.ledger.records if r['operation'] in ('application-installation','application-recovery','storage-cleanup')],'installation':self.last_install}
