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
import decimal
import xml.etree.ElementTree as ET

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


PART_NUMBER = re.compile(r"[A-Z0-9]{4}-[0-9]{2}[A-Z][0-9]{3}-[A-Z0-9]{1,8}")
PACKAGE_KINDS = {"14G381": "application", "14G391": "voice", "14G421": "navigation", "14G422": "navigation-voice", "14G423": "gracenote", "14G424": "navigation-license", "14G658": "calibration"}
IMAGE_NAMES = {"apps.img", "syncapp.img", "voice.img", "gracenotes.img", "map.img", "nav_voice.img", "navimap.img", "ext.img"}

def package_observation(number, source):
    if not isinstance(number,str) or not PART_NUMBER.fullmatch(number):
        raise ValueError("Invalid package identifier")
    return {"part_number":number,"kind":PACKAGE_KINDS.get(number.split('-')[1],"unclassified"),
            "source":source,"exact_version":None,"sha256":None,
            "qualification":"reported identifier; exact package content and execution unverified"}


def executable_header(raw):
    """Bounded ELF metadata, never complete ARM/QNX calling-convention qualification."""
    try:
        text=raw.decode('ascii').strip()
        if not re.fullmatch(r'(?:[0-9a-fA-F]{2}[ \t\r\n]*){20}|(?:[0-9a-fA-F]{2}[ \t\r\n]*){64}',text):raise ValueError()
        header=bytes.fromhex(text)
        if header[:4]!=b'\x7fELF' or header[4] not in (1,2) or header[5] not in (1,2) or header[6]!=1:raise ValueError()
        order='little' if header[5]==1 else 'big'
        machine=int.from_bytes(header[18:20],order)
        flags=int.from_bytes(header[36:40] if header[4]==1 else header[48:52],order) if len(header)==64 else None
        return {"status":"observed-header","format":"ELF","bits":32 if header[4]==1 else 64,
                "endianness":order,"machine":machine,"machine_name":{40:'ARM',183:'AArch64',3:'i386',62:'x86-64'}.get(machine,'unknown'),
                "osabi_number":header[7],"flags":flags,"header_bytes":len(header),
                "arm_eabi_version":(flags>>24)&255 if machine==40 and flags is not None else None,
                "complete_abi_qualified":False,"hardware_validated":False}
    except (UnicodeDecodeError,ValueError):
        return {"status":"unavailable or invalid header","complete_abi_qualified":False,"hardware_validated":False}


