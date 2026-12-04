"""Recovery-first isolated deployment adapter and non-mutating Rescue media.

The filesystem executor is restricted to a private host simulation directory.
No physical radio executor, factory path or module write is provided.
"""
import hashlib
import json
import os
from pathlib import Path
import uuid
from .assurance import Ledger, Policies, bounded_read, canonical, private_root
from .integrity import atomic_json, cksum

class FixtureDeployment:
    def __init__(self,root,target='SIM-APIM',firmware='SIM-QNX',ledger=None):
        self.root=private_root(root);self.target=target;self.firmware=firmware
        self.ledger=ledger or Ledger(self.root/'recovery');self.active=self.root/'active.json'
    def recovery_candidate(self):
        """Resolve explicit recovery from the authenticated journal after restart.

        This selects evidence only. It neither restores on startup nor guesses
        across targets, unrelated pending work or installation generations.
        """
        pending=[r for r in self.ledger.records if r['state'] in ('executing','verifying','indeterminate','recovering')]
        if len(pending)>1:raise ValueError('Multiple unresolved transactions require recovery review')
        if pending:
            row=pending[0]
            if row['operation']=='application-recovery':
                row=next((r for r in self.ledger.records if r['id']==row['related']),None)
            elif row['operation']!='application-installation':return None
        else:
            row=next((r for r in reversed(self.ledger.records) if r['operation']=='application-installation' and r['target']==self.target and r['firmware']==self.firmware),None)
        if row is None:return None
        self.ledger._check_record(row)
        if (row['operation']!='application-installation' or row['target']!=self.target or row['firmware']!=self.firmware
                or row['module']!='SIM-APIM' or row['simulated'] is not True
                or row['resources']!=['active.json'] or row['recovery']!='signed-version-pointer'):
            return None
        return row
    def healthy(self,version):
        return version=={'version':None,'sha256':None} or any(r['target']==self.target and r['firmware']==self.firmware and r['operation']=='application-installation' and r['intended']==version and r['state']=='completed' and all(r['verification'].get(k) is True for k in ('readback','communication','reboot','identity','startup')) and r['verification'].get('new_faults') is False for r in self.ledger.records)
    def install(self,content,partition,budget,*,authorized,parked,fault=None):
        if authorized is not True or parked is not True:raise ValueError('Authorized verified Park required')
        if not isinstance(content,bytes) or len(content)>65536:raise ValueError('Bounded fixture payload required')
        if not Policies().storage(partition,budget)['allowed']:raise ValueError('Peak partition budget refused')
        old=bounded_read(self.active) if self.active.exists() else {'version':None,'sha256':None}
        if not self.healthy(old):raise ValueError('Existing installation is not a verified healthy rollback baseline')
        version=str(uuid.uuid4());new={'version':version,'sha256':hashlib.sha256(content).hexdigest()}
        row=self.ledger.create(target=self.target,module='SIM-APIM',firmware=self.firmware,operation='application-installation',before=old,intended=new,resources=['active.json'],dependencies={'runtime':'synthetic-v1'},recovery='signed-version-pointer',reversible='reversible')
        self.ledger.begin(row,{'park_verified':True,'storage':partition})
        if fault=='disconnect':self.ledger.move(row,'indeterminate');return row
        version_file=self.root/(version+'.bin')
        fd=os.open(version_file,os.O_WRONLY|os.O_CREAT|os.O_EXCL|os.O_NOFOLLOW,0o600)
        with os.fdopen(fd,'wb') as f:
            if fault=='storage-exhaustion':f.write(content[:1]);f.flush();os.fsync(f.fileno());self.ledger.move(row,'indeterminate');return row
            f.write(content);f.flush();os.fsync(f.fileno())
        if fault=='interrupted-replacement':self.ledger.move(row,'indeterminate');return row
        atomic_json(self.active,new)
        matches=bounded_read(self.active)==new and hashlib.sha256(version_file.read_bytes()).hexdigest()==new['sha256']
        self.ledger.finish(row,readback=matches and fault!='readback',reboot=fault!='reboot',startup=fault not in ('startup','dependency','factory-interface'),faults=fault=='new-dtc')
        return row
    def manifest(self,row):
        if row['target']!=self.target or row['firmware']!=self.firmware:raise ValueError('Recovery identity mismatch')
        body={'schema_version':1,'kind':'syncscan-fixture-recovery','transaction':row['id'],'target':self.target,'firmware':self.firmware,'action':'restore-version-pointer','before':row['before'],'intended':row['intended']}
        return {'body':body,'hmac':self.ledger.sign(body)}
    def restore(self,manifest,*,authorized,parked,interrupt=False):
        import hmac
        if authorized is not True or parked is not True:raise ValueError('Explicit recovery authorization and Park required')
        if set(manifest)!={'body','hmac'} or not hmac.compare_digest(self.ledger.sign(manifest['body']),manifest['hmac']):raise ValueError('Recovery authentication failed')
        b=manifest['body']
        if b.get('kind')!='syncscan-fixture-recovery' or b.get('target')!=self.target or b.get('firmware')!=self.firmware or b.get('action')!='restore-version-pointer':raise ValueError('Unsupported recovery target/action')
        original=next((r for r in self.ledger.records if r['id']==b['transaction']),None)
        if original is None or self.manifest(original)!=manifest:raise ValueError('Unknown or altered transaction')
        related=next((r for r in self.ledger.records if r['related']==original['id'] and r['operation']=='application-recovery' and r['state']=='completed'),None)
        current=bounded_read(self.active) if self.active.exists() else {'version':None,'sha256':None}
        if related:
            if current!=b['before']:raise ValueError('Recovered installation subsequently changed')
            return {'state':'already-restored','transaction':related['id'],'simulated':True}
        if current not in (b['before'],b['intended']):raise ValueError('Intervening installation conflict')
        previous=b['before']
        if not self.healthy(previous):raise ValueError('Recovery baseline health is not verified')
        if previous['version'] is not None:
            version=str(uuid.UUID(previous['version']));path=self.root/(version+'.bin')
            fd=os.open(path,os.O_RDONLY|os.O_NOFOLLOW|os.O_NONBLOCK)
            with os.fdopen(fd,'rb') as f:
                import stat
                info=os.fstat(f.fileno())
                if not stat.S_ISREG(info.st_mode) or info.st_size>65536:raise ValueError('Recovery payload size/type rejected')
                raw=f.read(65537)
            if hashlib.sha256(raw).hexdigest()!=previous['sha256']:raise ValueError('Known-good recovery file missing or corrupt')
        # Reconcile an interrupted install before creating its own recovery record.
        for row in self.ledger.records:
            if row['state'] in ('executing','verifying','indeterminate','recovering'):
                if row['id']!=original['id'] and not (row['related']==original['id'] and row['operation']=='application-recovery'):raise ValueError('Unrelated recovery pending')
                self.ledger.reconcile(row,current);self.ledger.acknowledge_reconciled(row)
        usage=os.statvfs(self.root)
        partition={'total':usage.f_blocks*usage.f_frsize,'available':usage.f_bavail*usage.f_frsize,'minimum_free':0,'recovery_reserve':0,'writable':1,'policy_qualified':1}
        if not Policies().storage(partition,{'installed':4096,'journal':4*1048576})['allowed']:raise ValueError('Host fixture recovery capacity unavailable')
        row=self.ledger.create(target=self.target,module='SIM-APIM',firmware=self.firmware,operation='application-recovery' ,before=current,intended=previous,related=original['id'])
        self.ledger.begin(row,{'park_verified':True})
        if interrupt:self.ledger.move(row,'indeterminate');return {'state':'recovery-required','transaction':row['id'],'simulated':True}
        atomic_json(self.active,previous)
        self.ledger.finish(row,readback=bounded_read(self.active)==previous)
        return {'state':'restored','transaction':row['id'],'simulated':True}


