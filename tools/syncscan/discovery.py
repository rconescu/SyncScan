"""Treat returned USB data as untrusted input, never executable authority."""
import csv
import hashlib
import io
import json
import os
from pathlib import Path
import re
import stat
import shutil
import tempfile
import time

from .integrity import bundle_entries, atomic_json, cksum, unique_object, sync_directory

PROBES = {
    "os", "release", "version", "architecture", "resources", "cpu", "processes",
    "storage", "devices", "ipc", "boot_executables", "executables", "libraries",
    "homebrew_tools", "graphics", "integration", "firmware",
}
FILES = {"manifest.json", "index.tsv", "capabilities.tsv", "limitations.txt", "STARTED.txt"}
FILES |= {f"probes/{name}.txt" for name in PROBES}
UTILITIES = set("bluetooth btconfig io-bluetooth io-bt btspp rfcomm sdptool hcitool io-pkt-v4-hc io-net curl wget openssl nslookup host ping usb nicinfo dev-can canctl screen qcc ldd readelf use utserviceutility instutility".split())


def _snapshot(root, names):
    """Hold directory descriptors: a changing USB cannot redirect a probe read."""
    flags = os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK
    directory = os.open(root, flags | os.O_DIRECTORY)
    probes = None
    try:
        probes = os.open("probes", flags | os.O_DIRECTORY, dir_fd=directory)
        result = {}
        for name in names:
            if name.startswith("probes/"):
                parent, filename = probes, name.split("/", 1)[1]
            else:
                parent, filename = directory, name
            fd = os.open(filename, flags, dir_fd=parent)
            with os.fdopen(fd, "rb") as stream:
                info = os.fstat(stream.fileno())
                if not stat.S_ISREG(info.st_mode) or info.st_size > 262144:
                    raise ValueError("Nonregular or oversized bundle file")
                raw = stream.read(262145)
                if len(raw) > 262144:
                    raise ValueError("Bundle file grew beyond size limit")
                result[name] = raw
        return result
    finally:
        if probes is not None:
            os.close(probes)
        os.close(directory)


def validate_run(root, _include_data=False):
    candidate = Path(root)
    if candidate.is_symlink() or any(p.is_symlink() for p in candidate.parents):
        raise ValueError("symlinked discovery root")
    # Dispatch on a bounded, non-following manifest read. Never execute input.
    manifest = _snapshot(candidate, {"manifest.json"})["manifest.json"]
    envelope = json.loads(manifest, object_pairs_hook=unique_object)
    if isinstance(envelope, dict) and envelope.get("schema_version") == 2:
        from .discovery_v2 import validate
        return validate(candidate, _include_data)
    return _validate_v1(root, _include_data)


