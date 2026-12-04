"""Build the Manager-managed pass without proprietary FMods/QNX payloads."""
import hashlib
import json
import uuid
from .package import ROOT
from .integrity import cksum


def payload(profile, collection=None, package=None, inventory=True, entry_only=False):
    if type(inventory) is not bool:
        raise ValueError("Inventory selection must be explicit")
    profile = str(uuid.UUID(profile))
    collection = str(uuid.UUID(collection)) if collection else str(uuid.uuid4())
    package = str(uuid.UUID(package)) if package else str(uuid.uuid4())
    legacy = (ROOT / "discovery/SyncMyMod/autoinstall.sh").read_text()
    probe = legacy.split("probe() {", 1)[1].split("\nprobe os uname -s", 1)[0]
    probe = probe.replace("131072", "32768").replace("    name=$1", "    check_budget || exit 74\n    name=$1")
    probe = probe.replace("    # No filenames", "    check_budget || exit 74\n    # No filenames")
    probe = probe.replace("    # At the exact", "    output_bytes=$((output_bytes + $2))\n    # At the exact")
    probe = probe.replace(") | head -c 32768", ") | storage_stream \"$name\" | head -c 32768")
    probe = probe.replace('kill -TERM "$sleeper" 2>/dev/null || :; exit 0', 'kill -TERM "$sleeper" 2>/dev/null || :; [ -z "$sleeper" ] || wait "$sleeper" 2>/dev/null || :; exit 0')
    probe = probe.replace('wait "$sleeper"\n', 'wait "$sleeper" || :\n')
    for interval in ('4','1'):
        probe = probe.replace('sleep '+interval+' &', '(trap - 0; trap - TERM INT HUP; exec sleep '+interval+') &')
    probe = "run_probe() {" + probe
    wrapper = """
probe() {
    case "$1" in
        storage|storage_usb|storage_mounts|storage_after|os|release|version|architecture) ;;
        *) if [ "${comprehensive:-true}" = false ]; then
            check_budget || exit 74
            printf 'Skipped: private RAM capacity not established; metadata-only limited pass.\\n' > "$OUT/probes/$1.txt"
            set -- "$1" $(cksum "$OUT/probes/$1.txt")
            printf '%s\\t75\\t%s\\t%s\\tprobes/%s.txt\\n' "$1" "$3" "$2" "$1" >> "$OUT/index.tsv"
            return
        fi ;;
    esac
    run_probe "$@"
}
"""
    collector = (ROOT / "discovery/manager/collector.template.sh").read_text().replace("@PROBE_FUNCTION@", probe + wrapper).replace("@STORAGE_FUNCTIONS@", (ROOT / "discovery/manager/storage-preflight.sh").read_text())
    if not inventory:
        for line in ('probe installed_packages ls -1 /fs/rwdata/.Version\n', 'probe package_images ls -1 /fs/images\n', 'probe executable_abi od -An -t x1 -N64 /proc/boot/procnto\n'):
            collector = collector.replace(line, '')
        collector = collector.replace('"package_version":"0.5.1"','"package_version":"0.4.0"').replace('"required_probes":24,"finished_probes":24','"required_probes":21,"finished_probes":21')
    folder = ROOT / "discovery/manager/SyncMyMod"
    files = {"DONTINDX.MSA": b"", "SyncMyMod/autoinstall.sh": (ROOT / "discovery/manager/entry-test.sh").read_bytes(),
             "SyncMyMod/prerequisites.sh": (ROOT / "discovery/manager/prerequisites.sh").read_bytes(),
             "SyncMyMod/collector.sh": collector.encode(), "SyncMyMod/finish.sh": (folder / "finish.sh").read_bytes(),
             "SyncMyMod/profile.id": (profile + "\n").encode(), "SyncMyMod/collection.id": (collection + "\n").encode(),
             "SyncMyMod/package.id": (package + "\n").encode()}
    prerequisite = files["SyncMyMod/prerequisites.sh"]
    check = 'set -- $(cksum "$BASE/prerequisites.sh")\n[ "$1:$2" = "' + str(cksum(prerequisite))+':'+str(len(prerequisite))+'" ] || bootstrap_failure\n'
    files["SyncMyMod/autoinstall.sh"] = files["SyncMyMod/autoinstall.sh"].replace(b'. "$BASE/prerequisites.sh"',check.encode()+b'. "$BASE/prerequisites.sh"')
    ram_staging_bytes = len(files["SyncMyMod/collector.sh"]) + len(files["SyncMyMod/finish.sh"]) + 8192
    if ram_staging_bytes > 65536:
        raise ValueError("Discovery private RAM staging exceeds its qualified file budget")
    manifest = {"schema_version": 2, "kind": "syncscan-discovery-package", "version": "0.5.3",
                "profile_id": profile, "collection_id": collection, "package_id": package,
                "pass": "minimal-entry-test", "comprehensive_collection_enabled": False,
                "prerequisite_gate": "Refuse until Installer version and operational-liveness contract is qualified; no marker-only authorization",
                "replication_inventory": {"package_evidence": "version-marker filenames and strict application Version.inf fields; mounted-image hashes not established", "binary_copying": False, "configuration": "unavailable; separately authorized sanitized snapshot required", "executable_header_bytes": 64} if inventory else None, "hardware_validated": False,
                "storage_policy": {"safe_housekeeping_authorized": True, "internal_deletion_rules": [], "internal_cleanup": "skipped: no platform-qualified rules", "usb_reserve_kib": 2048, "max_output_bytes": 1048576, "max_file_bytes": 32768, "max_seconds": 180, "private_ram_limit_bytes": 65536, "ram_staging_budget_bytes": ram_staging_bytes},
                "feedback_qualification": "existing documented status surface attempted; no renderer launch or safe-removal claim",
                "installer_reference": {"version":"1.0", "source":"https://syncdb.fmods.net/mods/com.auron89.daemon", "archive_sha256":"9c1e8a54fe51bb0362d6fe717c3627f9d403c2ed0d3f170b9b80ec25b008b03e", "script_sha256":"5546df34d97214a3d78bf12c1ad66d7928cf639ab56ed6640b1be1bc41f5052a", "script_posix_cksum":974117259, "script_bytes":374, "runtime_qualified":False, "host_completion":"three post-child sync calls; no qualified completion acknowledgement"},
                "prerequisites": ["existing FMods Installer", "FMods Tools native notification utilities"],
                "files": {name: hashlib.sha256(raw).hexdigest() for name, raw in files.items()}}
    if entry_only:
        for name in ('collector.sh','finish.sh','prerequisites.sh'):
            files.pop('SyncMyMod/'+name)
        manifest['files']={name:hashlib.sha256(raw).hexdigest() for name,raw in files.items()}
        manifest['replication_inventory']=None
        manifest['prerequisites']=['Existing operational FMods Installer; no automatic installation or repair']
        manifest['storage_policy'].update(max_output_bytes=32768,max_file_bytes=8192,max_seconds=30,private_ram_limit_bytes=0,ram_staging_budget_bytes=0)
    files["SyncMyMod/SyncScan-package.json"] = (json.dumps(manifest, indent=2, sort_keys=True) + "\n").encode()
    return files, manifest
