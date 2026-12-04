"""Removable-media policy and identity-bound deployment. No implicit erasure."""
import hashlib
import json
import os
from pathlib import Path
import plistlib
import re
import shutil
import subprocess
import tempfile
import time

from .integrity import atomic_json, read_json


class DiskError(ValueError):
    pass


def fingerprint(disk):
    keys = ("device", "registry_id", "tree_path", "capacity", "media_name", "protocol")
    if not disk.get("registry_id") or not disk.get("tree_path"):
        raise DiskError("macOS did not provide a stable device identity. Reconnect this USB drive.")
    return hashlib.sha256(json.dumps({k: disk.get(k) for k in keys}, sort_keys=True).encode()).hexdigest()


def guard(disk, expected=None):
    if not re.fullmatch(r"disk[0-9]+", disk.get("device", "")):
        raise DiskError("A whole physical disk is required.")
    if (disk.get("internal") is not False or disk.get("physical") is not True
            or disk.get("protocol") != "USB" or disk.get("writable") is not True
            or disk.get("protected") is not False or disk.get("ejectable") is not True):
        raise DiskError("This device is internal, protected, virtual, read-only, or not an ejectable USB disk.")
    if type(disk.get("capacity")) is not int or not 32_000_000 <= disk["capacity"] <= 2_000_000_000_000:
        raise DiskError("This disk's capacity is not supported for discovery preparation.")
    if not disk.get("inventory_complete"):
        raise DiskError("All volumes must be visible before Manager can safely prepare this disk.")
    identity = fingerprint(disk)
    if expected is not None and identity != expected:
        raise DiskError("The USB device identity changed. Nothing further will be written. Select the drive again.")
    return identity


def compatible_volumes(disk, filesystem='FAT32'):
    # Conservative supported installer layout; do not assume GPT/FAT16 works.
    if disk.get("scheme") != "FDisk_partition_scheme":
        return []
    return [v for v in disk.get("volumes", []) if (v.get('filesystem','').lower()=='exfat' if filesystem=='ExFAT' else v.get("fat32") is True) and v.get("mount") and v.get("writable")]


