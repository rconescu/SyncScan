#!/usr/bin/env python3
"""Reproducible local Manager build, bundled prerequisites and atomic install."""
import argparse
import fcntl
import hashlib
import json
import os
from pathlib import Path
import plistlib
import shutil
import subprocess
import tarfile
import tempfile
import urllib.request
import zipfile

ROOT = Path(__file__).resolve().parents[1]
URL = "https://github.com/astral-sh/python-build-standalone/releases/download/20261201/cpython-3.13.18%2B20261201-aarch64-apple-darwin-install_only_stripped.tar.gz"
SHA256 = "268742d897c489ab565f7d6d00079ddf27cf5960abae4901dfb9abe51a774474"
FULL_URL = "https://github.com/astral-sh/python-build-standalone/releases/download/20261201/cpython-3.13.18%2B20261201-aarch64-apple-darwin-pgo%2Blto-full.tar.zst"
FULL_SHA256 = "f0c9f1fd14eb4d934d5c7630a9003eabdcc6002ccaa82347709725ac0d7d10ed"


def run(args):
    subprocess.run(args, check=True, cwd=ROOT)


def bundle_budget(app):
    files=[p for p in app.rglob('*') if p.is_file() and not p.is_symlink()]
    apparent=sum(p.stat().st_size for p in files)
    ceiling=json.loads((ROOT/'data/storage.json').read_text())['budgets']['native_bundle_ceiling_bytes']
    if apparent>ceiling:raise RuntimeError('Native application exceeds its release storage budget')
    return {'release':'0.8.0','product':app.name,'apparent_installed_bytes':apparent,
            'allocated_blocks_bytes_estimate':sum(p.stat().st_blocks*512 for p in files),
            'ceiling_bytes':ceiling,'files':len(files),'hardware_validated':False,
            'physical_qnx_footprint':'unavailable; native runtime/graphics and target ABI unqualified'}


def archive_installation(app,archive):
    """Retain a verified rollback copy without an executable Spotlight duplicate."""
    app,archive=Path(app),Path(archive)
    if app.is_symlink() or archive.is_symlink():raise RuntimeError('Linked installation backup is protected')
    temporary=archive.with_suffix('.staging.zip')
    if temporary.exists() or temporary.is_symlink():raise RuntimeError('Previous backup staging needs review; original application preserved')
    try:
        with temporary.open('xb') as stream:
            with zipfile.ZipFile(stream,'w',compression=zipfile.ZIP_DEFLATED) as output:
                for path in app.rglob('*'):
                    if path.is_file():output.write(path,str(path.relative_to(app.parent)))
            stream.flush();os.fsync(stream.fileno())
        with zipfile.ZipFile(temporary) as check:
            if check.testzip() is not None:raise RuntimeError('Application rollback archive failed verification')
        os.replace(temporary,archive)
    finally:temporary.unlink(missing_ok=True)