def rescue_payload(profile):
    """Independent FMods entry point exports a refusal receipt, never restores.

    This deliberately cannot execute imported paths, commands or backups. A
    matching authenticated target executor is a prerequisite to future restore.
    """
    profile=str(uuid.UUID(profile));collection=str(uuid.uuid4());package=str(uuid.uuid4())
    script='''#!/bin/sh
set -eu
umask 077
[ "$(uname -s)" = QNX ] || exit 64
HERE=$(CDPATH= cd -- "$(dirname "$0")" && pwd -P)
case "$HERE" in /fs/usb[0-9]/SyncMyMod) ;; *) exit 65;; esac
[ ! -L "$HERE/Rescue-results" ] || exit 66
[ ! -e "$HERE/Rescue-results" ] || exit 0
mkdir "$HERE/Rescue-results"
printf '%s\\n' 'SyncScan Rescue: restoration unavailable; target compatibility and independent executor are not qualified.' > "$HERE/Rescue-results/result.txt"
cksum "$HERE/Rescue-results/result.txt" > "$HERE/Rescue-results/cksum.txt"
sync
exit 0
'''.encode()
    # cksum embeds the launch path; importer validates numeric checksum/size only
    # against its own fixed filename, never treats the embedded path as authority.
    files={'DONTINDX.MSA':b'','SyncMyMod/autoinstall.sh':script}
    manifest={'schema_version':2,'kind':'syncscan-rescue-audit-package','version':'0.4.0','profile_id':profile,'collection_id':collection,'package_id':package,'physical_restore_enabled':False,'actions':['export-unqualified-recovery-receipt'],'files':{n:hashlib.sha256(v).hexdigest() for n,v in files.items()}}
    files['SyncMyMod/SyncScan-package.json']=(json.dumps(manifest,indent=2,sort_keys=True)+'\n').encode()
    return files,manifest


def rescue_result(folder):
    folder=Path(folder)
    if folder.is_symlink() or any(p.is_symlink() and str(p) not in ('/var','/tmp') for p in folder.parents):raise ValueError('Symlinked rescue evidence')
    names=set()
    with os.scandir(folder) as entries:
        for entry in entries:
            if entry.name not in ('result.txt','cksum.txt') or len(names)>=2:raise ValueError('Unexpected rescue entry')
            names.add(entry.name)
    if names!={'result.txt','cksum.txt'}:raise ValueError('Incomplete rescue result')
    blobs={}
    for name in ('result.txt','cksum.txt'):
        path=folder/name
        fd=os.open(path,os.O_RDONLY|os.O_NOFOLLOW|os.O_NONBLOCK)
        with os.fdopen(fd,'rb') as f:
            import stat
            if not stat.S_ISREG(os.fstat(f.fileno()).st_mode):raise ValueError('Nonregular recovery result')
            blobs[name]=f.read(4097)
        if len(blobs[name])>4096:raise ValueError('Rescue result exceeds limit')
    parts=blobs['cksum.txt'].split()
    if len(parts)!=3 or parts[:2]!=[str(cksum(blobs['result.txt'])).encode(),str(len(blobs['result.txt'])).encode()]:raise ValueError('Rescue result integrity failed')
    expected=b'SyncScan Rescue: restoration unavailable; target compatibility and independent executor are not qualified.\n'
    if blobs['result.txt']!=expected:raise ValueError('Unsupported rescue result: no hardware success can be inferred')
    return blobs
