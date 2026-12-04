"""Shared C policy bindings and durable, bounded host adapters.

No physical APIM executor. Imported records are evidence, not execution authority.
"""
import ctypes as C
import hashlib
import hmac
import json
import os
from pathlib import Path
import re
import secrets
import stat
import time
import uuid

from .native import Native
from .integrity import atomic_json, read_json

STATES = ('preparing','validated','authorized','executing','verifying','completed','failed','indeterminate','recovering','restored','reconciled')
ACTIVITIES = ('passive-view','configuration','active-diagnostics','routine','undo','audio','storage','install','layout','developer')

class Partition(C.Structure):
    _fields_ = [(k,C.c_uint64) for k in ('total','available','minimum_free','recovery_reserve')] + [(k,C.c_int) for k in ('writable','policy_qualified')]
class Budget(C.Structure):
    _fields_ = [(k,C.c_uint64) for k in ('compressed','installed','extraction','existing','rollback','journal','overhead','runtime')] + [('external_staging',C.c_int)]

class Policies:
    def __init__(self):
        self.lib=Native().lib
        self.lib.ss_storage_preflight.argtypes=[C.POINTER(Partition),C.POINTER(Budget),C.POINTER(C.c_uint64),C.POINTER(C.c_uint64)]
        self.lib.ss_cleanup_eligible.argtypes=[C.c_int]*7
        self.lib.ss_change_transition.argtypes=[C.c_int]*7
        self.lib.ss_undo_eligible.argtypes=[C.c_int]*7
        self.lib.ss_security_operation.argtypes=[C.c_char_p,C.c_int]
        self.lib.ss_security_operation.restype=C.c_int
        self.lib.ss_security_feature.argtypes=[C.c_char_p]
        self.lib.ss_security_feature.restype=C.c_int
    def operation(self,operation,*,simulated=True):
        # A definition/classification label cannot register an executor. Strict
        # spelling also prevents C-string NUL truncation and coercion bypasses.
        return simulated is True and isinstance(operation,str) and re.fullmatch(r'[a-z][a-z0-9-]{0,79}',operation) is not None and self.lib.ss_security_operation(operation.encode('ascii'),1)==1
    def feature(self,feature):
        return isinstance(feature,str) and re.fullmatch(r'[a-z][a-z0-9_]{0,79}',feature) is not None and self.lib.ss_security_feature(feature.encode('ascii'))==1
    def storage(self, partition, budget):
        for data in (partition,budget):
            if any(type(v) not in (int,bool) or v<0 or v>2**64-1 for v in data.values()):raise ValueError('Invalid storage measurement')
        p,b=Partition(**partition),Budget(**budget);peak=C.c_uint64();remaining=C.c_uint64()
        allowed=bool(self.lib.ss_storage_preflight(C.byref(p),C.byref(b),C.byref(peak),C.byref(remaining)))
        return {'allowed':allowed,'peak_required_bytes':peak.value,'remaining_after_reserves':remaining.value,'measured_available':p.available}
    def transition(self, before, after, *, durable=False, authorized=False, storage=False, motion=False, health=False):
        if not self.lib.ss_change_transition(STATES.index(before),STATES.index(after),durable,authorized,storage,motion,health):raise ValueError('Shared transaction engine rejected transition')
    def undo(self, **facts):
        keys=('reversible','identity','firmware','values','dependencies','undone','unresolved')
        return bool(self.lib.ss_undo_eligible(*(facts[k] is True for k in keys)))

def canonical(value):return json.dumps(value,sort_keys=True,separators=(',',':'),allow_nan=False).encode()
def sha(value):return hashlib.sha256(canonical(value)).hexdigest()

def private_root(root):
    root=Path(root).absolute()
    if any(p.is_symlink() and str(p) not in ('/var','/tmp') for p in (root,*root.parents)):raise ValueError('Symlinked assurance storage')
    root=root.resolve()
    root.mkdir(parents=True,exist_ok=True,mode=0o700)
    # Repeated chmod emits native attribute events even when the mode is already
    # correct. Provider monitoring must not trigger its own refresh forever.
    if stat.S_IMODE(root.stat().st_mode)!=0o700:root.chmod(0o700)
    return root

def bounded_read(path,limit=1048576):
    path=Path(path)
    if any(p.is_symlink() and str(p) not in ('/var','/tmp') for p in path.parents):raise ValueError('Symlinked record parent')
    fd=os.open(path,os.O_RDONLY|os.O_NOFOLLOW|os.O_NONBLOCK)
    with os.fdopen(fd,'rb') as f:
        if not stat.S_ISREG(os.fstat(f.fileno()).st_mode):raise ValueError('Not a regular record')
        raw=f.read(limit+1)
    if len(raw)>limit:raise ValueError('Record limit exceeded')
    from .integrity import unique_object
    return json.loads(raw,object_pairs_hook=unique_object,parse_constant=lambda _: (_ for _ in ()).throw(ValueError('Nonfinite value')))

