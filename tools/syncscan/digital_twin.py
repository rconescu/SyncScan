"""Versioned APIM reconstruction plans, shared package references and fidelity evidence.

Metadata never supplies execution authority. Logical partition overlays are not
bootable QNX disks and cannot qualify factory/FMods or physical behavior.
"""
import hashlib
import json
from pathlib import Path
import re
import time
from .assurance import atomic_json, bounded_read, private_root
from .packages import PackageCache, Providers

LEVELS=('application-level-simulation','shared-production-code-execution','compatible-target-abi-execution','genuine-qnx-runtime-execution','partial-apim-hardware-emulation','factory-sync-application-execution','factory-sync-graphical-environment-execution','homebrew-package-execution','apim-subsystem-qualification','physical-hardware-qualification')
PART=re.compile(r'[A-Z0-9]{2,12}-[A-Z0-9]{5,8}-[A-Z0-9]{1,8}')

def short(value,max_length=128):
    if value is None:return None
    if not isinstance(value,str) or len(value)>max_length or any(ord(c)<32 for c in value):raise ValueError('Invalid APIM metadata string')
    return value

def normalize(inputs):
    if not isinstance(inputs,dict):raise ValueError('Replication inputs must be data')
    system=inputs.get('system') or {};apim=inputs.get('apim') or {}
    result={'schema_version':1,'apim':{k:short(apim.get(k)) for k in ('part_number','sync_version','sync_package','cip_version','vip_version')},'system':{k:short(system.get(k)) for k in ('os','release','version','architecture')},'packages':[],'partitions':[],'configuration':{'status':'unavailable; no qualified sanitized current configuration supplied'}}
    for key in ('core_assembly','delivery_assembly','calibration','strategy','sound_configuration','illumination_configuration'):
        if key in apim:result['apim'][key]=short(apim[key])
    if 'reported_ram_bytes' in system:
        ram=system['reported_ram_bytes']
        if type(ram) is not int or not 0<ram<=2**40:raise ValueError('Invalid reported RAM')
        result['system']['reported_ram_bytes']=ram
    if 'reported_vmcu_version' in system:result['system']['reported_vmcu_version']=short(system['reported_vmcu_version'],80)
    abi=system.get('executable_abi')
    if isinstance(abi,dict):result['system']['executable_abi']={k:v for k,v in abi.items() if k in ('class','bits','endianness','machine','machine_name','status','flags','header_bytes','arm_eabi_version') and isinstance(v,(str,int,type(None)))}
    elif isinstance(abi,str):result['system']['executable_abi']=short(abi)
    packages=inputs.get('packages',[])
    if not isinstance(packages,list) or len(packages)>256:raise ValueError('Package inventory limit exceeded')
    seen=set()
    for p in packages:
        if not isinstance(p,dict):raise ValueError('Malformed package observation')
        part=short(p.get('part_number'),48)
        if not part or not PART.fullmatch(part):raise ValueError('Unrecognized package identifier')
        version=short(p.get('exact_version'));identity=(part,version)
        if identity in seen:continue
        seen.add(identity);result['packages'].append({'part_number':part,'exact_version':version,'kind':short(p.get('kind')),'source':short(p.get('source')),'sha256':None,'qualification':'observed metadata; neither authenticity nor execution established'})
    partitions=inputs.get('partitions',[])
    if not isinstance(partitions,list) or len(partitions)>64:raise ValueError('Partition inventory limit exceeded')
    mounts=set()
    for p in partitions:
        if not isinstance(p,dict):raise ValueError('Invalid partition observation')
        mount=p.get('mount') or p.get('name')
        if not isinstance(mount,str) or (mount!='/' and not re.fullmatch(r'/[A-Za-z0-9_./-]{1,96}',mount)) or '..' in mount.split('/') or mount in mounts:raise ValueError('Ambiguous/unsafe partition mount')
        mounts.add(mount);reading=p.get('after') or p.get('before') or p
        measured={}
        for key in ('total_bytes','available_bytes','used_bytes'):
            value=reading.get(key)
            if value is not None and (type(value) is not int or not 0<=value<2**63):raise ValueError('Invalid partition capacity')
            measured[key]=value
        if measured['total_bytes'] is not None and measured['available_bytes'] is not None and measured['available_bytes']>measured['total_bytes']:raise ValueError('Partition available exceeds total')
        result['partitions'].append({'mount':mount,'source':short(reading.get('source')),'filesystem':short(reading.get('filesystem')),'approximate':p.get('approximate') is True or p.get('precision','').startswith('approximate'),**measured})
    result['packages'].sort(key=lambda p:(p['part_number'],p['exact_version'] or ''))
    result['partitions'].sort(key=lambda p:p['mount'])
    if 'partition_observations' in inputs:
        observations=inputs['partition_observations']
        if not isinstance(observations,list) or len(observations)>128:raise ValueError('Partition observation limit exceeded')
        result['partition_observations']=[normalize({'partitions':[p]})['partitions'][0] for p in observations]
    result['homebrew']={k:short(v) for k,v in (inputs.get('homebrew') or {}).items() if k in ('installer_version','tools_version','loader_version','FMODS_TOOLS','FMODS_INSTALLER','CUSTOM_APPS_LOADER') and isinstance(v,(str,type(None)))}
    result['hardware_validated']=False
    return result