def _validate_v1(root, _include_data=False):
    root = Path(root)
    if root.is_symlink() or any(p.is_symlink() for p in root.parents):
        raise ValueError("symlinked discovery root")
    root = root.resolve(strict=True)
    paths = bundle_entries(root)
    if len(paths) > 64:
        raise ValueError("too many discovery entries")
    expected = FILES | {"CHECKSUMS.cksum", "COMPLETE.txt"}
    actual = set()
    for path in paths:
        if path.is_symlink():
            raise ValueError("symlinks forbidden")
        if path.is_dir():
            if path.relative_to(root).as_posix() != "probes":
                raise ValueError("unexpected directory")
            continue
        if not path.is_file():
            raise ValueError("special files forbidden")
        name = path.relative_to(root).as_posix()
        actual.add(name)
        if name not in expected or path.stat().st_size > 262144:
            raise ValueError(f"unexpected or oversized discovery file: {name}")
    if actual != expected:
        raise ValueError("incomplete discovery bundle")
    blobs = _snapshot(root, expected)
    if not blobs["COMPLETE.txt"].startswith(b"Metadata collection complete."):
        raise ValueError("incomplete discovery bundle")
    if sum(map(len, blobs.values())) > 6_000_000:
        raise ValueError("bundle size exceeded")
    entries = {}
    for line in blobs["CHECKSUMS.cksum"].decode().splitlines():
        match = re.fullmatch(r"([0-9]+)\s+([0-9]+)\s+([a-zA-Z0-9_./-]+)", line)
        if not match:
            raise ValueError("malformed checksum line")
        crc, size, name = match.groups()
        if name not in FILES or name in entries:
            raise ValueError("unexpected or duplicate checksum entry")
        raw = blobs[name]
        if len(raw) != int(size) or cksum(raw) != int(crc):
            raise ValueError(f"checksum mismatch: {name}")
        entries[name] = hashlib.sha256(raw).hexdigest()
    if set(entries) != FILES:
        raise ValueError("missing checksum entries")
    manifest = json.loads(blobs["manifest.json"], object_pairs_hook=unique_object)
    if (not isinstance(manifest, dict) or set(manifest) != {"schema_version", "package_version", "kind", "run_id", "vehicle_requests", "persistent_changes", "hardware_validated", "integrity", "completion"}
            or type(manifest.get("schema_version")) is not int or manifest["schema_version"] != 1
            or manifest.get("package_version") != "0.1.0" or manifest.get("run_id") != "run-001"
            or manifest.get("kind") != "system-metadata"
            or manifest.get("completion") != "complete"
            or type(manifest.get("vehicle_requests")) is not int or manifest["vehicle_requests"] != 0
            or manifest.get("persistent_changes") is not False
            or manifest.get("hardware_validated") is not False
            or manifest.get("integrity") != "posix-cksum"):
        raise ValueError("unsupported or unsafe discovery manifest")
    reader = csv.DictReader(io.StringIO(blobs["index.tsv"].decode()), delimiter="\t")
    if reader.fieldnames != ["name", "exit_code", "bytes", "crc", "path"]:
        raise ValueError("Invalid index header")
    rows = list(reader)
    indexed = set()
    for row in rows:
        name = row.get("name")
        if set(row) != {"name", "exit_code", "bytes", "crc", "path"} or name not in PROBES or name in indexed or row.get("path") != f"probes/{name}.txt":
            raise ValueError("invalid probe index")
        raw = blobs[row["path"]]
        if (not re.fullmatch(r"[0-9]{1,3}", row.get("exit_code", ""))
                or not 0 <= int(row["exit_code"]) <= 255
                or int(row["bytes"]) != len(raw) or int(row["crc"]) != cksum(raw)):
            raise ValueError("invalid probe receipt")
        indexed.add(name)
    if indexed != PROBES:
        raise ValueError("probe index incomplete")
    seen_utilities = set()
    for line in blobs["capabilities.tsv"].decode().splitlines():
        pair = line.split("\t")
        if len(pair) != 2 or pair[0] not in UTILITIES or pair[0] in seen_utilities or pair[1] not in ("true", "false"):
            raise ValueError("Invalid capability presence receipt")
        seen_utilities.add(pair[0])
    if seen_utilities != UTILITIES:
        raise ValueError("Incomplete capability presence receipt")
    if _include_data:
        return root, manifest, entries, rows, blobs
    return root, manifest, entries, rows



STORAGE_MOUNTS = {"/", "/proc/boot", "/fs/mp", "/fs/rwdata", "/fs/images", "/fs/Nuance", "/fs/tmpfs"}


def storage_inventory(blobs):
    """Normalize only bounded, reported metadata. Paths never become operations."""
    def parse(name):
        partitions, duplicates = {}, set()
        for line in blobs.get(name, b"").decode(errors="replace").splitlines()[:128]:
            fields = line.split()
            if len(fields) < 5 or fields[-1] not in STORAGE_MOUNTS:
                continue
            mount = fields[-1]
            if mount in partitions:
                duplicates.add(mount)
                continue
            if (not re.fullmatch(r"[A-Za-z0-9_./:+-]{1,128}", fields[0])
                    or any(not re.fullmatch(r"[0-9]{1,15}", v) for v in fields[1:4])):
                continue
            total, used, available = (int(v) * 1024 for v in fields[1:4])
            if not 0 < total <= 2**63 - 1 or not 0 <= used <= total or not 0 <= available <= total:
                continue
            partitions[mount] = {"mount": mount, "source": fields[0], "total_bytes": total,
                                 "used_bytes": used, "available_bytes": available, "filesystem": "unknown",
                                 "writable": "unknown", "protected": "unknown", "shared": "unknown",
                                 "qualification": "reported metadata; no cleanup/install authority"}
        return {k: v for k, v in partitions.items() if k not in duplicates}
    before, after = parse("probes/storage.txt"), parse("probes/storage_after.txt")
    # Filesystem strings are accepted only from the fixed allowlist mount output,
    # not inferred from APIM model year or a similarly named Unix directory.
    for line in blobs.get("probes/storage_mounts.txt", b"").decode(errors="replace").splitlines()[:128]:
        match = re.search(r" on (/fs/(?:rwdata|images|Nuance|mp|tmpfs)|/proc/boot) (?:type )?\(?([A-Za-z0-9_-]{1,24})(?:[ ,)]|$)", line)
        if match:
            for inventory in (before, after):
                if match[1] in inventory:
                    inventory[match[1]]["filesystem"] = match[2]
    partitions = []
    for mount in sorted(before.keys() | after.keys()):
        original, final = before.get(mount), after.get(mount)
        comparable = original and final and original["source"] == final["source"] and original["total_bytes"] == final["total_bytes"]
        partitions.append({"mount": mount, "before": original, "after": final,
                           "available_change_bytes": final["available_bytes"] - original["available_bytes"] if comparable else None,
                           "recovered_by_syncscan_bytes": 0})
    return {"partitions": partitions, "cleanup": "skipped: no platform-qualified deletion rules",
            "internal_deleted_files": 0, "internal_cleanup_enabled": False,
            "private_file_contents_collected": False,
            "directory_scans": "not performed; bounded platform-specific scanner qualification required",
            "package_sizes": "unknown; filenames and free-space changes are not installed package-size measurements",
            "storage_authority": "read-only metadata; partition policy remains qualification gated"}

