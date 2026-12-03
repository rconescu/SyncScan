"""Bounded managed-cache audit and verified immutable retained-ELF deduplication.

Never executes, removes or rewrites an archive/image, touches vehicle data,
changes cache references or increases quotas. Unknown partials and all NativeLab
runs are preserved. Hardlinks are confined to verified, read-only flat ELF data.
"""
from contextlib import contextmanager
import fcntl
import hashlib
import os
from pathlib import Path
import re
import stat
import tempfile
import time
import uuid

from .package import ROOT
from .integrity import sync_directory

SHA = re.compile(r'([a-f0-9]{64})\.elf')
OLD_ANALYSIS = re.compile(r'ford-[A-Z0-9-]+-analysis')
REFERENCE = re.compile(r'ford-reference-[a-f0-9]{12,64}')
MAX_FILES = 60000
MAX_DEPTH = 20
MAX_CANDIDATES = 4096
MAX_FILE = 256 * 1024**2
MAX_HASH_BYTES = 1024**3
MAX_REPORT_PATHS = 128


def lab_lock_path():
    return Path(tempfile.gettempdir()) / ('syncscan-native-lab-' + str(os.getuid()) + '.lock')


def _path(path):
    value = Path(path).absolute()
    if value.is_relative_to(ROOT):
        raise ValueError('Private managed-cache maintenance cannot target the repository')
    if value.is_symlink() or any(p.is_symlink() and str(p) not in ('/tmp', '/var') for p in value.parents):
        raise ValueError('Linked managed-cache path is protected')
    return value


def _roots(home):
    home = _path(home)
    cache = _path(home / 'package-cache')
    if not cache.is_dir():
        raise ValueError('Managed package cache is unavailable')
    return home, cache


def _identity(info):
    return info.st_dev, info.st_ino, info.st_size, info.st_mtime_ns, info.st_ctime_ns, info.st_nlink


def _walk(root):
    records, protected = [], []
    visited = 0
    if not root.exists():
        return records, protected
    def visit(folder, depth):
        nonlocal visited
        if depth > MAX_DEPTH:
            raise ValueError('Managed cache nesting budget exceeded')
        with os.scandir(folder) as entries:
            for entry in entries:
                visited += 1
                if visited > MAX_FILES:
                    raise ValueError('Managed cache entry budget exceeded')
                info = entry.stat(follow_symlinks=False)
                path = Path(entry.path)
                if stat.S_ISDIR(info.st_mode):
                    visit(path, depth + 1)
                elif stat.S_ISREG(info.st_mode):
                    records.append((path, info))
                else:
                    if len(protected) < MAX_REPORT_PATHS:
                        protected.append(path.relative_to(root).as_posix()[:240])
    visit(root, 0)
    return records, protected


def _totals(records):
    unique = {}
    for _, info in records:
        unique.setdefault((info.st_dev, info.st_ino), info)
    return {'files': len(records), 'unique_inodes': len(unique),
            'apparent_bytes': sum(info.st_size for _, info in records),
            'unique_apparent_bytes': sum(info.st_size for info in unique.values()),
            'allocated_blocks_estimate_bytes': sum(info.st_blocks * 512 for _, info in records),
            'unique_allocated_blocks_estimate_bytes': sum(info.st_blocks * 512 for info in unique.values())}


def _eligible(relative):
    parts = relative.parts
    if len(parts) == 4 and parts[0] == 'inspection' and OLD_ANALYSIS.fullmatch(parts[1]) and parts[2] == 'elf':
        return bool(SHA.fullmatch(parts[3]))
    if len(parts) == 5 and parts[0] == 'inspection' and REFERENCE.fullmatch(parts[1]) and parts[2:4] == ('analysis', 'elf'):
        return bool(SHA.fullmatch(parts[4]))
    return False