def finish_bundle(app, stage, product, application_name, executable, install):
    output=ROOT / "dist"
    run(["/usr/bin/codesign", "--force", "--sign", "-", str(app)])
    run(["/usr/bin/codesign", "--verify", "--deep", "--strict", str(app)])
    footprint=bundle_budget(app)
    (output/(app.name+'.budget.json')).write_text(json.dumps(footprint,indent=2,sort_keys=True)+'\n')
    target = output / app.name
    # Old executable bundles must not remain discoverable as a competing app.
    # Preserve verified rollback ZIPs, not launchable legacy simulation products.
    for previous in (output / ("." + application_name + ".previous.app"), target):
        if previous.exists():
            active=subprocess.run(['/usr/sbin/lsof','-t','-a','-d','txt',str(previous/'Contents/MacOS'/executable)],capture_output=True,text=True)
            if active.stdout.strip(): raise RuntimeError('Close the previous '+application_name+' before updating; it is preserved.')
            run(["/usr/bin/codesign","--verify","--deep","--strict",str(previous)])
            archive=ROOT/"var"/(product+'-'+('legacy-build' if previous != target else 'previous-build')+'.zip')
            archive.parent.mkdir(exist_ok=True)
            archive_installation(previous,archive)
            subprocess.run(['/System/Library/Frameworks/CoreServices.framework/Frameworks/LaunchServices.framework/Support/lsregister','-u',str(previous)],capture_output=True)
            shutil.rmtree(previous)
    app.rename(target)
    shutil.rmtree(stage)
    if install:
        applications = Path("/Applications") if os.access("/Applications", os.W_OK) else Path.home() / "Applications"
        applications.mkdir(parents=True, exist_ok=True)
        destination = applications / target.name
        backup = ROOT / ("var/" + product + "-install-backup.app")
        if destination.exists():
            active=subprocess.run(['/usr/sbin/lsof','-t','-a','-d','txt',str(destination/'Contents/MacOS'/executable)],capture_output=True,text=True)
            if active.stdout.strip():raise RuntimeError('Close '+application_name+' before updating. The installed application is preserved.')
        if backup.exists():
            active=subprocess.run(['/usr/sbin/lsof','-t','-a','-d','txt',str(backup/'Contents/MacOS'/executable)],capture_output=True,text=True)
            if active.stdout.strip():raise RuntimeError('Close the older '+application_name+' before updating. Both installations are preserved.')
        # Existing installations/backups already occupy measured used space.
        # Count new staging and cross-filesystem backup copying at peak.
        backup_home=ROOT/'var';backup_home.mkdir(exist_ok=True)
        backup_copy=sum(bundle_budget(p)['apparent_installed_bytes'] for p in (destination,backup) if p.exists())
        if shutil.disk_usage(applications).free<footprint['apparent_installed_bytes']+backup_copy+4194304:
            raise RuntimeError('Insufficient Mac application staging/recovery capacity; installed app preserved')
        staging = applications / ("." + application_name + ".installing.app")
        if staging.exists(): shutil.rmtree(staging)
        shutil.copytree(target, staging, symlinks=True)
        run(["/usr/bin/codesign", "--verify", "--deep", "--strict", str(staging)])
        if destination.exists():
            registration='/System/Library/Frameworks/CoreServices.framework/Frameworks/LaunchServices.framework/Support/lsregister'
            if backup.exists():
                subprocess.run([registration,'-u',str(backup)],check=True,capture_output=True)
                archive_installation(backup,backup_home/(product+'-previous-backup.zip'))
                shutil.rmtree(backup)
            subprocess.run([registration,'-u',str(destination)],check=True,capture_output=True)
            shutil.move(str(destination), str(backup))
        staging.rename(destination)
        run(["/System/Library/Frameworks/CoreServices.framework/Frameworks/LaunchServices.framework/Support/lsregister", "-f", str(destination)])
        if backup.exists():
            archive_installation(backup,backup_home/(product+'-install-backup.zip'))
            shutil.rmtree(backup)
        subprocess.run(['/System/Library/Frameworks/CoreServices.framework/Frameworks/LaunchServices.framework/Support/lsregister','-u',str(target)],capture_output=True)
        print("Installed:", destination)
    return target


def build_radio(install=False):
    if os.uname().machine != "arm64": raise RuntimeError("This build targets Apple Silicon")
    executable="SyncScanSimulator";name="SYNC 3 Simulator"
    run(["/usr/bin/xcrun","swift","build","--package-path","manager","-c","release","--jobs","2","--product",executable])
    binaries=Path(subprocess.check_output(["/usr/bin/xcrun","swift","build","--package-path","manager","-c","release","--show-bin-path"],cwd=ROOT,text=True).strip())
    output=ROOT/"dist";output.mkdir(exist_ok=True)
    stage=Path(tempfile.mkdtemp(prefix=".radio-build-",dir=output));app=stage/(name+".app");contents=app/"Contents"
    resources=contents/"Resources";(contents/"MacOS").mkdir(parents=True);resources.mkdir()
    shutil.copy2(binaries/executable,contents/"MacOS"/executable)
    run(["/usr/bin/xcrun","swift","manager/Icon.swift",str(resources/"ManagerIcon.icns"),str(ROOT/"assets/syncscan-truck.svg"),"simulator"])
    with (contents/"Info.plist").open("wb") as f:
        plistlib.dump({"CFBundleIdentifier":"com.syncscan.simulator","CFBundleExecutable":executable,"CFBundleName":name,"CFBundleDisplayName":name,"CFBundlePackageType":"APPL","CFBundleShortVersionString":"0.8.0","CFBundleVersion":"26","LSMinimumSystemVersion":"14.0","NSHighResolutionCapable":True,"CFBundleIconFile":"ManagerIcon"},f)
    sources=[ROOT/"manager/Package.swift",ROOT/"manager/Sources/SyncScanSimulator/App.swift",*sorted((ROOT/"manager/Sources/RadioEmulation").glob("*.swift"))]
    receipt={"kind":"native-radio-shell","source_sha256":{str(p.relative_to(ROOT)):hashlib.sha256(p.read_bytes()).hexdigest() for p in sources},"guest_display":"RFB actual pixels only; no factory reconstruction","reference":"SYNC3.4.23188","operating_environment_available":False,"QNX_booted":False,"factory_SYNC_booted":False}
    (resources/"source-receipt.json").write_text(json.dumps(receipt,indent=2)+"\n")
    manifest={str(p.relative_to(resources)):hashlib.sha256(p.read_bytes()).hexdigest() for p in resources.rglob("*") if p.is_file()}
    (resources/"components.json").write_text(json.dumps(manifest,indent=2)+"\n")
    return finish_bundle(app,stage,"simulator",name,executable,install)


