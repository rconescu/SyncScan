"""Reuse the MIT qnx-ifs parser for inert, bounded nested firmware inspection.

No firmware path is materialized. Only flat, non-executable ELF data and an
inventory are retained privately. Neither a bootable image nor an SDK is built.
"""
import json
import os
from pathlib import Path
import shutil
import subprocess
import tarfile
import tempfile
import urllib.request
from .assurance import private_root
from .integrity import atomic_json
from .package import ROOT
from .packages import digest_file
from .qnx_toolchain import Toolchain
from .reference_packages import QNX6Image, inspect_elf

IMAGES=('fordhmi/fordhmi.ifs','ifs/second-ifs','ifs/navicommon-ifs',
        'ifs/naviJob2sdk-ifs','ifs/navilocationservice-ifs','ifs/navi_nng-ifs',
        'ifs/quickapps-ifs','ifs/renderer-ifs')

def build_parser(root=None):
    root=private_root(root or Path.home()/'Library/Caches/SyncScanEngineering/ifs-tools')
    spec=json.loads((ROOT/'data/ifs-toolchain.json').read_text())
    prefix=private_root(root/'prefix')
    inputs={name:digest_file(ROOT/'tools/ifs-inspector'/name) for name in ('Cargo.toml','Cargo.lock','src/main.rs')}
    binary=root/'build/release/syncscan-ifs-inspector';receipt=root/'parser-build.json'
    if receipt.is_file() and not receipt.is_symlink():
        saved=json.loads(receipt.read_text())
        if saved.get('inputs')==inputs and saved.get('rust')==spec and binary.is_file() and not binary.is_symlink() and saved.get('binary_sha256')==digest_file(binary):return root,binary
    for component in spec['components']:
        archive=root/Path(component['url']).name
        if not archive.exists():
            temporary=archive.with_suffix('.partial')
            with urllib.request.urlopen(component['url'],timeout=45) as stream,temporary.open('xb') as out:
                total=0
                while chunk:=stream.read(1048576):
                    total+=len(chunk)
                    if total>160*1024**2:raise ValueError('Rust component size limit')
                    out.write(chunk)
                out.flush();os.fsync(out.fileno())
            if digest_file(temporary)!=component['sha256']:raise ValueError('Rust component integrity')
            temporary.rename(archive)
        if archive.is_symlink() or digest_file(archive)!=component['sha256']:raise ValueError('Rust component changed')
        # Installer scripts are never run. Merge only the official payload.
        with tempfile.TemporaryDirectory(dir=root) as staging:
            with tarfile.open(archive) as t:
                members=t.getmembers()
                if len(members)>10000 or sum(m.size for m in members)>768*1024**2:raise ValueError('Rust expansion limit')
                t.extractall(staging,filter='data')
            top=Path(staging)/archive.name.removesuffix('.tar.xz')
            part=component['component']
            payload=top/('rust-std-aarch64-apple-darwin' if part=='rust-std' else part)
            shutil.copytree(payload,prefix,dirs_exist_ok=True)
    t=Toolchain(root)
    source=private_root(root/'sources/inspector')
    for name in ('Cargo.toml','Cargo.lock','src/main.rs'):
        destination=source/name;destination.parent.mkdir(exist_ok=True)
        shutil.copyfile(ROOT/'tools/ifs-inspector'/name,destination)
    t.env.update({'PATH':str(prefix/'bin')+':'+t.env['PATH'],'CARGO_HOME':str(root/'home/cargo'),
                  'RUSTC':str(prefix/'bin/rustc'),'CARGO_TARGET_DIR':str(root/'build')})
    # Acquisition only: cargo fetch does not execute crate build scripts.
    subprocess.run([str(prefix/'bin/cargo'),'fetch','--locked'],cwd=source,env=t.env,check=True,timeout=300)
    t.command([prefix/'bin/cargo','build','--offline','--locked','--release','--jobs','2'],source,'ifs-build',seconds=300)
    binary=root/'build/release/syncscan-ifs-inspector'
    inputs={name:digest_file(ROOT/'tools/ifs-inspector'/name) for name in ('Cargo.toml','Cargo.lock','src/main.rs')}
    atomic_json(root/'parser-build.json',{'inputs':inputs,'binary_sha256':digest_file(binary),'rust':spec,'network_during_build':False,'firmware_executed':False})
    return root,binary

