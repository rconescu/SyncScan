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
INSTRUCTIONS = ('Park outdoors, apply the parking brake and leave the engine running. Let SYNC start, then insert this USB. '
                'Ford’s scan utility collects radio information; it does not update SYNC. Follow the radio’s completion message before removing USB. '
                'If no message appears within one minute, or an error appears, stop this attempt: leave USB connected, shut the parked vehicle down normally, '
                'open the driver door and confirm SYNC has fully switched off before retrieving USB. The one-minute limit is an abort limit, not proof of completion. '
                'Return USB to this Mac with Manager open. Do not select Reset or install other utilities to resolve an error.')


def verified(path):
    path = Path(path)
    if path.is_symlink() or not path.is_file() or path.stat().st_size != 47192:
        raise ValueError('The Ford scan utility is missing or damaged')
    raw = path.read_bytes()
    if hashlib.sha256(raw).hexdigest() != SHA256 or hashlib.md5(raw).hexdigest() != MD5:
        raise ValueError('The Ford scan utility did not pass verification')
    return raw


def acquire(home):
    root = Path(home) / 'ford-utilities'
    root.mkdir(mode=0o700, parents=True, exist_ok=True)
    if root.is_symlink():
        raise ValueError('Unsafe software folder')
    target = root / FILENAME
    if not target.exists():
        fd, temp = tempfile.mkstemp(prefix='.download-', dir=root)
        os.close(fd)
        try:
            # Fixed public Ford URL, HTTPS only, bounded size/time. No third-party
            # API credentials, downloaded installers or host execution.
            subprocess.run(['/usr/bin/curl', '--fail', '--silent', '--show-error', '--proto', '=https',
                            '--max-time', '45', '--max-filesize', '65536', '--output', temp, URL],
                           check=True, capture_output=True, timeout=50)
            verified(temp)
            os.replace(temp, target)
        finally:
            Path(temp).unlink(missing_ok=True)
    verified(target)
    atomic_json(root / 'provenance.json', {'part_number': 'GB5T-14G386-AD', 'source': SOURCE, 'url': URL,
                 'sha256': SHA256, 'md5': MD5, 'bytes': 47192, 'redistributed': False,
                 'authorization': 'Owner-requested public Ford utility download; original archive retained unchanged',
                 'applicability': 'Documented SYNC 3.4.20282–3.4.23188; physical compatibility not yet demonstrated'})
    return target


def payload(home, profile):
    raw = verified(acquire(home))
    collection, package = str(uuid.uuid4()), str(uuid.uuid4())
    files = {'DONTINDX.MSA': b'', 'SyncMyRide/' + FILENAME: raw,
             'autoinstall.lst': ('[SYNCGen3.0_ALL_PRODUCT]\r\nItem1 = TOOL - ' + FILENAME + '\r\nOpen1 = SyncMyRide\\' + FILENAME +
                                '\r\nOptions = AutoInstall\r\n').encode('ascii')}
    manifest = {'schema_version': 1, 'kind': 'ford-interrogator', 'version': 'GB5T-14G386-AD',
                'profile_id': str(uuid.UUID(profile)), 'collection_id': collection, 'package_id': package,
                'files': {k: hashlib.sha256(v).hexdigest() for k, v in files.items()}, 'hardware_validated': False}
    files['SyncScan-scan.json'] = (json.dumps(manifest, indent=2) + '\n').encode()
    return files, manifest
