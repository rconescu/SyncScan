#!/usr/bin/env python3
"""Owned Mac disk-image rehearsal. Never accepts an external device argument."""
import json
import hashlib
import plistlib
from pathlib import Path
import re
import subprocess
import sys
import tempfile
import time
sys.path.insert(0, str(Path(__file__).resolve().parents[1]/'tests'))
from test_manager import FakeDisks, fixture_v2
from syncscan.manager import Manager
from syncscan.manager_disks import DiskError, guard
from syncscan.integrity import atomic_json
from syncscan.package import ROOT
from syncscan.discovery import validate_run


def inputs():
    names=('tools/qualify_discovery.py','tests/test_manager.py','tools/syncscan/manager.py',
           'tools/syncscan/manager_package.py','tools/syncscan/manager_disks.py',
           'tools/syncscan/discovery.py','tools/syncscan/discovery_v2.py',
           'tools/syncscan/integrity.py','tools/syncscan/post_discovery.py','tools/syncscan/digital_twin.py')
    paths=[ROOT/n for n in names]+[p for p in (ROOT/'discovery/manager').rglob('*') if p.is_file()]
    return {str(p.relative_to(ROOT)):hashlib.sha256(p.read_bytes()).hexdigest() for p in sorted(paths)}


def command(args):
    r=subprocess.run(args, capture_output=True, timeout=120)
    if r.returncode:raise RuntimeError('Owned-image operation failed: '+r.stderr.decode(errors='replace')[-1500:])
    return r.stdout


class OwnedImage(FakeDisks):
    """Test-only adapter. Production eligibility continues to reject images."""
    def __init__(self, folder):
        super().__init__(folder/'blank', filesystem='unformatted')
        self.image=folder/'owned-discovery.dmg';self.whole=None;self.formatted=False
        command(['/usr/bin/hdiutil','create','-size','128m','-layout','NONE','-type','UDIF',str(self.image)])
        self.attach()
    def attach(self):
        r=plistlib.loads(command(['/usr/bin/hdiutil','attach','-nobrowse' if self.formatted else '-nomount','-plist',str(self.image)]))
        entities=r['system-entities']
        self.whole=next(e['dev-entry'] for e in entities if re.fullmatch(r'/dev/disk[0-9]+',e.get('dev-entry','')))
        self.ejected=False
        mounts=[e['mount-point'] for e in entities if e.get('mount-point')]
        if mounts:self.root=Path(mounts[0]);self.disk['volumes'][0]['mount']=str(self.root)
        self.owned()
    def owned(self):
        # Authority is only the newly created image AND exact hdiutil mapping.
        images=plistlib.loads(command(['/usr/bin/hdiutil','info','-plist']))['images']
        found=[i for i in images if Path(i.get('image-path','')).resolve()==self.image.resolve()]
        if len(found)!=1 or not any(e.get('dev-entry')==self.whole for e in found[0]['system-entities']):
            raise RuntimeError('Owned disk-image identity changed; refusing mutation')
        info=plistlib.loads(command(['/usr/sbin/diskutil','info','-plist',self.whole]))
        if info.get('VirtualOrPhysical')!='Virtual' or info.get('BusProtocol')!='Disk Image':
            raise RuntimeError('Disposable image must be positively identified as virtual')
    def format(self,device,expected):
        guard(self.snapshot(device),expected);self.owned()
        command(['/usr/sbin/diskutil','eraseDisk','FAT32','SSREHEARSAL','MBRFormat',self.whole])
        r=plistlib.loads(command(['/usr/sbin/diskutil','list','-plist',self.whole]))
        parts=r['AllDisksAndPartitions'][0]['Partitions']
        part=next(p for p in parts if p.get('MountPoint'))
        info=plistlib.loads(command(['/usr/sbin/diskutil','info','-plist',part['DeviceIdentifier']]))
        if info.get('FilesystemType')!='msdos' or 'FAT32' not in info.get('FilesystemName','').replace(' ','').upper():
            raise RuntimeError('Owned image formatting did not establish FAT32')
        self.root=Path(info['MountPoint']);self.disk['volumes'][0].update(mount=str(self.root),filesystem='msdos',fat32=True)
        self.formatted=True
        self.calls.append('format')
    def flush(self):
        self.owned();command(['/bin/sync']);self.calls.append('flush')
    def eject(self,device,expected):
        guard(self.snapshot(device),expected);self.owned()
        command(['/usr/bin/hdiutil','detach',self.whole]);self.whole=None
        self.calls.append('eject');self.ejected=True
    def close(self):
        if self.whole:
            self.owned();command(['/usr/bin/hdiutil','detach',self.whole]);self.whole=None