def validate_inventory(folder):
    """Validate helper output before metadata reaches the existing ELF parser."""
    folder=Path(folder);p=folder/'inventory.json'
    if p.is_symlink() or p.stat().st_size>8*1024**2:raise ValueError('IFS inventory size/type')
    report=json.loads(p.read_text())
    if report.get('parser')!='qnx-ifs 0.2.0' or report.get('executed') is not False:raise ValueError('IFS parser identity')
    entries=report.get('entries')
    if not isinstance(entries,list) or len(entries)>8192:raise ValueError('IFS entry count')
    seen=set();total=0
    for row in entries:
        name=row.get('path')
        if not isinstance(name,str) or len(name)>4096 or any(ord(c)<32 for c in name):raise ValueError('Unsafe IFS name')
        elf=row.get('elf')
        if elf is None:continue
        if not isinstance(elf,str) or not elf.endswith('.elf') or not elf[:-4].isdigit() or elf in seen:raise ValueError('Unsafe IFS object name')
        seen.add(elf);f=folder/elf
        if f.is_symlink() or not f.is_file() or f.stat().st_size>64*1024**2 or f.stat().st_mode&0o111:raise ValueError('Unsafe IFS object')
        total+=f.stat().st_size
        if total>256*1024**2:raise ValueError('IFS object budget')
        row['sha256']=digest_file(f)
        try:row['inspection']=inspect_elf(f)
        except ValueError as error:row['inspection_error']=str(error)[:240]
    return report

def analyze(inspection,root=None):
    root,binary=build_parser(root);inspection=Path(inspection).resolve()
    image=inspection/'image/apps.img';before=digest_file(image)
    images=private_root(root/'build/images');results={}
    t=Toolchain(root)
    with QNX6Image(image) as q:
        for source in IMAGES:
            node=q.inode(1)
            for component in source.split('/'):
                node=next(n for name,n in q.directory(node) if name==component)
            if node['size']>128*1024**2:raise ValueError('Nested IFS input budget')
            target=images/Path(source).name
            with tempfile.NamedTemporaryFile(dir=images,delete=False) as stream:
                os.chmod(stream.name,0o600)
                for offset in range(0,node['size'],1024**2):stream.write(q.data(node,offset,min(1024**2,node['size']-offset)))
                temporary=Path(stream.name)
            if target.exists():
                if target.is_symlink() or digest_file(target)!=digest_file(temporary):raise ValueError('Nested IFS changed; preserve for review')
                temporary.unlink()
            else:temporary.rename(target)
            sha=digest_file(target);destination=images/('objects-'+sha[:16])
            if not destination.exists():
                t.command([binary,target,destination],images,'inspect-'+target.name,seconds=45)
            report=validate_inventory(destination)
            report.update({'source_sha256':sha,'source_path':source})
            results[source]=report
    # The outer IFS is the updater boot environment, not assumed to be the
    # radio's normal boot image. Inspect it separately and never run it.
    outer=inspection/'outer/QNX-IFS'
    if outer.is_file() and not outer.is_symlink():
        sha=digest_file(outer);target=images/'ford-update-QNX-IFS'
        if outer.stat().st_size>128*1024**2:raise ValueError('Updater IFS size limit')
        if target.exists():
            if target.is_symlink() or digest_file(target)!=sha:raise ValueError('Updater IFS changed')
        else:shutil.copyfile(outer,target);target.chmod(0o600)
        destination=images/('objects-'+sha[:16])
        if not destination.exists():t.command([binary,target,destination],images,'inspect-updater-IFS',seconds=45)
        report=validate_inventory(destination)
        report.update({'source_sha256':sha,'source_path':'outer/QNX-IFS','scope':'Updater runtime; not normal radio boot qualification'})
        results['outer/QNX-IFS']=report
    if before!=digest_file(image):raise ValueError('Source image changed')
    result={'kind':'inert-nested-IFS-analysis','apps_image_sha256':before,'images':results,'firmware_executed':False,'physical_qualification':False}
    atomic_json(root/'nested-analysis.json',result)
    return result