class MacDisks:
    @property
    def inventory_helper(self):
        return Path(__file__).resolve().parents[3] / 'SyncScanDiskInventory'

    def external_devices(self):
        if self.inventory_helper.is_file():
            raw=self.run([str(self.inventory_helper),'list'])
            if len(raw)>32768:raise DiskError('USB inventory exceeded its limit')
            values=json.loads(raw)['devices']
            if not isinstance(values,list) or len(values)>128 or len(set(values))!=len(values) or not all(isinstance(v,str) and re.fullmatch(r'disk[0-9]+',v) for v in values):raise DiskError('Invalid USB device inventory')
            return values
        return self.plist(['list','-plist','external','physical']).get('WholeDisks',[])
    def run(self, args, timeout=30):
        try: result = subprocess.run(args, capture_output=True, timeout=timeout)
        except subprocess.TimeoutExpired as error:
            raise DiskError("macOS did not finish the disk operation. No readiness is claimed; reconnect the drive and retry. " + Path(args[0]).name) from error
        if result.returncode:
            raise DiskError(result.stderr.decode(errors="replace").strip()[:1200] or result.stdout.decode(errors="replace")[:1200] or "macOS disk operation failed")
        return result.stdout

    def plist(self, args):
        native = self.inventory_helper
        if len(args)==3 and args[:2]==["info","-plist"] and re.fullmatch(r"disk[0-9]+",args[2]) and native.is_file():
            # Native read-only Disk Arbitration metadata avoids opening raw
            # storage merely to enumerate a physical USB from a GUI child.
            return json.loads(self.run([str(native),args[2]]))
        raw = self.run(["/usr/sbin/diskutil", *args])
        if len(raw) > 8_000_000:
            raise DiskError("Unexpected disk inventory size")
        return plistlib.loads(raw)

    def registry(self):
        tree = plistlib.loads(self.run(["/usr/sbin/ioreg", "-a", "-r", "-c", "IOMedia", "-w", "0"]))
        result = {}
        def visit(node):
            if "BSD Name" in node:
                result[node["BSD Name"]] = node.get("IORegistryEntryID")
            for child in node.get("IORegistryEntryChildren", []):
                visit(child)
        for item in tree:
            visit(item)
        return result

    def snapshot(self, device):
        if not re.fullmatch(r"disk[0-9]+", device):
            raise DiskError("Invalid disk identifier")
        # Reconcile the selected disk, not a changing inventory of every host
        # container/image. Global enumeration can be transient during attach /
        # detach and must not contradict the independent external-device list.
        listing = self.plist(["list", "-plist", device])
        row = next((r for r in listing.get("AllDisksAndPartitions", []) if r.get("DeviceIdentifier") == device), None)
        if row is None:
            raise DiskError("macOS could not confirm the selected USB device "+device+". Nothing was written; select the drive again.")
        info = self.plist(["info", "-plist", device])
        root = self.plist(["info", "-plist", "/"])
        root_stores = {p.get("APFSPhysicalStore") for p in root.get("APFSPhysicalStores", [])}
        protected = info.get("Internal") is not False or root.get("ParentWholeDisk") == device or any(str(p).startswith(device + "s") for p in root_stores)
        registry = self.registry()
        volumes = []
        complete = True
        partitions = row.get("Partitions", []) or [row]
        for partition in partitions:
            content = partition.get("Content", "")
            if content == "EFI":
                continue
            if content == "Apple_APFS":
                try:
                    containers = self.plist(["apfs", "list", "-plist"]).get("Containers", [])
                    matches = [c for c in containers if any(p.get("DeviceIdentifier") == partition["DeviceIdentifier"] for p in c.get("PhysicalStores", []))]
                    if not matches:
                        complete = False
                    for container in matches:
                        for volume in container.get("Volumes", []):
                            if volume.get("Roles"):
                                protected = True
                            volumes.append(self.volume(volume["DeviceIdentifier"]))
                except (DiskError, KeyError):
                    complete = False
            else:
                try:
                    volume = self.volume(partition["DeviceIdentifier"])
                    if volume.get("bootable") or content in ("Apple_Boot", "Apple_Recovery", "Apple_APFS_Recovery", "Apple_APFS_ISC"):
                        protected = True
                    volumes.append(volume)
                except (DiskError, KeyError):
                    complete = False
        for volume in volumes:
            if volume["mount"]:
                mount = Path(volume["mount"])
                if (mount / "Backups.backupdb").exists() or (mount / ".com.apple.timemachine.supported").exists():
                    protected = True
        return {"device": device, "registry_id": registry.get(device), "tree_path": info.get("DeviceTreePath"),
                "capacity": info.get("TotalSize", info.get("Size", 0)), "media_name": info.get("MediaName", "USB storage"),
                "model": info.get("Model",info.get("MediaName")), "manufacturer": info.get("Manufacturer"),
                "protocol": info.get("BusProtocol"), "internal": info.get("Internal"),
                "physical": info['PhysicalUSB'] if 'PhysicalUSB' in info else device in self.external_devices(),
                "writable": info.get("WritableMedia", info.get("Writable")),
                "ejectable": info.get("Ejectable"), "protected": protected, "inventory_complete": complete,
                "scheme": info.get("Content", row.get("Content", "Unknown")), "volumes": volumes}

    def volume(self, device):
        info = self.plist(["info", "-plist", device])
        filesystem = info.get("FilesystemType", "unformatted")
        label = info.get("FilesystemName", info.get("FilesystemUserVisibleName", ""))
        return {"device": device, "name": info.get("VolumeName", info.get("MediaName", device)),
                "mount": info.get("MountPoint"), "filesystem": filesystem, "filesystem_label": label,
                "fat32": (filesystem in ("msdos","msdosfs") or info.get("Content") in ("DOS_FAT_32","Windows_FAT_32")) and ("FAT32" in label.upper().replace(" ", "") or info.get("Content") in ("DOS_FAT_32", "Windows_FAT_32")),
                "free": info.get("VolumeFreeSpace", info.get("FreeSpace", 0)), "uuid": info.get("VolumeUUID"),
                "writable": info.get("WritableVolume", False), "bootable": info.get("Bootable", False)}

    def list(self):
        result = []
        for device in self.external_devices():
            try:
                disk = self.snapshot(device)
                try:
                    disk["fingerprint"] = guard(disk)
                    disk["eligible"] = True
                except DiskError as error:
                    disk["eligible"] = False
                    disk["reason"] = str(error)
                result.append(disk)
            except (DiskError, OSError, KeyError) as error:
                result.append({"device": device, "eligible": False, "reason": str(error), "volumes": []})
        return result

    def format(self, device, expected, filesystem='FAT32'):
        if filesystem not in ('FAT32','ExFAT'):raise DiskError('Unsupported preparation filesystem')
        guard(self.snapshot(device), expected)
        self.run(["/usr/sbin/diskutil", "unmountDisk", device])
        guard(self.snapshot(device), expected)
        # macOS Disk Arbitration performs the authorization check. No sudo,
        # shell interpolation, stored password or privileged persistent helper.
        self.run(["/usr/sbin/diskutil", "eraseDisk", filesystem, "SYNCSCAN", "MBRFormat", device], timeout=180)

    def eject(self, device, expected):
        guard(self.snapshot(device), expected)
        self.run(["/usr/sbin/diskutil", "eject", device])

    def flush(self):
        self.run(["/bin/sync"])


def source_hashes(files):
    return {name: hashlib.sha256(raw).hexdigest() for name, raw in sorted(files.items())}