def build(install=False, product="manager"):
    if product=="simulator": return build_radio(install)
    if product!="manager": raise ValueError("Unsupported product")
    executable = "SyncScanManager" if product == "manager" else "SyncScanSimulator"
    application_name = "SyncScan Manager" if product == "manager" else "SYNC 3 Simulator"
    identifier = "com.syncscan.manager" if product == "manager" else "com.syncscan.simulator"
    if os.uname().machine != "arm64":
        raise RuntimeError("This Manager build targets Apple Silicon")
    cache = ROOT / "var/dependencies"
    cache.mkdir(parents=True, exist_ok=True)
    archive = cache / "cpython-3.13.18-aarch64.tar.gz"
    if not archive.exists():
        temporary = archive.with_suffix(".download")
        urllib.request.urlretrieve(URL, temporary)
        if hashlib.sha256(temporary.read_bytes()).hexdigest() != SHA256:
            temporary.unlink()
            raise RuntimeError("Bundled Python download failed its pinned SHA-256")
        temporary.rename(archive)
    if hashlib.sha256(archive.read_bytes()).hexdigest() != SHA256:
        raise RuntimeError("Cached Python archive failed verification; preserving it for review")
    full = cache / "cpython-3.13.18-full.tar.zst"
    if not full.exists():
        urllib.request.urlretrieve(FULL_URL, full.with_suffix(".download"))
        full.with_suffix(".download").rename(full)
    if hashlib.sha256(full.read_bytes()).hexdigest() != FULL_SHA256:
        raise RuntimeError("Runtime licensing metadata failed its pinned SHA-256")
    metadata = json.loads(subprocess.check_output(["/usr/bin/tar", "-xOf", str(full), "python/PYTHON.json"]))
    run(["/usr/bin/xcrun", "swift", "build", "--package-path", "manager", "-c", "release", "--jobs", "2", "--product", executable])
    if product == "manager":
        run(["/usr/bin/xcrun", "swift", "build", "--package-path", "manager", "-c", "release", "--jobs", "2", "--product", "SyncScanAgent"])
    run(["/usr/bin/xcrun", "swift", "build", "--package-path", "manager", "-c", "release", "--jobs", "2", "--product", "SyncScanDiskInventory"])
    binary_dir = Path(subprocess.check_output(["/usr/bin/xcrun", "swift", "build", "--package-path", "manager", "-c", "release", "--show-bin-path"], cwd=ROOT, text=True).strip())
    output = ROOT / "dist"
    output.mkdir(exist_ok=True)
    stage = Path(tempfile.mkdtemp(prefix=".manager-build-", dir=output))
    app = stage / (application_name + ".app")
    contents = app / "Contents"
    resources = contents / "Resources"
    (contents / "MacOS").mkdir(parents=True)
    resources.mkdir()
    run(["/usr/bin/xcrun", "swift", "manager/Icon.swift", str(resources / "ManagerIcon.icns"), str(ROOT / "assets/syncscan-truck.svg"), product])
    shutil.copy2(binary_dir / executable, contents / "MacOS" / executable)
    with (contents / "Info.plist").open("wb") as stream:
        plistlib.dump({"CFBundleIdentifier": identifier, "CFBundleExecutable": executable, "CFBundleName": application_name, "CFBundleDisplayName": application_name, "CFBundlePackageType": "APPL", "CFBundleShortVersionString": "0.8.0", "CFBundleVersion": "26", "LSMinimumSystemVersion": "14.0", "NSHighResolutionCapable": True, "NSRemovableVolumesUsageDescription": "SyncScan Manager prepares the USB drive you select and archives returned vehicle discovery data.", "NSLocalNetworkUsageDescription": "SyncScan connects only to tools on this Mac.", "CFBundleIconFile": "ManagerIcon"}, stream)
    shutil.copy2(binary_dir / "SyncScanDiskInventory", resources / "SyncScanDiskInventory")
    runtime = resources / "runtime"
    runtime.mkdir()
    with tarfile.open(archive) as tar:
        tar.extractall(runtime, filter="data")
    # Pip and its vendored build tools are unnecessary runtime dependencies.
    for path in (runtime / "python/lib/python3.13/site-packages").glob("pip*"):
        if path.is_dir(): shutil.rmtree(path)
    for path in (runtime / "python/bin").glob("pip*"):
        path.unlink()
    notices = resources / "licenses"
    notices.mkdir()
    (notices / "PYTHON.json").write_text(json.dumps(metadata, indent=2, sort_keys=True) + "\n")
    license_paths = set()
    def find_licenses(node):
        if isinstance(node, dict):
            value = node.get("license_path", [])
            for name in [value] if isinstance(value, str) else value:
                if not name.startswith("licenses/") or ".." in name:
                    raise RuntimeError("Unexpected runtime license path")
                license_paths.add(name)
            for value in node.values(): find_licenses(value)
        elif isinstance(node, list):
            for value in node: find_licenses(value)
    find_licenses(metadata)
    for relative in sorted(license_paths):
        content = subprocess.check_output(["/usr/bin/tar", "-xOf", str(full), "python/" + relative])
        (notices / Path(relative).name).write_bytes(content)
    engine = resources / "engine"
    for name in ("tools", "core", "data", "discovery", "simulator", "docs", "apps", "platforms", "cmake", "assets", "emulation"):
        shutil.copytree(ROOT / name, engine / name, ignore=shutil.ignore_patterns("__pycache__", "*.pyc", "verification.json"))
    shutil.copy2(ROOT / "CMakeLists.txt", engine / "CMakeLists.txt")
    from build_products import build_portable
    build_portable(engine / "build")
    from syncscan.knowledge import KnowledgeBase
    KnowledgeBase().build_database(engine / "data/sfkb-research.sqlite3")
    if product == "manager":
        agent = contents / "Library/LoginItems/SyncScan Import Agent.app/Contents"
        (agent / "MacOS").mkdir(parents=True)
        shutil.copy2(binary_dir / "SyncScanAgent", agent / "MacOS/SyncScanAgent")
        (agent / "Resources").mkdir()
        shutil.copy2(resources / "ManagerIcon.icns", agent / "Resources/AgentIcon.icns")
        with (agent / "Info.plist").open("wb") as stream:
            plistlib.dump({"CFBundleIdentifier": "com.syncscan.manager.agent", "CFBundleExecutable": "SyncScanAgent", "CFBundleName": "SyncScan Import Agent", "CFBundlePackageType": "APPL", "CFBundleVersion": "26", "CFBundleIconFile": "AgentIcon", "LSUIElement": True, "LSMinimumSystemVersion": "14.0"}, stream)
    (resources / "dependency-receipt.json").write_text(json.dumps({"python_version": "3.13.18", "architecture": "aarch64-apple-darwin", "source": URL, "archive_sha256": SHA256, "redistribution": "CPython and bundled dependency license notices retained in runtime"}, indent=2) + "\n")
    # Re-sign relocated native components; no Gatekeeper or quarantine bypass.
    signed = set()
    for path in app.rglob("*"):
        if path.is_file() and not path.is_symlink():
            with path.open("rb") as stream: magic = stream.read(4)
            if magic in (b"\xcf\xfa\xed\xfe", b"\xfe\xed\xfa\xcf", b"\xca\xfe\xba\xbe") and path.resolve() not in signed:
                subprocess.run(["/usr/bin/codesign", "--force", "--sign", "-", str(path)], check=True, capture_output=True)
                signed.add(path.resolve())
    if product == "manager":
        run(["/usr/bin/codesign", "--force", "--sign", "-", str(agent.parent)])
    # Code signing can change Mach-O bytes. Record final identities and paths
    # relative to Resources, not the ephemeral staging directory.
    product_receipt = engine / "build/products.json"
    built = json.loads(product_receipt.read_text())
    for name, binary in built["products"].items():
        binary["path"] = "engine/build/" + name
        binary["sha256"] = hashlib.sha256((engine / "build" / name).read_bytes()).hexdigest()
    built["paths_relative_to_resources"] = True
    product_receipt.write_text(json.dumps(built, indent=2, sort_keys=True) + "\n")
    manifest = {str(path.relative_to(resources)): hashlib.sha256(path.read_bytes()).hexdigest() for path in resources.rglob("*") if path.is_file()}
    (resources / "components.json").write_text(json.dumps(manifest, indent=2, sort_keys=True) + "\n")
    return finish_bundle(app, stage, product, application_name, executable, install)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--install", action="store_true")
    parser.add_argument("--product", choices=("manager", "simulator", "all"), default="manager")
    args = parser.parse_args()
    (ROOT/'var').mkdir(exist_ok=True)
    build_lock=os.open(ROOT/'var/macos-build.lock',os.O_CREAT|os.O_RDWR|os.O_NOFOLLOW|os.O_CLOEXEC,0o600)
    try:fcntl.flock(build_lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
    except BlockingIOError:raise SystemExit('Another application build is running. The installed apps are preserved; wait for that build to finish.')
    for product in ("manager", "simulator") if args.product == "all" else (args.product,):
        print(build(args.install, product))
