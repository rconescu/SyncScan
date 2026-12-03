"""POSIX cksum compatibility, bounded JSON and atomic host writes."""
import json
import os
import stat
from pathlib import Path
import tempfile


def cksum(data: bytes) -> int:
    crc = 0
    for byte in data + _length_bytes(len(data)):
        crc ^= byte << 24
        for _ in range(8):
            crc = ((crc << 1) ^ (0x04C11DB7 if crc & 0x80000000 else 0)) & 0xFFFFFFFF
    return (~crc) & 0xFFFFFFFF


def _length_bytes(size):
    out = bytearray()
    while size:
        out.append(size & 255)
        size >>= 8
    return bytes(out)


def unique_object(pairs):
    out = {}
    for key, value in pairs:
        if key in out:
            raise ValueError(f"duplicate JSON key: {key}")
        out[key] = value
    return out


def read_json(path, limit=1_048_576):
    with Path(path).open("rb") as stream:
        raw = stream.read(limit + 1)
        if len(raw) > limit:
            raise ValueError("JSON size limit exceeded")
    return json.loads(raw, object_pairs_hook=unique_object,
                      parse_constant=lambda _: (_ for _ in ()).throw(ValueError("nonfinite JSON")))


def atomic_json(path, value):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    fd, name = tempfile.mkstemp(prefix=".syncscan-", dir=path.parent)
    try:
        with os.fdopen(fd, "w") as stream:
            json.dump(value, stream, indent=2, sort_keys=True, allow_nan=False)
            stream.write("\n")
            stream.flush()
            os.fsync(stream.fileno())
        os.replace(name, path)
        sync_directory(path.parent)
    finally:
        if os.path.exists(name):
            os.unlink(name)


def sync_directory(path):
    fd = os.open(path, os.O_RDONLY)
    try:
        os.fsync(fd)
    finally:
        os.close(fd)


def metadata_sidecar(path):
    """Ignore only bounded Mac AppleDouble companions, never collection data.

    No sidecar content enters archival evidence or execution. Unknown hidden
    files, orphan companions, links and malformed headers remain protected.
    """
    path=Path(path)
    if not path.name.startswith('._') or len(path.name)<=2:return False
    sibling=path.with_name(path.name[2:])
    if sibling.is_symlink() or not sibling.exists():return False
    try:
        fd=os.open(path,os.O_RDONLY|os.O_NOFOLLOW|os.O_NONBLOCK)
        with os.fdopen(fd,'rb') as stream:
            info=os.fstat(stream.fileno())
            return stat.S_ISREG(info.st_mode) and 26<=info.st_size<=65536 and stream.read(8)==bytes.fromhex('0005160700020000')
    except OSError:return False


def bundle_entries(root,limit=64):
    """At most one probes directory and bounded entries; never recursive walk."""
    root=Path(root);result=[];visited=0
    def scan(folder,probes=False):
        nonlocal visited
        with os.scandir(folder) as entries:
            for entry in entries:
                visited+=1
                if visited>limit*2:raise ValueError('Too many collection and metadata entries')
                if len(result)>=limit:raise ValueError('Too many collection entries')
                path=Path(entry.path)
                if entry.is_symlink():raise ValueError('Collection symlinks forbidden')
                if metadata_sidecar(path):continue
                result.append(path)
                if entry.is_dir(follow_symlinks=False):
                    if probes or entry.name!='probes':raise ValueError('Unexpected collection directory')
                    scan(path,True)
    scan(root);return result