def replication_inputs(blobs, successful, system, storage, interfaces, homebrew):
    markers={}
    if 'installed_packages' in successful:
        for line in blobs.get('probes/installed_packages.txt',b'').decode(errors='replace').splitlines()[:256]:
            match=re.fullmatch(r'([A-Z0-9]{4}-[0-9]{2}[A-Z][0-9]{3}-[A-Z0-9]{1,8})(?:[.]inf|_Version[.]inf)?',line)
            if match:markers[match[1]]=package_observation(match[1],'version-marker filename')
    firmware={}
    if 'firmware' in successful:
        for line in blobs['probes/firmware.txt'].decode(errors='replace').splitlines()[:32]:
            if re.fullmatch(r'(?i:version)\s*=\s*[0-9.]{1,32}',line):firmware.setdefault('sync_version',line.split('=',1)[1].strip())
            match=re.fullmatch(r'(?:Version Number = )?SYNCGen3[.]0_([0-9.]{1,32})(?:_PRODUCT)?',line)
            if match:firmware.setdefault('sync_version',match[1])
            match=re.fullmatch(r'Ford Part Number = ([A-Z0-9]{4}-14G381-[A-Z0-9]{1,8})',line)
            if match:
                firmware['sync_package']=match[1]
                markers[match[1]]=package_observation(match[1],'strict application Version.inf field')
            match=re.fullmatch(r'(APIM_PART_NUMBER|APIM_MODEL)=([A-Z0-9]{4}-14G371-[A-Z0-9]{1,8})',line)
            if match:firmware.setdefault('part_number',match[2])
            match=re.fullmatch(r'(CIP_VERSION|VIP_VERSION)=([0-9.]{1,32})',line)
            if match:firmware[match[1].lower()]=match[2]
    images=[]
    if 'package_images' in successful:
        images=sorted({line for line in blobs.get('probes/package_images.txt',b'').decode(errors='replace').splitlines()[:64] if line in IMAGE_NAMES})
    partitions=[]
    for item in storage['partitions']:
        measurement=item['after'] or item['before']
        if measurement:partitions.append(dict(measurement))
    header=executable_header(blobs.get('probes/executable_abi.txt',b'')) if 'executable_abi' in successful else executable_header(b'')
    missing=['APIM configuration requires an explicitly authorized sanitized snapshot; no private stores or device nodes read',
             'Package marker names are not mounted-image identity, exact build, binary checksum or entitlement proof',
             'Full QNX/ARM ABI, BSP/peripheral implementations and runtime licenses remain unqualified']
    if not firmware.get('part_number'):missing.append('Exact APIM hardware part number unavailable; official interrogator metadata can supply it')
    if not markers:missing.append('Installed package identifiers unavailable or marker inventory incomplete')
    return {"schema_version":1,"kind":"syncscan-apim-replication-inputs","source":"bounded discovery metadata",
            "apim":{"part_number":firmware.get('part_number'),"sync_version":firmware.get('sync_version'),"sync_package":firmware.get('sync_package'),"cip_version":firmware.get('cip_version'),"vip_version":firmware.get('vip_version')},
            "system":{**system,"executable_abi":header},"packages":[markers[n] for n in sorted(markers)],
            "package_inventory_complete":False,"partitions":partitions,"image_names":images,"interfaces":interfaces,
            "homebrew":dict(homebrew),"configuration":{"status":"not-collected","mutation_authority":False},
            "missing_components":missing,"hardware_validated":False,"live_transmit_enabled":False}


def interrogator_document(raw):
    """Parse an inert Ford document; quarantine invalid response values intact.

    Some genuine utilities emit XML-forbidden control characters in unavailable
    DID responses. Only a complete, simple Response body may be quarantined;
    its remaining text is never interpreted as a repaired measurement.
    """
    if not isinstance(raw,bytes) or not 1<=len(raw)<=1048576:raise ValueError('Interrogator input must be bounded bytes')
    try:
        encoding='utf-16' if raw.startswith((b'\xff\xfe',b'\xfe\xff')) else 'utf-8-sig'
        text=raw.decode(encoding)
    except UnicodeError as e:raise ValueError('Unsupported scan file encoding') from e
    if '<!' in text:raise ValueError('Declarations, DTDs, entities and comments are not accepted')
    marker='SYNCSCAN_QUARANTINED_FORD_RESPONSE'
    if marker in text:raise ValueError('Reserved scan response marker')
    forbidden=re.compile('[\x00-\x08\x0b\x0c\x0e-\x1f]')
    quarantined=0
    def response(match):
        nonlocal quarantined
        if not forbidden.search(match[3]):return match[0]
        quarantined+=1
        return match[1]+marker+match[4]
    text=re.sub(r'(<((?:[A-Za-z_][A-Za-z0-9_.-]*:)?Response)\s*>)([^<]*)(</\2\s*>)',response,text)
    if forbidden.search(text):raise ValueError('Invalid control character outside a scan response')
    try:root=ET.fromstring(text)
    except ET.ParseError as e:raise ValueError('Malformed interrogator XML') from e
    local=lambda tag:tag.rsplit('}',1)[-1]
    if local(root.tag)!='OTAModuleSnapShot':raise ValueError('Unsupported official interrogator root')
    nodes=[];stack=[(root,0)];unavailable=[];placeholders=0
    while stack:
        node,depth=stack.pop()
        if depth>24 or len(nodes)>=4096 or len(node.attrib)>32:raise ValueError('Interrogator structure limit exceeded')
        nodes.append(node);stack.extend((child,depth+1) for child in node)
        for child in node:
            missing=local(child.tag)=='Response' and (child.text==marker or (child.text or '').strip().casefold()=='blank')
            if missing:
                if child.text!=marker:placeholders+=1
                child.text=None
                number=node.get('didValue','').upper()
                unavailable.append(number if re.fullmatch('[A-F0-9]{4}',number) else 'unknown')
    return root,{'quarantined_response_count':quarantined,'unavailable_placeholder_count':placeholders,'unavailable_fields':sorted(set(unavailable)),
                 'original_modified':False,'recovered_values_used':False,'encoding':encoding}