class Ledger:
    """HMAC integrity, fsync-before-dispatch and fixed capacity. Never prunes recovery.

    The application coordinator serializes operations. HMAC authenticates locally
    authored plans to this host, not to a radio; no target key is provisioned.
    """
    def __init__(self, root):
        self.root=private_root(root);self.policy=Policies();key=self.root/'host.key'
        try:
            fd=os.open(key,os.O_WRONLY|os.O_CREAT|os.O_EXCL|os.O_NOFOLLOW,0o600)
            with os.fdopen(fd,'wb') as f:f.write(secrets.token_bytes(32));f.flush();os.fsync(f.fileno())
        except FileExistsError:pass
        fd=os.open(key,os.O_RDONLY|os.O_NOFOLLOW)
        with os.fdopen(fd,'rb') as f:self.key=f.read(33)
        if len(self.key)!=32:raise ValueError('Invalid host integrity key')
        self.path=self.root/'transactions.json'
        if not self.path.exists():self._write([])
        self.records=self._read()
        self._bindings={id(row):self._binding(row) for row in self.records}
    @staticmethod
    def _binding(row):
        # These are immutable dispatch facts. State, observations and history
        # may advance; relabeling an existing row must not confer new authority.
        return sha({k:row.get(k) for k in ('id','operation','simulated','target','module','hardware','firmware','before','intended','resources','dependencies','recovery','reversibility','related')})
    def _validate_operation(self,row):
        if not isinstance(row,dict) or not self.policy.operation(row.get('operation'),simulated=row.get('simulated')):
            raise ValueError('Shared security registry rejects this operation or execution mode')
        if row['operation']=='configuration':
            before,intended=row.get('before'),row.get('intended')
            if not isinstance(before,dict) or not isinstance(intended,dict) or not before or set(before)!=set(intended) or not all(self.policy.feature(k) for k in before):
                raise ValueError('Shared security registry rejects unknown or protected configuration fields')
    def _check_record(self,row,*,detached=False):
        self._validate_operation(row)
        registered=next((r for r in self.records if r is row or (detached and r.get('id')==row.get('id'))),None)
        if registered is None or self._bindings.get(id(registered))!=self._binding(registered) or self._binding(row)!=self._binding(registered):
            raise ValueError('Transaction is foreign, altered or relabeled')
        cursor=registered;seen={id(cursor)}
        while cursor.get('related') is not None:
            source=next((r for r in self.records if r.get('id')==cursor['related']),None)
            if source is None or id(source) in seen or len(seen)>=256 or self._bindings.get(id(source))!=self._binding(source):
                raise ValueError('Recovery or undo references an unknown or altered transaction')
            self._validate_operation(source)
            if any(source[k]!=cursor[k] for k in ('target','module','firmware')):raise ValueError('Recovery or undo target mismatch')
            seen.add(id(source));cursor=source
        return registered
    def sign(self,value):return hmac.new(self.key,canonical(value),hashlib.sha256).hexdigest()
    def _read(self):
        envelope=bounded_read(self.path,4*1024*1024)
        if set(envelope)!={'records','hmac'} or not hmac.compare_digest(self.sign(envelope['records']),envelope['hmac']):raise ValueError('Transaction integrity failure')
        rows=envelope['records']
        if not isinstance(rows,list) or len(rows)>256:raise ValueError('Transaction capacity exceeded')
        return rows
    def _write(self,records):
        if len(records)>256 or len(canonical(records))>3*1024*1024:raise ValueError('Recovery capacity exhausted; archive and review, never delete unresolved records')
        envelope={'records':records,'hmac':self.sign(records)}
        if len(json.dumps(envelope,indent=2,sort_keys=True).encode())+1>4*1024*1024:raise ValueError('Serialized journal capacity exceeded; preserve unresolved recovery')
        atomic_json(self.path,envelope)
    def create(self, *, target, module, firmware, operation, before, intended, resources=None, dependencies=None, recovery='previous-scoped-values', reversible='reversible', simulated=True, related=None):
        if not self.policy.operation(operation,simulated=simulated):raise ValueError('Shared security registry rejects this operation or execution mode')
        if len(self.records)>=256:raise ValueError('Journal full; unresolved records are preserved')
        if any(r['state'] in ('executing','verifying','indeterminate','recovering') for r in self.records):raise ValueError('Reconciliation required before another mutation')
        row={'id':str(uuid.uuid4()),'timestamp':time.time(),'clock_confidence':'host-wall-clock-unverified','target':target,'module':module,'hardware':'authored-fixture','firmware':firmware,'operation':operation,'description':operation.replace('-',' '),'before':before,'intended':intended,'resources':resources or [],'dependencies':dependencies or {},'operating_state':{},'authorization':False,'recovery':recovery,'reversibility':reversible,'simulated':True,'state':'preparing','events':[],'related':related,'verification':{},'faults':[]}
        self._validate_operation(row)
        if related is not None:
            source=next((r for r in self.records if r.get('id')==related),None)
            if source is None:raise ValueError('Unknown recovery or undo transaction')
            self._check_record(source)
            if any(source[k]!=row[k] for k in ('target','module','firmware')):raise ValueError('Recovery or undo target mismatch')
        if operation in ('application-recovery','scoped-undo') and related is None:raise ValueError('Recovery or undo requires a registered original transaction')
        if len(canonical(row))>16384:raise ValueError('Compact transaction record limit exceeded')
        self.records.append(row)
        try:self._write(self.records)
        except (ValueError,OSError):self.records.pop();raise
        self._bindings[id(row)]=self._binding(row)
        return row
    def move(self,row,state,**checks):
        self._check_record(row)
        self.policy.transition(row['state'],state,**checks)
        row['events'].append({'from':row['state'],'to':state,'timestamp':time.time()})
        if len(row['events'])>32:raise ValueError('Transaction event bound exceeded')
        row['state']=state
        if checks.get('authorized'):row['authorization']=True
        self._write(self.records)
    def begin(self,row,operating_state):
        self._check_record(row)
        row['operating_state']=operating_state
        self.move(row,'validated');self.move(row,'authorized',authorized=True)
        self.move(row,'executing',durable=True,authorized=True,storage=True,motion=True)
    def finish(self,row,*,readback,communication=True,reboot=True,identity=True,faults=False,startup=True):
        self._check_record(row)
        self.move(row,'verifying')
        health=all((readback,communication,reboot,identity,startup)) and faults is False
        row['verification']={'readback':readback,'communication':communication,'reboot':reboot,'identity':identity,'new_faults':faults,'startup':startup}
        self.move(row,'completed' if health else 'indeterminate',health=health)
    def reconcile(self,row,current):
        self._check_record(row)
        if row['state'] not in ('executing','verifying','indeterminate','recovering'):return row
        if row['state'] in ('executing','verifying','recovering'):self.move(row,'indeterminate')
        row['verification']['reconciled_values']=current
        row['verification']['reconciled_applied']=current==row['intended']
        row['verification']['requires_review']=True
        # Reconciliation is evidence, never retry authority. Explicit separate
        # recovery planning decides what can happen next.
        self._write(self.records);return row
    def eligible(self,row,current,*,target,firmware,dependencies,conditional=False):
        try:self._check_record(row,detached=True)
        except ValueError:return False
        position=next((i for i,r in enumerate(self.records) if r['id']==row['id']),None)
        if position is None:return False
        if any(r['target']==row['target'] and r['module']==row['module'] and set(r['intended'])&set(row['intended']) for r in self.records[position+1:]):return False
        return self.policy.undo(reversible=row['reversibility']=='reversible' or (conditional and row['reversibility']=='conditionally-reversible'),identity=row['target']==target,firmware=row['firmware']==firmware,values=all(current.get(k)==v for k,v in row['intended'].items()),dependencies=row['dependencies']==dependencies,undone=any(r['related']==row['id'] and r['state']=='completed' for r in self.records),unresolved=row['state']!='completed')
    def acknowledge_reconciled(self,row):
        self._check_record(row)
        if row['state']!='indeterminate' or 'reconciled_values' not in row['verification']:raise ValueError('Current state has not been reconciled')
        self.move(row,'reconciled',health=True)
        row['verification']['disposition']='Accepted observed applied state without writing';self._write(self.records)