def _candidates(cache, records):
    aliases, candidates = {}, []
    for path, info in records:
        aliases.setdefault((info.st_dev, info.st_ino), []).append(path)
        if _eligible(path.relative_to(cache)):
            if info.st_size > MAX_FILE:
                raise ValueError('Retained ELF size budget exceeded')
            candidates.append((path, info))
    if len(candidates) > MAX_CANDIDATES or sum(i.st_size for _, i in candidates) > MAX_HASH_BYTES:
        raise ValueError('Retained ELF verification budget exceeded')
    result, skipped = [], []
    for path, info in candidates:
        names = aliases[(info.st_dev, info.st_ino)]
        # Do not chmod/share an inode with unknown aliases outside this scope.
        if info.st_uid != os.getuid() or info.st_nlink != len(names) or any(not _eligible(p.relative_to(cache)) for p in names):
            skipped.append(path.relative_to(cache).as_posix())
        else:
            result.append((path, info))
    return result, skipped


def audit(home):
    """Read-only metadata forecast; duplicate names are unverified until dedup."""
    home, cache = _roots(home)
    records, protected = _walk(cache)
    candidates, skipped = _candidates(cache, records)
    groups = {}
    for path, info in candidates:
        groups.setdefault(path.stem, {}).setdefault((info.st_dev, info.st_ino), info)
    redundant = [items for items in groups.values() if len(items) > 1]
    runs, run_protected = _walk(_path(home / 'native-lab/runs'))
    return {'schema_version': 1, 'kind': 'managed-cache-storage-audit',
            'cache': _totals(records), 'native_lab_runs': _totals(runs),
            'retained_elf_files': len(candidates), 'duplicate_content_name_groups': len(redundant),
            'estimated_duplicate_apparent_bytes': sum(sum(i.st_size for i in items.values()) - next(iter(items.values())).st_size for items in redundant),
            'estimate_is_verified_savings': False, 'protected_entries': protected,
            'protected_link_aliases': skipped[:MAX_REPORT_PATHS],
            'protected_link_alias_count': len(skipped), 'protected_lab_entries': run_protected,
            'protected_path_reports_may_be_truncated': len(protected) == MAX_REPORT_PATHS or len(run_protected) == MAX_REPORT_PATHS or len(skipped) > MAX_REPORT_PATHS,
            'cache_refs_modified': False, 'native_lab_runs_modified': False,
            'private_vehicle_data_accessed': False, 'physical_hardware': False,
            'allocation_caveat': 'st_blocks estimates can double-count APFS shared extents; no exclusive physical allocation claim'}


@contextmanager
def _lock(cache):
    descriptors = []
    try:
        for path in (lab_lock_path(), cache / 'cache.lock'):
            fd = os.open(path, os.O_CREAT | os.O_RDWR | os.O_NOFOLLOW, 0o600)
            descriptors.append(fd)
            info = os.fstat(fd)
            if not stat.S_ISREG(info.st_mode) or info.st_nlink != 1 or info.st_uid != os.getuid():
                raise ValueError('Unsafe maintenance lock')
            try:
                fcntl.flock(fd, fcntl.LOCK_EX | fcntl.LOCK_NB)
            except BlockingIOError:
                raise ValueError('Qualification or cache operation is active; maintenance made no changes') from None
        yield
    finally:
        for fd in reversed(descriptors):
            os.close(fd)


def _hash(path, expected_info):
    fd = os.open(path, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK)
    with os.fdopen(fd, 'rb') as stream:
        before = os.fstat(stream.fileno())
        if not stat.S_ISREG(before.st_mode) or _identity(before) != _identity(expected_info):
            raise ValueError('Retained ELF identity changed before verification')
        digest = hashlib.sha256()
        for block in iter(lambda: stream.read(65536), b''):
            digest.update(block)
        after = os.fstat(stream.fileno())
        if _identity(before) != _identity(after) or _identity(path.lstat()) != _identity(after):
            raise ValueError('Retained ELF changed while being verified')
        if digest.hexdigest() != path.stem:
            raise ValueError('Retained ELF filename/content identity mismatch')
        return digest.hexdigest()


