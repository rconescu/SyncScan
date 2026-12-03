"""Strict Manager discovery envelope; version 1 remains independently supported."""
import csv
import hashlib
import io
import json
from pathlib import Path
import re
import uuid

from .integrity import bundle_entries, cksum, unique_object


def validate(root, include_data=False):
    from .discovery import PROBES, UTILITIES, _snapshot
    root = Path(root)
    if root.is_symlink() or any(p.is_symlink() for p in root.parents):
        raise ValueError("Symlinked discovery root")
    root = root.resolve(strict=True)
    envelope = json.loads(_snapshot(root, {"manifest.json"})["manifest.json"], object_pairs_hook=unique_object)
    modern = isinstance(envelope, dict) and envelope.get("package_version") in ("0.4.0", "0.5.0", "0.5.1")
    probes = PROBES | {"prerequisites"} | ({"storage_usb", "storage_mounts", "storage_after"} if modern else set())
    if isinstance(envelope, dict) and envelope.get("package_version") in ("0.5.0", "0.5.1"):
        probes |= {"installed_packages", "package_images", "executable_abi"}
    files = {"manifest.json", "completion.json", "index.tsv", "capabilities.tsv", "limitations.txt", "STARTED.txt", "status.tsv"} | {f"probes/{p}.txt" for p in probes}
    if modern:
        files.add("storage-preflight.json")
    expected = files | {"CHECKSUMS.cksum", "COMPLETE.txt"}
    paths = bundle_entries(root)
    if len(paths) > 64:
        raise ValueError("Too many discovery entries")
    actual = set()
    for path in paths:
        if path.is_symlink():
            raise ValueError("Discovery symlinks are forbidden")
        relative = path.relative_to(root).as_posix()
        if path.is_dir() and relative == "probes":
            continue
        if not path.is_file() or path.stat().st_size > 262144:
            raise ValueError("Unexpected or oversized discovery entry")
        actual.add(relative)
    if actual != expected:
        raise ValueError("Incomplete Manager discovery collection")
    blobs = _snapshot(root, expected)
    if blobs["COMPLETE.txt"] != b"SyncScan collection finalized. See completion.json for outcome.\n":
        raise ValueError("Missing finalization marker")
    hashes = {}
    for line in blobs["CHECKSUMS.cksum"].decode().splitlines():
        match = re.fullmatch(r"([0-9]+)\s+([0-9]+)\s+([A-Za-z0-9_./-]+)", line)
        if not match:
            raise ValueError("Malformed discovery checksum")
        crc, size, name = match.groups()
        if name not in files or name in hashes:
            raise ValueError("Duplicate or unexpected checksum entry")
        raw = blobs[name]
        if len(raw) != int(size) or cksum(raw) != int(crc):
            raise ValueError("Discovery checksum mismatch")
        hashes[name] = hashlib.sha256(raw).hexdigest()
    if set(hashes) != files:
        raise ValueError("Missing discovery checksum")
    manifest = json.loads(blobs["manifest.json"], object_pairs_hook=unique_object)
    required = {"schema_version", "package_version", "kind", "run_id", "collection_id", "package_id", "profile_id", "vehicle_requests", "persistent_changes", "hardware_validated", "integrity", "completion", "feedback"}
    if (not isinstance(manifest, dict) or set(manifest) != required or type(manifest["schema_version"]) is not int or manifest["schema_version"] != 2
            or manifest["package_version"] not in ("0.2.0", "0.4.0", "0.5.0", "0.5.1") or manifest["kind"] != "system-metadata" or manifest["run_id"] != "run-001"
            or manifest["completion"] not in ("complete", "partial", "failed")
            or type(manifest["vehicle_requests"]) is not int or manifest["vehicle_requests"] != 0
            or manifest["persistent_changes"] is not False or manifest["hardware_validated"] is not False
            or manifest["integrity"] != "posix-cksum" or manifest["feedback"] not in ("instutility", "popup", "unavailable")):
        raise ValueError("Unsupported or unsafe Manager discovery manifest")
    for key in ("collection_id", "package_id", "profile_id"):
        if not isinstance(manifest[key], str) or str(uuid.UUID(manifest[key])) != manifest[key]:
            raise ValueError("Invalid discovery association")
    receipt = json.loads(blobs["completion.json"], object_pairs_hook=unique_object)
    if (not isinstance(receipt, dict) or set(receipt) != {"schema_version", "collection_id", "outcome", "required_probes", "finished_probes", "background_collection_finished", "integrity_required", "flush_required", "notification_gate", "hardware_validated"}
            or any(type(receipt[key]) is not int for key in ("schema_version", "required_probes", "finished_probes"))
            or receipt["schema_version"] != 2 or receipt["collection_id"] != manifest["collection_id"] or receipt["outcome"] != manifest["completion"]
            or receipt["required_probes"] != len(probes) or receipt["finished_probes"] != len(probes)
            or any(receipt[key] is not True for key in ("background_collection_finished", "integrity_required", "flush_required"))
            or receipt["notification_gate"] != "launcher-and-collector-exit" or receipt["hardware_validated"] is not False):
        raise ValueError("Invalid discovery completion receipt")
    reader = csv.DictReader(io.StringIO(blobs["index.tsv"].decode()), delimiter="\t")
    if reader.fieldnames != ["name", "exit_code", "bytes", "crc", "path"]:
        raise ValueError("Invalid discovery index")
    rows, indexed = list(reader), set()
    for row in rows:
        name = row.get("name")
        if (set(row) != {"name", "exit_code", "bytes", "crc", "path"} or name not in probes or name in indexed
                or row["path"] != f"probes/{name}.txt" or not isinstance(row["exit_code"], str) or not re.fullmatch(r"[0-9]{1,3}", row["exit_code"])):
            raise ValueError("Invalid discovery probe receipt")
        raw = blobs[row["path"]]
        if not 0 <= int(row["exit_code"]) <= 255 or len(raw) != int(row["bytes"]) or cksum(raw) != int(row["crc"]):
            raise ValueError("Probe receipt does not match its data")
        indexed.add(name)
    if indexed != probes:
        raise ValueError("Discovery activities did not finish")
    if modern:
        policy = json.loads(blobs["storage-preflight.json"], object_pairs_hook=unique_object)
        expected_policy = {"schema_version": 1, "policy": "metadata-only-0.4", "safe_housekeeping_authorized": True,
                           "cleanup": "skipped-unqualified", "deleted_files": 0, "recovered_bytes": 0,
                           "before_after_measured": True, "max_output_bytes": 1048576, "max_file_bytes": 32768,
                           "max_seconds": 180, "usb_reserve_kib": 2048}
        if (not isinstance(policy, dict) or set(policy) != set(expected_policy) | {"comprehensive"}
                or any(type(policy[k]) is not type(v) or policy[k] != v for k, v in expected_policy.items())
                or type(policy["comprehensive"]) is not bool
                or any(len(blobs[f"probes/{p}.txt"]) > 32768 for p in probes)
                or sum(map(len, blobs.values())) > 1048576):
            raise ValueError("Invalid storage safety preflight")
        if policy["comprehensive"] is False and manifest["completion"] == "complete":
            raise ValueError("Limited storage preflight contradicts complete outcome")
    if manifest["completion"] == "complete" and any(r["exit_code"] != "0" for r in rows):
        raise ValueError("Successful outcome contradicts failed probes")
    if manifest["feedback"] == "unavailable" and manifest["completion"] != "failed":
        raise ValueError("Graphical prerequisite failure contradicts collection outcome")
    utilities = {}
    for line in blobs["capabilities.tsv"].decode().splitlines():
        pair = line.split("\t")
        if len(pair) != 2 or pair[0] not in UTILITIES or pair[0] in utilities or pair[1] not in ("true", "false"):
            raise ValueError("Invalid capability inventory")
        utilities[pair[0]] = pair[1]
    if set(utilities) != UTILITIES:
        raise ValueError("Missing capability inventory")
    progress = list(csv.DictReader(io.StringIO(blobs["status.tsv"].decode()), delimiter="\t"))
    stages = 18 if modern else 15
    if len(progress) != stages or [p.get("completed") for p in progress] != [str(i) for i in range(stages)] or any(p.get("total") != str(stages) for p in progress):
        raise ValueError("Progress activities did not finish")
    result = (root, manifest, hashes, rows)
    return (*result, blobs) if include_data else result