class SandboxFiles:
    """Qualified host-fixture cleanup; no caller-selected APIM paths/executor."""
    def __init__(self,root,ledger=None):self.root=private_root(root);self.policy=Policies();self.ledger=ledger or Ledger(self.root/".history")
    def cleanup(self,name,expected,*,active=False,unresolved=False,authorized=False,interrupt=False):
        if not authorized or not isinstance(name,str) or '/' in name or not name.startswith('syncscan-temp-') or len(name)>100:raise ValueError('Cleanup authorization/owned filename required')
        before=os.statvfs(self.root).f_bavail*os.statvfs(self.root).f_frsize
        rootfd=os.open(self.root,os.O_RDONLY|os.O_NOFOLLOW)
        try:
            fd=os.open(name,os.O_RDONLY|os.O_NOFOLLOW|os.O_NONBLOCK,dir_fd=rootfd)
            with os.fdopen(fd,'rb') as f:
                info=os.fstat(f.fileno())
                if not self.policy.lib.ss_cleanup_eligible(1,1,stat.S_ISREG(info.st_mode),0,active,unresolved,1) or info.st_nlink!=1 or info.st_size>1048576:raise ValueError('Protected or active temporary file')
                raw=f.read(1048577)
            if hashlib.sha256(raw).hexdigest()!=expected:raise ValueError('File identity mismatch')
            current=os.stat(name,dir_fd=rootfd,follow_symlinks=False)
            if (current.st_ino,current.st_dev,current.st_size,current.st_mtime_ns)!=(info.st_ino,info.st_dev,info.st_size,info.st_mtime_ns):raise ValueError('File changed')
            row=self.ledger.create(target='host-owned-temporary-fixture',module='storage',firmware='fixture-v1',operation='storage-cleanup',before={'name':name,'sha256':expected,'bytes':info.st_size},intended={'absent':name},resources=[name],recovery='disposable-owned-temporary-only',reversible='irreversible')
            self.ledger.begin(row,{'active':False,'identity_verified':True})
            if interrupt:
                self.ledger.move(row,'indeterminate');raise OSError('Injected interruption before deletion')
            os.unlink(name,dir_fd=rootfd);os.fsync(rootfd)
            self.ledger.finish(row,readback=not (self.root/name).exists())
        finally:os.close(rootfd)
        after=os.statvfs(self.root).f_bavail*os.statvfs(self.root).f_frsize
        return {'before_available':before,'after_available':after,'measured_recovered':after-before,'file_bytes':len(raw),'simulated':True}