def main():
    before=inputs()
    started=time.monotonic();receipt={'kind':'owned-disk-image-discovery-rehearsal','release':'0.7.0','package_version':'0.5.1','physical_hardware':False,'qnx_executed':False,'actual_fmods_executed':False,'owner_usb_erased':False,'checks':[]}
    with tempfile.TemporaryDirectory(prefix='syncscan-owned-discovery-') as folder:
        folder=Path(folder).resolve();disk=OwnedImage(folder);manager=None
        try:
            manager=Manager(folder/'support',folder/'repository',disks=disk)
            (folder/'repository/.git').mkdir(parents=True)
            profile=manager.profiles()[0]['id']
            plan=manager.plan('disk99',profile,housekeeping_authorized=True)
            try:manager.prepare(plan['id'],housekeeping_authorized=True)
            except DiskError:pass
            else:raise RuntimeError('Unapproved formatting was accepted')
            if disk.calls:raise RuntimeError('Canceled authorization mutated storage')
            receipt['checks'].append('Blank/incompatible media and formatting cancellation: no writes')
            result=manager.prepare(plan['id'],erase_authorized=True,housekeeping_authorized=True)
            if result.get('ready') is not True or not disk.ejected:raise RuntimeError('Preparation did not verify/eject')
            receipt['checks'].append('Explicit authorization: actual owned-image MBR/FAT32 format, production copy/verify/flush and detach')
            disk.attach()
            package=json.loads((disk.root/'SyncMyMod/SyncScan-package.json').read_text())
            run,_,ram=fixture_v2(folder/'guest-adapter',identifiers=(profile,package['collection_id'],package['package_id']),inventory=True,volume=disk.root,shell='/bin/ksh')
            receipt['checks'].append('Actual production collector under host Korn shell with isolated synthetic QNX/graphics adapters; verified partial completion')
            print('Owned image result entries:', [p.name for p in run.parent.iterdir()], flush=True)
            results=manager.auto_import()
            if len(results)!=1 or results[0]['state']!='partial' or results[0]['profile']!=profile:raise RuntimeError('Return import failed')
            original=(run/'CHECKSUMS.cksum').read_bytes()
            if not manager.auto_import()[0].get('duplicate'):raise RuntimeError('Duplicate was not detected')
            if (run/'CHECKSUMS.cksum').read_bytes()!=original:raise RuntimeError('Import changed source USB')
            handoff=json.loads((folder/'repository/var/manager/development-handoff.json').read_text())
            if not handoff.get('post_discovery',{}).get('tasks'):raise RuntimeError('Prioritized handoff missing')
            twin=manager.digital_twin_report()
            receipt['checks'].append('Automatic return import, association, unchanged source, duplicate protection, private profile, Twin and durable prioritized repository handoff')
            blobs=validate_run(run,_include_data=True)[4]
            receipt['status']='passed';receipt['collection_files_archived']=len(blobs);receipt['collection_bytes']=sum(map(len,blobs.values()))
            receipt['host_appledouble_metadata_excluded_from_archive']=True
            receipt['test_adapter_boundary']='Disk-image operations use an explicit test-only adapter; production physical disk guards are not weakened. Host shell stubs are not QNX/FMods qualification.'
        finally:
            if manager:manager.store.close()
            disk.close()
    receipt['wall_seconds']=round(time.monotonic()-started,3)
    receipt['source_sha256']=before;receipt['sources_unchanged_during_checks']=before==inputs()
    if not receipt['sources_unchanged_during_checks']:raise RuntimeError('Rehearsal sources changed; rerun qualification')
    atomic_json(ROOT/'var/qa/discovery-image-rehearsal.json',receipt)
    print(json.dumps(receipt,indent=2))

if __name__=='__main__':main()
