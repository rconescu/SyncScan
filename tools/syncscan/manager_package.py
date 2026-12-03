"""Build the Manager-managed pass without proprietary FMods/QNX payloads."""
import hashlib
import json
import uuid
from .package import ROOT


def payload(profile, collection=None, package=None):
    profile = str(uuid.UUID(profile))
    collection = str(uuid.UUID(collection)) if collection else str(uuid.uuid4())
    package = str(uuid.UUID(package)) if package else str(uuid.uuid4())
    legacy = (ROOT / "discovery/SyncMyMod/autoinstall.sh").read_text()
    probe = legacy.split("probe() {", 1)[1].split("\nprobe os uname -s", 1)[0]
    collector = (ROOT / "discovery/manager/collector.template.sh").read_text().replace("@PROBE_FUNCTION@", "probe() {" + probe)
    folder = ROOT / "discovery/manager/SyncMyMod"
    files = {"DONTINDX.MSA": b"", "SyncMyMod/autoinstall.sh": (folder / "autoinstall.sh").read_bytes(),
             "SyncMyMod/collector.sh": collector.encode(), "SyncMyMod/finish.sh": (folder / "finish.sh").read_bytes(),
             "SyncMyMod/profile.id": (profile + "\n").encode(), "SyncMyMod/collection.id": (collection + "\n").encode(),
             "SyncMyMod/package.id": (package + "\n").encode()}
    manifest = {"schema_version": 2, "kind": "syncscan-discovery-package", "version": "0.2.0",
                "profile_id": profile, "collection_id": collection, "package_id": package,
                "pass": "system-and-interface-metadata", "hardware_validated": False,
                "feedback_qualification": "documented; physical qualification pending",
                "prerequisites": ["existing FMods Installer", "FMods Tools native notification utilities"],
                "files": {name: hashlib.sha256(raw).hexdigest() for name, raw in files.items()}}
    files["SyncMyMod/SyncScan-package.json"] = (json.dumps(manifest, indent=2, sort_keys=True) + "\n").encode()
    return files, manifest