def deduplicate(home, *, authorized=False, progress=lambda *_: None):
    """Verified same-filesystem atomic linking, preserving names and contents.

    Permissions become read-only; a later private cache rebuild can reconstruct
    copies from retained source images. No source archive/image or reference is
    deleted and an interrupted replace leaves the previous target intact.
    """
    if authorized is not True:
        raise ValueError('Explicit managed-cache maintenance authorization required')
    home, cache = _roots(home)
    started = time.monotonic()
    with _lock(cache):
        before = audit(home)
        records, _ = _walk(cache)
        candidates, skipped = _candidates(cache, records)
        groups = {}
        verified = 0
        # Verify the entire selected set before any chmod/link/replace.
        for number, (path, info) in enumerate(candidates, 1):
            content = _hash(path, info); verified += info.st_size
            groups.setdefault((info.st_dev, content), []).append(path)
            progress(number, len(candidates), 'Verifying immutable retained ELF identities')
        replaced, already_shared, failure = [], 0, None
        try:
            for _, paths in sorted(groups.items()):
                if len(paths) < 2:
                    continue
                paths = sorted(paths)
                canonical = paths[0]
                for target in paths[1:]:
                    source_info, target_info = canonical.lstat(), target.lstat()
                    if (source_info.st_dev, source_info.st_ino) == (target_info.st_dev, target_info.st_ino):
                        already_shared += 1
                        continue
                    # Open descriptors and revalidate against path identity before
                    # chmod. No symlink is ever followed, including during a race.
                    source_fd = os.open(canonical, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK)
                    target_fd = os.open(target, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK)
                    temporary = target.parent / ('.dedup-' + uuid.uuid4().hex)
                    try:
                        if _identity(os.fstat(source_fd)) != _identity(source_info) or _identity(os.fstat(target_fd)) != _identity(target_info):
                            raise ValueError('Retained ELF identity changed before linking')
                        # Hash again directly before sharing; changed metadata or
                        # an external writer cannot become a trusted content name.
                        _hash(canonical, source_info); _hash(target, target_info)
                        os.fchmod(source_fd, 0o444); os.fchmod(target_fd, 0o444)
                        current_source, current_target = os.fstat(source_fd), os.fstat(target_fd)
                        os.link(canonical, temporary, follow_symlinks=False)
                        linked = temporary.lstat()
                        if not stat.S_ISREG(linked.st_mode) or (linked.st_dev, linked.st_ino) != (current_source.st_dev, current_source.st_ino):
                            raise ValueError('Temporary hardlink identity mismatch')
                        if _identity(target.lstat()) != _identity(current_target):
                            raise ValueError('Retained ELF target changed before atomic activation')
                        os.replace(temporary, target); sync_directory(target.parent)
                        final = target.lstat()
                        if (final.st_dev, final.st_ino) != (current_source.st_dev, current_source.st_ino) or final.st_mode & 0o222:
                            raise ValueError('Read-only hardlink verification failed')
                        replaced.append(target.relative_to(cache).as_posix())
                    finally:
                        if temporary.exists() or temporary.is_symlink():
                            temporary.unlink()
                        os.close(source_fd); os.close(target_fd)
        except (OSError, ValueError) as error:
            failure = str(error)[:500]
        if failure is None:
            try:
                # Validate immutable content again after replacement. Names are
                # preserved, so one shared inode must match every content name.
                for path, _ in candidates:
                    _hash(path, path.lstat())
            except (OSError, ValueError) as error:
                failure = str(error)[:500]
        after = audit(home)
        return {'schema_version': 1, 'kind': 'managed-cache-deduplication',
                'status': 'partial' if failure else 'completed', 'error': failure,
                'before': before, 'after': after, 'verified_retained_elf_files': len(candidates),
                'verified_content_bytes': verified, 'hardlinks_created': len(replaced),
                'already_shared': already_shared, 'replaced': replaced,
                'measured_unique_apparent_bytes_recovered': before['cache']['unique_apparent_bytes'] - after['cache']['unique_apparent_bytes'],
                'measured_unique_allocated_blocks_estimate_recovered': before['cache']['unique_allocated_blocks_estimate_bytes'] - after['cache']['unique_allocated_blocks_estimate_bytes'],
                'elapsed_seconds': round(time.monotonic() - started, 3),
                'all_preserved_content_hashes_verified': failure is None,
                'unknown_partials_removed': 0, 'native_lab_runs_modified': False,
                'cache_refs_modified': False, 'archives_or_images_modified': False,
                'private_vehicle_data_accessed': False, 'physical_hardware': False,
                'scope': 'read-only retained ELF files only; source packages, images and evidence preserved'}