def prepare(system, device, expected, files, result_guard, erase_authorized=False, progress=lambda *_: None, force_format=False, retire_existing=None, filesystem='FAT32'):
    """Every boundary rechecks the device; writes stage before an atomic rename."""
    disk = system.snapshot(device)
    guard(disk, expected)
    result_guard(disk)
    progress(1, 7, "Checking the selected USB and existing scan files")
    if filesystem not in ('FAT32','ExFAT'):raise DiskError('Unsupported preparation filesystem')
    compatible = compatible_volumes(disk,filesystem)
    if not compatible or force_format:
        if erase_authorized is not True:
            raise DiskError("Formatting requires explicit authorization for this exact USB device.")
        system.format(device, expected,filesystem)
        disk = system.snapshot(device)
        guard(disk, expected)
        compatible = compatible_volumes(disk,filesystem)
        if not compatible:
            raise DiskError("Formatting did not produce a mounted "+filesystem+" volume.")
    if len(compatible) != 1:
        raise DiskError("Multiple FAT32 volumes are present. Manager cannot choose one safely.")
    volume = compatible[0]
    mount = Path(volume["mount"])
    ford = 'autoinstall.lst' in files
    root_name = 'SyncMyRide' if ford else 'SyncMyMod'
    allowed_roots = {root_name, 'DONTINDX.MSA'} | ({'autoinstall.lst', 'SyncScan-scan.json'} if ford else set())
    for name in files:
        parts = Path(name).parts
        if not parts or Path(name).is_absolute() or '..' in parts or parts[0] not in allowed_roots:
            raise DiskError('Unsafe package path')
    # A Ford autoinstall and a homebrew entry point must never compete.
    has_ford = any((mount/name).exists() or (mount/name).is_symlink() for name in ('autoinstall.lst','SyncMyRide','SyncScan-scan.json'))
    if has_ford and retire_existing is None:
        raise DiskError('This USB already contains Ford installation files. Import its results and use another empty USB; existing files are protected.')
    if mount.is_symlink() or not mount.is_dir():
        raise DiskError("The selected volume is not safely mounted.")
    if shutil.disk_usage(mount).free < sum(map(len, files.values())) + 16_000_000:
        raise DiskError("This USB drive needs at least 16 MB of free space.")
    progress(2, 7, "Validated "+filesystem+" storage and free space")
    if ((mount / "SyncMyMod").exists() or (mount / "SyncMyMod").is_symlink()) and retire_existing is None:
        raise DiskError("An existing SyncMyMod package is preserved. Use an empty spare USB drive; Manager will not overwrite another mod or earlier discovery.")
    staging = Path(tempfile.mkdtemp(prefix=".syncscan-preparing-", dir=mount))
    try:
        for name, raw in files.items():
            path = staging / name
            path.parent.mkdir(parents=True, exist_ok=True)
            with path.open("xb") as stream:
                stream.write(raw)
                stream.flush()
                os.fsync(stream.fileno())
        progress(3, 7, "Copying scan files")
        for name, raw in files.items():
            if (staging / name).read_bytes() != raw:
                raise DiskError("USB verification failed. The package is not ready.")
        progress(4, 7, "Checking copied files")
        guard(system.snapshot(device), expected)
        result_guard(system.snapshot(device))
        if retire_existing is not None and ((mount / "SyncMyMod").exists() or has_ford):
            retire_existing(mount)
        if any((mount/name).exists() or (mount/name).is_symlink() for name in ('SyncMyMod','SyncMyRide','autoinstall.lst','SyncScan-scan.json')):
            raise DiskError("The drive contents changed during preparation.")
        (staging / root_name).rename(mount / root_name)
        if ford:
            # Activate the Ford entry point last, after the unchanged utility and
            # local association receipt are completely written and checked.
            (staging / 'SyncScan-scan.json').rename(mount / 'SyncScan-scan.json')
            guard(system.snapshot(device), expected)
            (staging / 'autoinstall.lst').rename(mount / 'autoinstall.lst')
        marker = mount / "DONTINDX.MSA"
        if marker.is_symlink():
            raise DiskError("Unexpected symlink on USB")
        if not marker.exists():
            marker.write_bytes(b"")
        for name, raw in files.items():
            if (mount / name).is_symlink() or (mount / name).read_bytes() != raw:
                raise DiskError("Installed package verification failed. Leave the drive connected and retry after review.")
        guard(system.snapshot(device), expected)
        shutil.rmtree(staging)
        progress(5, 7, "Verified all scan files")
        guard(system.snapshot(device), expected)
        system.flush()
        progress(6, 7, "Flushed pending USB writes")
        system.eject(device, expected)
        progress(7, 7, "USB safely ejected — ready for the vehicle")
        return {"ready": True, "device": device, "fingerprint": expected, "volume": volume["name"], "hashes": source_hashes(files)}
    finally:
        # If removal interrupted copying, do not create a directory on a vanished
        # mountpoint. Only clean a still-mounted, same-device temporary directory.
        try:
            if staging.exists() and guard(system.snapshot(device), expected):
                shutil.rmtree(staging)
        except (OSError, DiskError):
            pass
