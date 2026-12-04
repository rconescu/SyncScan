"""Bounded, read-only result discovery and durable private preservation."""
import hashlib
import os
from pathlib import Path
import re
import stat
import tempfile

from .assurance import private_root
from .integrity import atomic_json, sync_directory

MAXIMUM = 1048576


def read_result(path):
    path = Path(path)
    if any(p.is_symlink() and str(p) not in ('/var','/tmp') for p in (path, *path.parents)):
        raise ValueError('Linked scan files are protected')
    fd = os.open(path, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK)
    with os.fdopen(fd, 'rb') as stream:
        before = os.fstat(stream.fileno())
        if not stat.S_ISREG(before.st_mode):
            raise ValueError('Choose a regular scan file')
        raw = stream.read(MAXIMUM + 1)
        after = os.fstat(stream.fileno())
    if len(raw) > MAXIMUM:
        raise ValueError('This scan file is too large to import safely')
    if (before.st_ino, before.st_size, before.st_mtime_ns) != (after.st_ino, after.st_size, after.st_mtime_ns):
        raise OSError('The scan file is still changing. Manager will try again.')
    return raw


def preserve(folder,raw):
    folder=private_root(folder)
    path = folder / 'original.xml'
    if path.is_symlink():
        raise ValueError('The saved scan needs review. Keep the original USB.')
    if not path.exists():
        fd,temporary=tempfile.mkstemp(prefix='.scan-',dir=folder)
        try:
            with os.fdopen(fd,'wb') as stream:
                stream.write(raw);stream.flush();os.fsync(stream.fileno())
            try:os.link(temporary,path)
            except FileExistsError:pass
        finally:os.unlink(temporary)
        sync_directory(folder)
    if read_result(path) != raw:
        raise ValueError('The saved scan failed verification. Keep the original USB.')
    return path


def archive(home,raw):
    digest=hashlib.sha256(raw).hexdigest()
    folder=private_root(Path(home)/'ford-inbox'/digest)
    preserve(folder,raw)
    return digest,folder


def discover(mount):
    """Find standard/nested/case-varied Ford logs without following links.

    Unknown XML must advertise the supported snapshot root. Neither filename nor
    a successful discovery establishes validity or vehicle association.
    """
    root = Path(mount)
    if root.is_symlink():
        raise ValueError('Linked USB folders are protected')
    pending = [(root, 0)]; results = []; entries = 0
    ignored = {'.Spotlight-V100', '.fseventsd', '.Trashes', '.SyncScan-history'}
    while pending:
        folder, depth = pending.pop()
        with os.scandir(folder) as stream:
            for entry in stream:
                entries += 1
                if entries > 2048:
                    raise ValueError('Too many files to check safely. The USB is preserved.')
                if entry.name in ignored or entry.name.startswith('._'):
                    continue
                if entry.is_symlink():
                    if entry.name.lower().endswith('.xml'):
                        results.append(Path(entry.path))
                    continue
                if entry.is_dir(follow_symlinks=False):
                    if depth < 4: pending.append((Path(entry.path), depth + 1))
                    continue
                if not entry.is_file(follow_symlinks=False) or not entry.name.lower().endswith('.xml'):
                    continue
                if re.fullmatch(r'(?i)(?:sync(?:[_-].*)?|interrogator(?:[_-].*)?)\.xml', entry.name):
                    results.append(Path(entry.path))
                elif entry.stat(follow_symlinks=False).st_size <= MAXIMUM:
                    raw = read_result(entry.path)
                    if b'OTAModuleSnapShot' in raw[:8192] or 'OTAModuleSnapShot'.encode('utf-16-le') in raw[:8192] or 'OTAModuleSnapShot'.encode('utf-16-be') in raw[:8192]:
                        results.append(Path(entry.path))
                if len(results) > 64:
                    raise ValueError('Too many scan files to check safely. The USB is preserved.')
    return sorted(results)


def review(home, raw, reason):
    digest, folder = archive(home, raw)
    atomic_json(folder / 'review.json', {'kind': 'ford-result-review', 'source_sha256': digest,
                'original_archived_and_verified': True, 'technical_reason': str(reason)[:1200],
                'vehicle_assigned': False, 'vehicle_mutation_authorized': False})
    return digest, folder
