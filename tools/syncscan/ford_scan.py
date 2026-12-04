"""Unmodified Ford Interrogator media. Download/inspect only; never host-execute."""
import hashlib
import json
import os
from pathlib import Path
import subprocess
import tempfile
import uuid

from .integrity import atomic_json

FILENAME = 'GB5T-14G386-AD_1606255780000.TAR.GZ'
SHA256 = '82fdc86be8006f50b38ab12309bf056c0887fe313693aa3172baf95de0693112'
MD5 = '598534053d4f88cc28b7f36aca0bfa59'
URL = 'https://ivsu.binaries.ford.com/swparts/' + FILENAME
SOURCE = 'https://cyanlabs.net/fhub/sync3/sw-db/?ivsu=GB5T-14G386-AD'
UTILITIES = {
    'AD': {'filename':FILENAME,'sha256':SHA256,'md5':MD5,'bytes':47192},
    'AC': {'filename':'GB5T-14G386-AC_1587495565000.TAR.GZ','sha256':'1172f07d6928c81ff0371744e70f5dbbae7085e1acebd0469fd4ce8dc2d1f053','md5':'1d8a92f839324c96c7a9ad95a2afc39e','bytes':44101}
}

def specification(variant):
    if variant not in UTILITIES:raise ValueError('Unsupported Ford scan utility')
    return UTILITIES[variant]
INSTRUCTIONS = ('Park outdoors, apply the parking brake and leave the engine running. Let SYNC start, then insert this USB. '
                'Ford’s scan utility collects radio information; it does not update SYNC. Follow the radio’s completion message before removing USB. '
                'If no message appears within one minute, or an error appears, stop this attempt: leave USB connected, shut the parked vehicle down normally, '
                'open the driver door and confirm SYNC has fully switched off before retrieving USB. The one-minute limit is an abort limit, not proof of completion. '
                'Return USB to this Mac with Manager open. Do not select Reset or install other utilities to resolve an error.')


def verified(path, variant='AD'):
    spec=specification(variant)
    path = Path(path)
    if path.is_symlink() or not path.is_file() or path.stat().st_size != spec['bytes']:
        raise ValueError('The Ford scan utility is missing or damaged')
    raw = path.read_bytes()
    if hashlib.sha256(raw).hexdigest() != spec['sha256'] or hashlib.md5(raw).hexdigest() != spec['md5']:
        raise ValueError('The Ford scan utility did not pass verification')
    return raw


def acquire(home, variant='AD'):
    spec=specification(variant);filename=spec['filename'];url='https://ivsu.binaries.ford.com/swparts/'+filename
    root = Path(home) / 'ford-utilities'
    root.mkdir(mode=0o700, parents=True, exist_ok=True)
    if root.is_symlink():
        raise ValueError('Unsafe software folder')
    target = root / filename
    if not target.exists():
        fd, temp = tempfile.mkstemp(prefix='.download-', dir=root)
        os.close(fd)
        try:
            # Fixed public Ford URL, HTTPS only, bounded size/time. No third-party
            # API credentials, downloaded installers or host execution.
            subprocess.run(['/usr/bin/curl', '--fail', '--silent', '--show-error', '--proto', '=https',
                            '--max-time', '45', '--max-filesize', '65536', '--output', temp, url],
                           check=True, capture_output=True, timeout=50)
            verified(temp,variant)
            os.replace(temp, target)
        finally:
            Path(temp).unlink(missing_ok=True)
    verified(target,variant)
    atomic_json(root / ('provenance-'+variant+'.json'), {'part_number': 'GB5T-14G386-'+variant, 'source': 'https://cyanlabs.net/fhub/sync3/sw-db/?ivsu=GB5T-14G386-'+variant, 'url': url,
                 'sha256': spec['sha256'], 'md5': spec['md5'], 'bytes': spec['bytes'], 'redistributed': False,
                 'authorization': 'Owner-requested public Ford utility download; original archive retained unchanged',
                 'applicability': 'AD: documented3.4.20282–23188; AC: documented identification fallback when AD does not populate an older upgraded radio. Exact target compatibility requires physical evidence.'})
    return target


def payload(home, profile, variant='AD'):
    spec=specification(variant);filename=spec['filename']
    raw = verified(acquire(home,variant),variant)
    collection, package = str(uuid.uuid4()), str(uuid.uuid4())
    files = {'DONTINDX.MSA': b'', 'SyncMyRide/' + filename: raw,
             'autoinstall.lst': ('[SYNCGen3.0_ALL_PRODUCT]\r\nItem1 = TOOL - ' + filename + '\r\nOpen1 = SyncMyRide\\' + filename +
                                '\r\nOptions = AutoInstall\r\n').encode('ascii')}
    manifest = {'schema_version': 1, 'kind': 'ford-interrogator', 'version': 'GB5T-14G386-'+variant,
                'profile_id': str(uuid.UUID(profile)), 'collection_id': collection, 'package_id': package,
                'files': {k: hashlib.sha256(v).hexdigest() for k, v in files.items()}, 'hardware_validated': False}
    files['SyncScan-scan.json'] = (json.dumps(manifest, indent=2) + '\n').encode()
    return files, manifest