class BoundedLog:
    def __init__(self,root,max_bytes=32768,files=3):
        self.root=private_root(root);self.maximum=max_bytes;self.files=files;self.verbose_until=0
        if not 1024<=max_bytes<=65536 or not 1<=files<=4:raise ValueError('Log bounds rejected')
    def verbose(self,now,seconds):
        if not 0<seconds<=300:raise ValueError('Verbose logging is limited to five minutes')
        self.verbose_until=now+seconds
    def append(self,text,now,verbose=False):
        if verbose and now>=self.verbose_until:return False
        raw=(text+'\n').encode()[:1024];path=self.root/'runtime.log'
        if path.exists() and (path.is_symlink() or path.stat().st_size+len(raw)>self.maximum):
            if path.is_symlink():raise ValueError('Symlinked log')
            for existing in self.root.glob('runtime*.log'):
                if existing.is_symlink() or not existing.is_file():raise ValueError('Unsafe rotation entry')
            if self.files==1:
                fd=os.open(path,os.O_WRONLY|os.O_TRUNC|os.O_NOFOLLOW);os.close(fd)
            for i in range(self.files-1,0,-1):
                src=self.root/('runtime.log' if i==1 else f'runtime.{i-1}.log');dst=self.root/f'runtime.{i}.log'
                if dst.is_symlink():raise ValueError('Symlinked rotation')
                if src.exists():os.replace(src,dst)
        fd=os.open(path,os.O_WRONLY|os.O_CREAT|os.O_APPEND|os.O_NOFOLLOW,0o600)
        with os.fdopen(fd,'ab') as f:f.write(raw)
        return True


def inventory_owned_directory(root,limit=128):
    """Bounded, shallow metadata inventory for explicitly scoped owned storage.

    Never traverse symlinks, read content, or recursively sweep a factory tree.
    A target adapter must supply qualified scopes before this is used there.
    """
    if type(limit) is not int or not 1<=limit<=256:raise ValueError('Inventory bound rejected')
    root=private_root(root);entries=[];total=0
    with os.scandir(root) as stream:
        for entry in stream:
            if len(entries)>=limit:return {'entries':entries,'apparent_bytes':total,'complete':False,'reason':'entry limit reached'}
            info=entry.stat(follow_symlinks=False)
            regular=stat.S_ISREG(info.st_mode)
            size=info.st_size if regular else 0;total+=size
            entries.append({'name':entry.name,'bytes':size,'regular':regular,'symlink':stat.S_ISLNK(info.st_mode),'mtime_ns':info.st_mtime_ns,'removable':False,'active':'unknown'})
    return {'entries':sorted(entries,key=lambda e:e['bytes'],reverse=True),'apparent_bytes':total,'complete':True,'measured_recoverable_bytes':None}
