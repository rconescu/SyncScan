"""Offline, read-only import/comparison of a strict Motorcraft XML subset.

No downloading, feature decoding, checksum repair or vehicle commands. Files
remain unqualified data, even when the expected VIN and SHA-256 match.
"""
import hashlib
from pathlib import Path
import re
import xml.etree.ElementTree as ET
from .integrity import atomic_json
from .native import Native

VIN = re.compile(r"[A-HJ-NPR-Z0-9]{17}")
LABEL = re.compile(r"[0-9A-F]{3}-[0-9A-F]{2}-[0-9A-F]{2}")


def parse(path, expected_vin):
    if not VIN.fullmatch(expected_vin):
        raise ValueError("Expected VIN must contain 17 valid characters")
    path = Path(path)
    if not path.is_file() or path.is_symlink() or path.stat().st_size > 1_048_576:
        raise ValueError("Expected a regular XML file no larger than 1 MiB")
    raw = path.read_bytes()
    # Decode UTF-8 before checking declarations; do not accept UTF-16 evasions.
    text = raw.decode("utf-8-sig")
    if "<!" in text or "\x00" in text:
        raise ValueError("DTD, entities, comments and other declarations are not accepted")
    try:
        root = ET.fromstring(text)
    except ET.ParseError as exc:
        raise ValueError("Malformed As-Built XML") from exc
    if root.tag != "AS_BUILT_DATA":
        raise ValueError("Unsupported As-Built root")
    vehicles = root.findall("VEHICLE")
    if len(vehicles) != 1 or len(vehicles[0].findall("VIN")) != 1:
        raise ValueError("Exactly one vehicle and VIN are required")
    vehicle = vehicles[0]
    if (vehicle.findtext("VIN") or "").strip().upper() != expected_vin:
        raise ValueError("VIN association failed")
    if vehicle.find("ERROR") is not None:
        raise ValueError("Source reports incomplete/error data; review original file")
    modules = vehicle.findall("BCE_MODULE")
    if len(modules) != 1:
        raise ValueError("Exactly one BCE_MODULE section is supported")
    blocks = {}
    native = Native()
    nodes = list(root.iter())
    if len(nodes) > 16384:
        raise ValueError("XML node limit exceeded")
    for item in modules[0]:
        label = item.get("LABEL", "").upper()
        if item.tag != "DATA" or not LABEL.fullmatch(label) or label in blocks:
            raise ValueError("Invalid or duplicate As-Built label")
        codes = []
        for code in item:
            value = (code.text or "").strip().upper()
            if code.tag != "CODE" or list(code) or code.attrib or not re.fullmatch(r"(?:[0-9A-F]{2}){0,2}", value):
                raise ValueError("Unsupported As-Built code")
            codes.append(value)
        joined = "".join(codes)
        if not 1 <= len(codes) <= 3 or not 4 <= len(joined) <= 12:
            raise ValueError("Unsupported block length")
        if not native.block_valid(label, joined):
            raise ValueError("Shared configuration block validation failed")
        blocks[label] = joined
    if not blocks or len(blocks) > 4096:
        raise ValueError("Unsupported block count")
    return {"schema_version": 1, "kind": "offline-asbuilt", "vin": expected_vin,
            "source_sha256": hashlib.sha256(raw).hexdigest(), "blocks": blocks,
            "checksum_validation": "unqualified; byte syntax only", "vehicle_commands": False,
            "provenance": "Owner-supplied file; source authenticity and factory originality not established",
            "restoration_available": False}


def import_file(path, expected_vin, output):
    result = parse(path, expected_vin)
    atomic_json(output, result)
    return result


def compare(factory_path, current_path, vin, output):
    factory, current = parse(factory_path, vin), parse(current_path, vin)
    native = Native()
    result = {"schema_version": 1, "kind": "offline-asbuilt-comparison", "vin": vin,
        "factory_source_sha256": factory["source_sha256"], "current_source_sha256": current["source_sha256"],
        "restoration_available": False, "warning": "Differences can reflect retrofits, module replacement or service. No restoration recommendation is inferred.",
        "blocks": [{"label": label, "module": label.split("-")[0], "factory": factory["blocks"].get(label),
                    "current": current["blocks"].get(label), "different": native.block_compare(factory["blocks"][label], current["blocks"][label]) if label in factory["blocks"] and label in current["blocks"] else True,
                    "feature": "unknown", "validation": "byte comparison only"}
                   for label in sorted(set(factory["blocks"]) | set(current["blocks"]))]}
    atomic_json(output, result)
    return result
