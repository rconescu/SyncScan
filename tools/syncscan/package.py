"""Deterministic USB ZIP with a SHA-256 host manifest, no proprietary payloads."""
import hashlib
from pathlib import Path
import zipfile

ROOT = Path(__file__).resolve().parents[2]


def build(output):
    output = Path(output)
    output.mkdir(parents=True, exist_ok=True)
    payload = {
        "DONTINDX.MSA": b"",
        "SyncMyMod/autoinstall.sh": (ROOT / "discovery/SyncMyMod/autoinstall.sh").read_bytes(),
        "SYNC-SCAN-READ-ME.txt": (ROOT / "docs/USB-GUIDE.md").read_bytes(),
    }
    hashes = "".join(f"{hashlib.sha256(raw).hexdigest()}  {name}\n" for name, raw in sorted(payload.items()))
    payload["SHA256SUMS.txt"] = hashes.encode()
    package = output / "SyncScan-discovery-0.1.0.zip"
    with zipfile.ZipFile(package, "w", zipfile.ZIP_DEFLATED) as archive:
        for name, raw in sorted(payload.items()):
            info = zipfile.ZipInfo(name, (2026, 12, 2, 0, 0, 0))
            info.create_system = 3
            info.external_attr = (0o100755 if name.endswith(".sh") else 0o100644) << 16
            info.compress_type = zipfile.ZIP_DEFLATED
            archive.writestr(info, raw)
    (output / "SyncScan-discovery-0.1.0.zip.sha256").write_text(
        f"{hashlib.sha256(package.read_bytes()).hexdigest()}  {package.name}\n")
    return package