def ingest(root, output):
    root, manifest, hashes, rows, blobs = validate_run(root, _include_data=True)
    # Preserve the exact validated snapshot; never reread a changing USB.
    identity = hashlib.sha256(json.dumps(hashes, sort_keys=True).encode()).hexdigest()
    sources = Path(output).parent / "sources"
    if sources.is_symlink():
        raise ValueError("Source archive directory may not be a symlink")
    sources.mkdir(parents=True, exist_ok=True)
    archive = sources / identity
    if archive.exists() or archive.is_symlink():
        _, _, existing_hashes, _ = validate_run(archive)
        if existing_hashes != hashes:
            raise ValueError("Existing source archive differs; preserving it for review")
    else:
        staging = Path(tempfile.mkdtemp(prefix=".syncscan-source-", dir=sources))
        try:
            (staging / "probes").mkdir()
            for name, raw in blobs.items():
                with (staging / name).open("wb") as stream:
                    stream.write(raw)
                    stream.flush()
                    os.fsync(stream.fileno())
            sync_directory(staging / "probes")
            sync_directory(staging)
            staging.rename(archive)
            sync_directory(sources)
        finally:
            if staging.exists():
                shutil.rmtree(staging)
    successful = {r["name"] for r in rows if r["exit_code"] == "0"}

    def scalar(name):
        if name not in successful:
            return None
        value = blobs[f"probes/{name}.txt"].decode(errors="replace").strip()
        return value if re.fullmatch(r"[A-Za-z0-9_. +()/-]{1,128}", value) else None

    libraries = blobs["probes/libraries.txt"].decode(errors="replace")
    processes = blobs["probes/processes.txt"].decode(errors="replace")
    homebrew = {}
    for line in blobs.get("probes/prerequisites.txt", b"").decode(errors="replace").splitlines():
        match = re.fullmatch(r"(FMODS_TOOLS|FMODS_INSTALLER|CUSTOM_APPS_LOADER)_([0-9.]{1,24})", line)
        if match:
            homebrew[match[1]] = match[2]
    def names(probe):
        return [line for line in blobs[f"probes/{probe}.txt"].decode(errors="replace").splitlines()
                if re.fullmatch(r"[A-Za-z0-9_./:+-]{1,128}", line)][:1024]
    utility_presence = {name: value == "true" for name, value in (line.split("\t") for line in blobs["capabilities.tsv"].decode().splitlines())}
    clues = {
        "ford_ns_library_named": bool(re.search(r"^libNS_CoreUnified\.so$", libraries, re.M)),
        "can_shadow_process_named": "CANShadow" in processes,
        "qt_library_named": bool(re.search(r"^libQt[^/\n]*\.so", libraries, re.M)),
    }
    report = {
        "schema_version": 1, "kind": "discovery-analysis", "package": manifest["package_version"],
        "collection_outcome": manifest["completion"], "collection_id": manifest.get("collection_id"),
        "package_id": manifest.get("package_id"), "profile_id": manifest.get("profile_id"),
        "source_archive": str(archive.relative_to(Path(output).parent)),
        "source_sha256": hashes, "system": {n: scalar(n) for n in ("os", "release", "architecture", "version")},
        "evidence_clues": clues, "failed_probes": [r for r in rows if r["exit_code"] != "0"],
        "utility_presence": utility_presence,
        "homebrew_versions": homebrew,
        "interface_inventory": {name: names(name) for name in ("devices", "ipc", "libraries", "executables")},
        "screen_feedback": {"mechanism": manifest.get("feedback", "not collected"), "hardware_validated": False},
        "storage_inventory": storage_inventory(blobs),
        "storage_preflight": json.loads(blobs["storage-preflight.json"], object_pairs_hook=unique_object) if "storage-preflight.json" in blobs else {"status": "not collected by legacy package", "internal_cleanup_enabled": False},
        "hardware_inventory": {"apim_part_number": "unknown", "cip_version": "unknown", "vip_version": "unknown"},
        "module_inventory": [],
        "module_inventory_note": "No vehicle diagnostic requests were made; absence of entries is not proof of absent modules.",
        "protocol_qualification": {name: "unqualified" for name in ("ISO15765-4", "ISO-TP", "UDS", "Ford-specific", "J1850 PWM", "J1850 VPW", "ISO9141-2", "ISO14230-4")},
        "internet_capability_report": {name: "unqualified" for name in ("hotspot", "dns", "http", "https", "tls_certificate_validation")},
        "bluetooth_capability_report": {name: "unqualified" for name in ("discovery", "pairing", "classic", "spp_client", "rfcomm", "bidirectional_serial", "phone_concurrency", "recovery")},
        "diagnostic_capability_matrix": [{"transport": transport, "network": network,
            **{stage: "unknown" for stage in ("physical_connectivity", "passive_rx", "diagnostic_request", "diagnostic_response", "gateway_routing", "module_access", "configuration_read", "configuration_write", "service_procedures")}}
            for transport in ("native_apim", "original_mx") for network in ("HS-CAN1", "HS-CAN2", "HS-CAN3", "MS-CAN", "legacy")],
        "capability_policy": "Metadata is evidence of presence only; live capability requires separate qualification.",
        "transport_qualification": {name: "unqualified" for name in ("native_apim", "original_mx_spp", "simulation_to_hardware")},
        "network_topology": {n: "unknown" for n in ("HS-CAN1", "HS-CAN2", "HS-CAN3", "MS-CAN", "gateway")},
        "next_actions": ["Verify OS/architecture and acquire a licensed matching compiler/runtime.",
                         "Review named IPC and Bluetooth interfaces before designing a bounded hardware probe.",
                         "Qualify physical bus access, reception, requests, responses and routing independently."],
        "hardware_validation": "metadata-only; no protocol or vehicle qualification",
    }
    atomic_json(output, report)
    # Runtime inputs are constrained facts, never a downloaded command/program.
    atomic_json(Path(output).with_name("target-facts.json"), {
        "schema_version": 1, "system": report["system"], "clues": clues,
        "live_transmit_enabled": False, "source_sha256": hashes,
    })
    return report


def watch(volumes, destination, once=False):
    """Foreground only. Idempotent imports after completion; no launch agent."""
    destination = Path(destination)
    last_errors = {}
    while True:
        for run in sorted(Path(volumes).glob("*/SyncMyMod/SyncScan-results/run-*")):
            if not (run / "COMPLETE.txt").is_file():
                continue
            try:
                root, _, hashes, _ = validate_run(run)
                identity = hashlib.sha256(json.dumps(hashes, sort_keys=True).encode()).hexdigest()
                report = destination / identity / "analysis.json"
                if not report.exists():
                    analysis = ingest(root, report)
                    latest = {**analysis, "analysis_path": f"{identity}/analysis.json",
                              "source_archive": str(Path(identity) / analysis["source_archive"])}
                    atomic_json(destination / "latest-analysis.json", latest)
                    print(f"Imported {run} -> {report}", flush=True)
                last_errors.pop(str(run), None)
            except (OSError, ValueError, KeyError, TypeError) as exc:
                if last_errors.get(str(run)) != str(exc):
                    print(f"Rejected {run}: {exc}", flush=True)
                    last_errors[str(run)] = str(exc)
        if once:
            return
        time.sleep(2)