def parse_interrogator(raw, *, document=None):
    """Independent read-only metadata adapter for Owner-supplied Ford log bytes.

    Format research: CyanLabs public v3 Interrogator.cs, GPL-3.0. No implementation
    copied. Only format facts are used. Do not archive the raw log: it may contain
    VIN/serial/MAC/certificate/configuration and personal installation information.
    No network fetch, script, DID command or configuration mutation is performed.
    """
    root,quality=interrogator_document(raw) if document is None else document
    local=lambda tag:tag.rsplit('}',1)[-1]
    if local(root.tag)!='OTAModuleSnapShot':raise ValueError('Unsupported official interrogator root')
    nodes=[];stack=[(root,0)]
    while stack:
        node,depth=stack.pop()
        if depth>24 or len(nodes)>=4096 or len(node.attrib)>32:raise ValueError('Interrogator structure limit exceeded')
        nodes.append(node);stack.extend((child,depth+1) for child in node)
    dids={};partitions={};apim={"part_number":None,"sync_package":None};packages={};ambiguous=set();observations=[]
    software_dids={'F111':'core_assembly','F113':'delivery_assembly','F124':'calibration','F188':'strategy','F10A':'sound_configuration','F16B':'illumination_configuration'}
    def response(node):
        children=[n for n in node if local(n.tag)=='Response']
        if len(children)!=1 or list(children[0]):raise ValueError('Ambiguous interrogator response')
        value=(children[0].text or '').strip()
        if len(value)>16384:raise ValueError('Interrogator response exceeds bound')
        return value
    for node in nodes:
        name=local(node.tag)
        if name=='DID':
            number=node.get('didValue','').upper();kind=node.get('didType','')
            recognized=number in ('8060','8061',*software_dids) or kind in ('ECU Delivery Assembly Number','Embedded Consumer Operating System Part Number')
            if not recognized:continue
            identity=(number,kind)
            if identity in dids:raise ValueError('Duplicate recognized DID')
            value=response(node);dids[identity]=value
            if not value:
                quality['unavailable_fields']=sorted(set(quality['unavailable_fields']+[number]))
                continue
            if number in software_dids:
                if not re.fullmatch(r'[A-Z0-9-]{4,64}',value):raise ValueError('Invalid reported module identifier')
                apim[software_dids[number]]=value
                if number=='F113':apim['part_number']=value
            elif kind=='ECU Delivery Assembly Number':
                if not re.fullmatch(r'[A-Z0-9]{4}-14G371-[A-Z0-9]{1,8}',value):raise ValueError('Invalid APIM part number')
                if apim['part_number'] is not None:raise ValueError('Ambiguous APIM identity')
                apim['part_number']=value
            elif kind=='Embedded Consumer Operating System Part Number':
                if not PART_NUMBER.fullmatch(value):raise ValueError('Invalid operating system package number')
                if apim['sync_package'] is not None:raise ValueError('Ambiguous operating system identity')
                apim['sync_package']=value;packages[value]=package_observation(value,'official interrogator reported software identifier')
            elif number in ('8060','8061'):
                compact=''.join(value.split())
                if not re.fullmatch(r'(?:[0-9a-fA-F]{2}){1,8192}',compact):raise ValueError('Invalid package identifier encoding')
                try:decoded=bytes.fromhex(compact).decode('ascii')
                except UnicodeDecodeError as e:raise ValueError('Non-ASCII package identifiers') from e
                parts=re.split(r'[\x00_\s]+',decoded)
                if len(parts)>256:raise ValueError('Too many reported packages')
                for part in parts:
                    if not part:continue
                    if not PART_NUMBER.fullmatch(part):raise ValueError('Invalid reported package identifier')
                    packages[part]=package_observation(part,'official interrogator package DID '+number)
        elif name=='PartitionHealth':
            mount=node.get('type','').rstrip('/') or '/'
            allowed={'/','/fs/images','/fs/rwdata','/fs/rwdata/quip','/fs/mp','/fs/mp/resources','/fs/Nuance','/fs/Nuance/grace','/fs/sd/MAP','/fs/tmpfs'}
            if mount not in allowed:continue
            def size(value):
                if not isinstance(value,str) or not re.fullmatch(r'[0-9]{1,12}(?:[.][0-9]{1,6})?[BKMGT]',value):raise ValueError('Invalid partition size')
                scale=1024**'BKMGT'.index(value[-1]);value=decimal.Decimal(value[:-1])*scale
                if not 0<=value<=2**63-1:raise ValueError('Out-of-range partition size')
                value=value.to_integral_value(rounding=decimal.ROUND_FLOOR)
                return int(value)
            total=size(node.get('total'));available=size(node.get('available'))
            if total<=0 or available>total:raise ValueError('Inconsistent partition capacity')
            observation={"mount":mount,"total_bytes":total,"available_bytes":available,"source":"official interrogator reported rounded metadata","precision":"approximate human-readable source units","filesystem":"unknown","writable":"unknown","protected":"unknown"}
            observations.append(observation)
            if mount in partitions or mount in ambiguous:
                ambiguous.add(mount);partitions.pop(mount,None)
            else:partitions[mount]=observation
    if not dids and not observations:raise ValueError('No supported interrogator metadata')
    attributes=[n for n in nodes if local(n.tag)=='AdditionalAttributes']
    reported={}
    if len(attributes)==1:
        ram=attributes[0].get('RAM','')
        if re.fullmatch('[0-9]{1,12}',ram) and 0<int(ram)<=2**40:reported['reported_ram_bytes']=int(ram)
        vmcu=attributes[0].get('vmcuVersion','')
        if re.fullmatch('[A-Za-z0-9_.-]{1,80}',vmcu):reported['reported_vmcu_version']=vmcu
        generated=attributes[0].get('logGeneratedDateTime','')
        if re.fullmatch(r'[0-9T:+.Z-]{10,40}',generated):reported['generated_timestamp_unverified']=generated
    quality['status']='partial' if quality['unavailable_fields'] else 'reported'
    if not packages and not observations and not any(apim.values()) and not reported:
        raise ValueError('The radio did not return readable identification, software or storage information')
    return {"schema_version":1,"kind":"syncscan-apim-replication-inputs","source":"owner-supplied official interrogator XML; metadata only",
            "source_sha256":hashlib.sha256(raw).hexdigest(),"apim":apim,
            "system":{"os":None,"release":None,"version":None,"architecture":None,"executable_abi":executable_header(b''),**reported},
            "collection_quality":quality,
            "packages":[packages[p] for p in sorted(packages)],"package_inventory_complete":False,
            "partitions":[partitions[p] for p in sorted(partitions)],"partition_observations":observations,"ambiguous_partition_mounts":sorted(ambiguous),"image_names":[],"interfaces":{},"homebrew":{},
            "configuration":{"status":"not imported; separate authorized sanitized snapshot required","mutation_authority":False},
            "privacy":{"raw_log_archived":False,"vin_serial_esn_mac_certificates_removed":True,"configuration_removed":True},
            "missing_components":["QNX build/architecture/complete ABI and homebrew dependencies unavailable from this metadata subset","Exact binary hashes, package entitlement and hardware qualification not established"],
            "hardware_validated":False,"live_transmit_enabled":False}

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
        "interface_inventory": {name: names(name) for name in ("devices", "ipc", "libraries", "executables", "boot_executables", "homebrew_tools", "graphics", "integration")},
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
    report["replication_inputs"] = replication_inputs(blobs,successful,report["system"],report["storage_inventory"],report["interface_inventory"],homebrew)
    observed=report['replication_inputs']['apim']
    report['hardware_inventory']={key:observed.get(source) or 'unknown' for key,source in (('apim_part_number','part_number'),('cip_version','cip_version'),('vip_version','vip_version'))}
    report['hardware_inventory']['qualification']='Captured metadata only; not authenticated hardware or live-interface qualification'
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