class DigitalTwins:
    def __init__(self,home,cache=None):
        self.root=private_root(Path(home)/'digital-twins');self.cache=cache or PackageCache(Path(home)/'package-cache')
    @staticmethod
    def identity(profile,environment,facts):
        return hashlib.sha256(json.dumps({'profile':profile,'environment':environment,'facts':facts},sort_keys=True,separators=(',',':')).encode()).hexdigest()
    def validate(self,value):
        if not isinstance(value,dict) or value.get('schema_version')!=1 or value.get('kind')!='syncscan-apim-replication':raise ValueError('Unsupported replication manifest')
        profile=value.get('vehicle_profile');environment=value.get('environment')
        if not isinstance(profile,str) or not re.fullmatch(r'[A-Za-z0-9_.-]{1,80}',profile) or environment not in ('stock','homebrew'):raise ValueError('Invalid manifest target')
        facts=normalize(value['facts'])
        if value.get('replication_id')!=self.identity(profile,environment,facts) or value.get('id')!=profile+'.'+environment:raise ValueError('Replication facts integrity mismatch')
        exact=[r['package']['id'] for p in facts['packages'] if (r:=self.cache.providers.resolve(p['part_number'],p['exact_version']))['state']=='exact']
        if value.get('required_package_ids')!=exact:raise ValueError('Unverified manifest dependency request')
        return facts
    def build(self,vehicle_profile,vehicle,inputs=None,*,environment='stock',source_id=None,progress=lambda *_:None):
        if not re.fullmatch(r'[A-Za-z0-9_.-]{1,80}',vehicle_profile) or environment not in ('stock','homebrew'):raise ValueError('Invalid Twin profile/environment')
        facts=normalize(inputs or {})
        progress(1,5,'Validating measured APIM facts and independent environment policy')
        identity=self.identity(vehicle_profile,environment,facts)
        name=vehicle_profile+'.'+environment;folder=private_root(self.root/name);path=folder/(identity+'.json')
        if path.exists():
            old=bounded_read(path)
            if old.get('replication_id')!=identity:raise ValueError('Replication manifest integrity mismatch')
            return self.refresh(old)
        if sum(1 for _ in folder.glob('*.json'))>=33:raise ValueError('Twin history limit reached; preserved checkpoints require disposition')
        resolutions=[self.cache.providers.resolve(p['part_number'],p['exact_version']) for p in facts['packages']]
        exact=[r['package']['id'] for r in resolutions if r['state']=='exact']
        plan=self.cache.providers.plan(exact);forecast=self.cache.forecast(plan)
        progress(2,5,'Resolving exact package revisions without substitutions')
        missing=[{'part_number':p['part_number'],'version':p['exact_version'],'status':r['state']} for p,r in zip(facts['packages'],resolutions) if r['state']!='exact']
        missing.extend([{'component':c,'status':'unavailable'} for c in ('licensed-matching-QNX-runtime','matching-target-toolchain','APIM-board-and-CIP-VIP-model','qualified-graphics-audio-Bluetooth-adapters')])
        if not facts['apim']['part_number']:missing.append({'component':'measured-APIM-hardware-identity','status':'discovery-required'})
        if not facts['packages']:missing.append({'component':'installed-package-identity-and-version-inventory','status':'discovery-required'})
        if not facts['partitions']:missing.append({'component':'partition-layout-and-capacity','status':'discovery-required'})
        manifest={'schema_version':1,'kind':'syncscan-apim-replication','replication_id':identity,'id':name,'vehicle_profile':vehicle_profile,'vehicle':short(vehicle),'source_id':short(source_id),'created':time.time(),'environment':environment,'apim':facts['apim'],'sync_version':facts['apim']['sync_version'],'qnx_version':facts['system']['release'],'system':facts['system'],'facts':facts,'packages':resolutions,'required_package_ids':exact,'missing_components':missing,'storage':{'cache_forecast':forecast,'overlay_bytes':0,'virtual_disk_allocated_bytes':0,'layout':'logical-content-map; no bootable filesystem image'},'status':'logical-replication-planned','deployment_ready':False,'fidelity':[{'level':level,'status':'available' if level=='application-level-simulation' else 'not-executed','evidence':[],'limitation':'Application simulation only; target/runtime/physical qualification separate'} for level in LEVELS],'homebrew_execution':'documented contract model only; no actual FMods component executed','capabilities':{'real_qnx':False,'factory_sync':False,'physical_hardware':False,'live_vehicle_io':False},'configuration':facts['configuration']}
        progress(3,5,'Forecasting shared immutable artifacts and bounded partition overlay')
        overlay=private_root(self.cache.root/'overlays'/name)
        VirtualOverlay(self.cache,vehicle_profile,environment)
        overlay_state={'schema_version':1,'kind':'logical-apim-overlay','replication_id':identity,'environment':environment,'partitions':facts['partitions'],'objects':[p['sha256'] for p in plan],'sanitized_configuration':{},'factory_files_modified':False,'host_sharing':False,'networking':False,'host_devices':False,'bootable':False}
        atomic_json(overlay/'layout.json',overlay_state)
        manifest['storage']['overlay_bytes']=(overlay/'layout.json').stat().st_size
        progress(4,5,'Writing reproducible replication manifest and fidelity gates')
        manifest['headless_qualification']=self.qualify(environment)
        atomic_json(path,manifest);atomic_json(folder/'latest.json',{'manifest':path.name,'replication_id':identity})
        self.acquire(manifest,automatic=True)
        progress(5,5,'Logical environment prepared; genuine runtime requirements remain explicit')
        return self.refresh(manifest)
    def load(self,profile,environment):
        name=profile+'.'+environment
        if not re.fullmatch(r'[A-Za-z0-9_.-]{1,96}',name) or environment not in ('stock','homebrew'):raise ValueError('Invalid environment')
        folder=self.root/name
        if not (folder/'latest.json').exists():return None
        index=bounded_read(folder/'latest.json')
        if not re.fullmatch('[a-f0-9]{64}\\.json',index['manifest']):raise ValueError('Invalid replication manifest path')
        value=bounded_read(folder/index['manifest'])
        if value['replication_id']!=index['replication_id']:raise ValueError('Replication identity mismatch')
        return self.refresh(value)
    @staticmethod
    def qualify(environment):
        from .apim_simulation import APIMSimulator
        sim=APIMSimulator(environment=environment)
        try:
            state=sim.step(2);app=state['production_application']
            checks={'no_external_modules':state['modules']==[], 'no_vehicle_network_requests':app['provider_exchanges']==0,
                    'native_APIM_scope':app['apim_only'] is True, 'no_live_execution':state['live_execution'] is False}
            return {'kind':'APIM-only-shared-code-contract','checks':checks,'result':'passed' if all(checks.values()) else 'failed','physical_hardware':False,'qnx_executed':False,'factory_sync_executed':False,'actual_fmods_executed':False}
        finally:sim.close()
    def refresh(self,manifest):
        # Re-evaluate cache state without promoting any claimed runtime fidelity.
        self.validate(manifest)
        value=json.loads(json.dumps(manifest));value['package_progress']={'verified_objects':sum(self.cache.verified(self.cache.providers.packages[i]['sha256']) for i in value['required_package_ids']),'required_objects':len(value['required_package_ids'])}
        value['deployment_ready']=False
        value['capabilities']={'real_qnx':False,'factory_sync':False,'physical_hardware':False,'live_vehicle_io':False}
        value['homebrew_execution']='documented contract model only; no actual FMods component executed'
        # Never trust fidelity/qualification claims in an editable imported manifest.
        receipt=self.qualify(value['environment'])
        value['headless_qualification']=receipt
        value['fidelity']=[{'level':level,'status':'host-contract-passed' if level in LEVELS[:2] and receipt['result']=='passed' else 'not-executed','evidence':['APIM-only-shared-code-contract'] if level in LEVELS[:2] else [],'limitation':'Shared host engine only; not target ABI, QNX, factory, FMods or physical qualification'} for level in LEVELS]
        return value
    def acquire(self,manifest,automatic=False,progress=lambda *_:None):
        self.validate(manifest)
        results=[]
        for package in self.cache.providers.plan(manifest['required_package_ids']):
            try:results.append(self.cache.acquire(package['id'],manifest['id'],progress))
            except (OSError,ValueError) as e:
                results.append({'id':package['id'],'state':'blocked','reason':str(e)})
                if not automatic:continue
        return {'replication_id':manifest['replication_id'],'results':results,'download_is_execution':False,'missing_components':manifest['missing_components']}
    def report(self):
        profiles=[]
        with __import__('os').scandir(self.root) as entries:
            for number,e in enumerate(entries):
                if number>=256:raise ValueError('Twin profile limit exceeded')
                if e.is_symlink() or not e.is_dir(follow_symlinks=False):raise ValueError('Unexpected Twin profile entry')
                index=Path(e.path)/'latest.json'
                if not index.exists():continue
                ref=bounded_read(index)
                if not re.fullmatch('[a-f0-9]{64}\\.json',ref['manifest']):raise ValueError('Unsafe Twin index')
                value=bounded_read(Path(e.path)/ref['manifest'])
                if value.get('replication_id')!=ref.get('replication_id'):raise ValueError('Twin index identity mismatch')
                profiles.append(self.refresh(value))
        return {'profiles':profiles,'providers':[{'id':p['id'],'status':p['status'],'reason':p['authorization']} for p in self.cache.providers.providers.values()],'cache':self.cache.inventory(),'fidelity_levels':list(LEVELS)}

