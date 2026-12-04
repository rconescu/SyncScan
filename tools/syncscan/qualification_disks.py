"""Strictly isolated, explicitly owned virtual-media adapter for native UI QA.

No device selector or physical-drive escape exists. Every mutating boundary
requires hdiutil to map our fixed private image to a positively virtual disk.
Normal Manager never instantiates this adapter.
"""
import hashlib
import os
from pathlib import Path
import plistlib
import re
import subprocess
import tempfile
from .manager_disks import MacDisks, DiskError, guard


def private_temporary_root():
    # Bundled GUI workers intentionally do not inherit shell TMPDIR. Use the
    # OS-provided per-user directory rather than an environment-dependent path.
    # _CS_DARWIN_USER_TEMP_DIR in Apple unistd.h. The bundled CPython
    # supports its numeric constant but omits the symbolic mapping.
    try: return Path(os.confstr(65537)).resolve()
    except (OSError,ValueError,AttributeError): return Path(tempfile.gettempdir()).resolve()


class QualificationDisks(MacDisks):
    def __init__(self,home):
        self.home=Path(home).resolve()
        if (self.home.parent!=private_temporary_root() or not re.fullmatch(r'SyncScan-UIQA-[a-f0-9-]{36}',self.home.name)
                or self.home.stat().st_uid!=os.getuid() or (self.home.stat().st_mode&0o777)!=0o700):
            raise DiskError('An owned private UI qualification home is required')
        self.image=self.home/'owned-usb.dmg'
        if self.image.is_symlink() or not self.image.is_file():raise DiskError('Owned qualification image is missing')
    def mapping(self):
        images=plistlib.loads(self.run(['/usr/bin/hdiutil','info','-plist']))['images']
        found=[i for i in images if Path(i.get('image-path','')).resolve()==self.image]
        if not found:return None
        if len(found)!=1:raise DiskError('Ambiguous owned image')
        whole=next((e['dev-entry'] for e in found[0]['system-entities'] if re.fullmatch(r'/dev/disk[0-9]+',e.get('dev-entry',''))),None)
        if not whole:raise DiskError('Owned image whole disk unavailable')
        # This explicitly owned virtual image uses diskutil's own positive
        # virtual classification, independently of production native metadata.
        info=plistlib.loads(self.run(['/usr/sbin/diskutil','info','-plist',whole]))
        if info.get('VirtualOrPhysical')!='Virtual' or info.get('BusProtocol')!='Disk Image':raise DiskError('Physical devices are forbidden in UI qualification')
        return info
    def snapshot(self,device):
        info=self.mapping()
        if info is None or info['DeviceIdentifier']!=device:raise DiskError('Owned image was removed or changed')
        row=self.plist(['list','-plist',device])['AllDisksAndPartitions'][0]
        volumes=[]
        for p in row.get('Partitions',[]):
            if p.get('Content')!='EFI':volumes.append(self.volume(p['DeviceIdentifier']))
        if not volumes:volumes=[{'device':device,'name':'Blank disposable image','mount':None,'filesystem':'unformatted','fat32':False,'writable':True,'free':0,'uuid':None}]
        return {'device':device,'registry_id':self.image.stat().st_ino,'tree_path':'OwnedQualificationImage:'+str(self.image),
                'capacity':info.get('TotalSize',info.get('Size',0)),'media_name':'DISPOSABLE TEST IMAGE','model':'Owned 128 MB disk image',
                'manufacturer':'SyncScan qualification','protocol':'USB','internal':False,'physical':True,'writable':True,
                'ejectable':True,'protected':False,'inventory_complete':True,'scheme':info.get('Content','Unpartitioned'),
                'volumes':volumes,'qualification_only':True}
    def list(self):
        info=self.mapping()
        if info is None:return []
        d=self.snapshot(info['DeviceIdentifier']);d.update(eligible=True,fingerprint=guard(d));return [d]
    def format(self,device,expected,filesystem='FAT32'):
        if filesystem not in ('FAT32','ExFAT'):raise DiskError('Unsupported test filesystem')
        guard(self.snapshot(device),expected)
        # Revalidation is immediately before erase, with no caller-supplied path.
        self.mapping()
        self.run(['/usr/sbin/diskutil','eraseDisk',filesystem,'SSUIQA','MBRFormat',device],timeout=120)
    def eject(self,device,expected):
        guard(self.snapshot(device),expected);self.mapping()
        self.run(['/usr/bin/hdiutil','detach','/dev/'+device])
    def attach(self):
        if self.mapping() is None:self.run(['/usr/bin/hdiutil','attach','-nobrowse','-plist',str(self.image)])


def create():
    import uuid
    home=private_temporary_root()/('SyncScan-UIQA-'+str(uuid.uuid4()));home.mkdir(mode=0o700)
    image=home/'owned-usb.dmg'
    subprocess.run(['/usr/bin/hdiutil','create','-size','128m','-layout','NONE','-type','UDIF',str(image)],check=True,capture_output=True)
    subprocess.run(['/usr/bin/hdiutil','attach','-nomount','-plist',str(image)],check=True,capture_output=True)
    (home/'repository/.git').mkdir(parents=True)
    return home