class VirtualOverlay:
    """Bounded virtual-file content map: immutable bases and per-profile deltas.

    Never mounted on the host or exposed as executable guest storage. Metadata
    models COW semantics pending a qualified guest filesystem/block adapter.
    """
    def __init__(self,cache,profile,environment,*,maximum=4*1024*1024):
        if not re.fullmatch(r'[A-Za-z0-9_.-]{1,80}',profile) or environment not in ('stock','homebrew') or type(maximum) is not int or not 0<maximum<=16*1024*1024:raise ValueError('Invalid overlay budget/identity')
        self.cache=cache;self.reference=profile+'.'+environment
        self.root=private_root(cache.root/'overlays'/self.reference);self.path=self.root/'files.json';self.maximum=maximum
        if not self.path.exists():atomic_json(self.path,{'schema_version':1,'base':{},'delta':{}})
    @staticmethod
    def name(name):
        if not isinstance(name,str) or not re.fullmatch(r'/[A-Za-z0-9_. /-]{1,160}',name) or any(p in ('','.', '..') for p in name.split('/')[1:]):raise ValueError('Unsafe virtual path')
        return name
    def _read(self):
        value=bounded_read(self.path)
        if set(value)!={'schema_version','base','delta'} or value['schema_version']!=1 or not isinstance(value['base'],dict) or not isinstance(value['delta'],dict) or len(value['base'])+len(value['delta'])>1024:raise ValueError('Invalid overlay content map')
        for name,sha in [*value['base'].items(),*value['delta'].items()]:
            self.name(name)
            if sha is not None and (not isinstance(sha,str) or not re.fullmatch('[a-f0-9]{64}',sha) or not self.cache.verified(sha)):raise ValueError('Overlay object absent or corrupt')
        return value
    def attach(self,name,sha):
        name=self.name(name)
        with self.cache.lock():
            state=self._read()
            if name in state['base']:raise ValueError('Immutable base mapping already exists')
            self.cache._reference(self.reference,sha)
            state['base'][name]=sha
            if len(state['base'])+len(state['delta'])>1024:raise ValueError('Overlay entry budget exceeded')
            atomic_json(self.path,state)
    def read(self,name):
        name=self.name(name)
        with self.cache.lock():
            state=self._read();sha=state['delta'].get(name,state['base'].get(name))
            if sha is None:raise FileNotFoundError(name)
            path=self.cache.path(sha)
            if path.stat().st_size>self.maximum:raise ValueError('Virtual read exceeds per-file budget')
            return path.read_bytes()
    def write(self,name,raw):
        import os,tempfile
        name=self.name(name)
        if not isinstance(raw,bytes) or len(raw)>self.maximum:raise ValueError('Overlay write exceeds bound')
        with self.cache.lock():
            state=self._read();sha=hashlib.sha256(raw).hexdigest()
            deltas={**state['delta'],name:sha}
            sizes={v:self.cache.path(v).stat().st_size for v in deltas.values() if v is not None and v!=sha}
            if sum(sizes.values())+len(raw)>self.maximum or len(state['base'])+len(deltas)>1024:raise ValueError('Overlay capacity exhausted')
            if not self.cache.forecast([{'sha256':sha,'bytes':len(raw)}])['allowed']:raise ValueError('Shared host cache budget exhausted')
            fd,temp=tempfile.mkstemp(prefix='overlay-',suffix='.part',dir=self.cache.root/'inspection')
            try:
                with os.fdopen(fd,'wb') as stream:stream.write(raw);stream.flush();os.fsync(stream.fileno())
                self.cache._publish(Path(temp),sha,len(raw),{'trust':'untrusted-overlay-data','execution_authority':False})
                self.cache._reference(self.reference,sha)
                state['delta']=deltas;atomic_json(self.path,state)
            finally:Path(temp).unlink(missing_ok=True)
        return {'sha256':sha,'bytes':len(raw),'physical_execution':False}
    def remove(self,name):
        name=self.name(name)
        with self.cache.lock():
            state=self._read()
            if name not in state['base'] and name not in state['delta']:raise FileNotFoundError(name)
            state['delta'][name]=None;atomic_json(self.path,state)
