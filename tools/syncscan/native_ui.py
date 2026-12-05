"""Reproducible SDL source build for our native application, never Ford code."""
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys
import tarfile
import tempfile
import time

from .assurance import private_root
from .integrity import atomic_json
from .packages import PackageCache, digest_file
from .package import ROOT
from .reference_download import acquire_reference

SDL='sdl2-source-2.32.10'

def source_inputs():
    from build_products import CORE
    sources=CORE+['platforms/portable/platform.c','platforms/portable/endurance.c','platforms/native/journal.c','apps/syncscan/native/main.c']
    paths=sources+['tools/syncscan/native_ui.py','tools/syncscan/reference_download.py','tools/generate_catalog.py','data/application.json','data/knowledge.json','data/providers.json']
    for folder,pattern in (('apps/syncscan/native','*'),('platforms/native','*.h'),('core/include','*.h')):
        paths += [str(p.relative_to(ROOT)) for p in (ROOT/folder).rglob(pattern) if p.is_file()]
    return {p:digest_file(ROOT/p) for p in sorted(set(paths))}

def arm_build(home,destination=None,zig=None):
    """Explicit Linux-musl cross compiler; never labels this a QNX build."""
    import shlex
    home=Path(home);destination=Path(destination) if destination else private_root(home/'native-development/build/arm-linux')
    destination=destination.resolve();destination.mkdir(parents=True,exist_ok=True)
    if zig is None:
        from .native_lab import NativeLab
        lab=NativeLab(home)
        try:zig,_,_=lab.prepare(lab.acquire())
        finally:lab.close()
    cache=private_root(home/'native-lab/compiler-cache')
    cc=destination/'arm-cc'
    for name,command in (('arm-cc','cc -target arm-linux-musleabihf -mcpu=cortex_a15'),('arm-ar','ar'),('arm-ranlib','ranlib')):
        wrapper=destination/name
        wrapper.write_text('#!/bin/sh\nexport ZIG_GLOBAL_CACHE_DIR='+shlex.quote(str(cache))+'\nexport ZIG_LOCAL_CACHE_DIR='+shlex.quote(str(cache))+'\nexec '+shlex.quote(str(zig))+' '+command+' "$@"\n');wrapper.chmod(0o700)
    return build(home,destination,cross=cc)

def verified_arm_binary(home):
    folder=Path(home)/'native-development/build/arm-linux';binary=folder/'syncscan_native';receipt=folder/'native-build.json'
    if not binary.is_file() or binary.is_symlink() or not receipt.is_file() or receipt.is_symlink():return None
    report=json.loads(receipt.read_text())
    if report.get('target')!='ARM Linux reference' or report.get('binary_sha256')!=digest_file(binary):raise ValueError('Native ARM application identity changed; preserving it for review')
    if report.get('source_sha256')!=source_inputs():return None
    return binary,report

def run(args,timeout=600):
    r=subprocess.run([str(x) for x in args],capture_output=True,text=True,timeout=timeout)
    if r.returncode:raise ValueError('Native build failed: '+r.stderr[-3000:]+r.stdout[-1500:])
    return r.stdout

def sdl_source(home):
    cache=PackageCache(Path(home)/'package-cache')
    try:
        acquire_reference(cache,SDL,'native-graphics-build')
        spec=cache.providers.packages[SDL];archive=cache.path(spec['sha256'])
        root=private_root(Path(home)/'native-development'/('sdl-'+spec['sha256'][:16]))
        ready=root/'source-ready.json';source=root/'SDL2-2.32.10'
        if ready.exists():
            inventory=json.loads(ready.read_text())
            if inventory.get('sha256')!=spec['sha256'] or not (source/'CMakeLists.txt').is_file():raise ValueError('Native source build needs repair')
            actual={str(p.relative_to(source)):digest_file(p) for p in source.rglob('*') if p.is_file() and not p.is_symlink()}
            if any(p.is_symlink() for p in source.rglob('*')) or actual!=inventory['files']:raise ValueError('Pinned native source changed; preserving it for review')
            return source,spec
        total=0
        omitted={'SDL2-2.32.10/android-project-ant/src':'../android-project/app/src/main/java','SDL2-2.32.10/android-project-ant/AndroidManifest.xml':'../android-project/app/src/main/AndroidManifest.xml'}
        with tarfile.open(archive,'r:gz') as t:
            members=t.getmembers()
            if len(members)>10000:raise ValueError('SDL source entry limit')
            names=set();safe=[]
            for m in members:
                p=Path(m.name)
                if m.issym() and omitted.get(m.name)==m.linkname:continue # Android-only aliases never materialized on this host.
                if p.is_absolute() or '..' in p.parts or not p.parts or p.parts[0]!='SDL2-2.32.10' or not (m.isfile() or m.isdir()) or m.size>16*1024**2:raise ValueError('Unsafe native source archive')
                if str(p) in names:raise ValueError('Duplicate native source archive entry')
                names.add(str(p));safe.append(m)
                total+=m.size
                if total>128*1024**2:raise ValueError('Native source expansion bound')
            with tempfile.TemporaryDirectory(prefix='.source-',dir=root) as staging:
                t.extractall(staging,members=safe,filter='data')
                if source.exists():raise ValueError('Unfinished source extraction needs review')
                Path(staging,'SDL2-2.32.10').rename(source)
        files={str(p.relative_to(source)):digest_file(p) for p in source.rglob('*') if p.is_file()}
        atomic_json(ready,{'sha256':spec['sha256'],'kind':'pinned-zlib-source','expanded_bytes':total,'executed_installers':False,'omitted_android_aliases':omitted,'files':files})
        return source,spec
    finally:cache.close()

def build(home,destination=None,*,cross=None):
    started=time.monotonic();source,spec=sdl_source(home)
    destination=Path(destination) if destination else private_root(Path(home)/'native-development/build/host')
    destination=destination.resolve();destination.mkdir(parents=True,exist_ok=True)
    sdl_build=destination/'sdl';args=['cmake','-S',source,'-B',sdl_build,'-DCMAKE_BUILD_TYPE=Release','-DSDL_SHARED=OFF','-DSDL_STATIC=ON','-DSDL_TEST=OFF','-DSDL_TESTS=OFF','-DSDL_AUDIO=OFF','-DSDL_HAPTIC=OFF','-DSDL_JOYSTICK=OFF','-DSDL_HIDAPI=OFF','-DSDL_SENSOR=OFF']
    if cross:
        args+=['-DCMAKE_SYSTEM_NAME=Linux','-DCMAKE_SYSTEM_PROCESSOR=arm','-DCMAKE_C_COMPILER='+str(cross),'-DCMAKE_AR='+str(Path(cross).with_name('arm-ar')),'-DCMAKE_RANLIB='+str(Path(cross).with_name('arm-ranlib')),'-DSDL_X11=OFF','-DSDL_WAYLAND=OFF','-DSDL_KMSDRM=OFF','-DSDL_OPENGL=OFF','-DSDL_OPENGLES=OFF','-DSDL_VIDEO=ON','-DCMAKE_C_FLAGS=-static']
        # CMake's cached compiler description can retain host ar/ranlib. State
        # the archive rules too; Darwin's ar must never consume ARM ELF objects.
        args += ['-DCMAKE_C_ARCHIVE_CREATE="'+str(Path(cross).with_name('arm-ar'))+'" qc <TARGET> <LINK_FLAGS> <OBJECTS>', '-DCMAKE_C_ARCHIVE_FINISH="'+str(Path(cross).with_name('arm-ranlib'))+'" <TARGET>']
    run(args);run(['cmake','--build',sdl_build,'--parallel','2'])
    from build_products import CORE
    from generate_catalog import generate
    catalog=generate(destination/'catalog.c')
    cc=[str(cross)] if cross else (['/usr/bin/xcrun','clang'] if sys.platform=='darwin' else ['cc'])
    sources=CORE+['platforms/portable/platform.c','platforms/portable/endurance.c','core/src/runtime.c','platforms/native/journal.c','apps/syncscan/native/main.c']
    sources=list(dict.fromkeys(sources))
    binary=destination/'syncscan_native'
    flags=['-std=c99','-D_POSIX_C_SOURCE=200809L','-O2','-Wall','-Wextra','-Werror','-I',ROOT/'core/include','-I',ROOT/'platforms/simulation','-I',ROOT/'platforms/native','-I',source/'include','-I',sdl_build/'include']
    libs=['-lm','-pthread'] if cross or sys.platform!='darwin' else ['-framework', 'Cocoa','-framework','IOKit','-framework','CoreVideo','-framework','ForceFeedback','-framework','Carbon','-framework','Metal','-framework','QuartzCore','-liconv']
    library=sdl_build/'libSDL2.a'
    run(cc+flags+[ROOT/x for x in sources]+[catalog,library]+libs+(['-static','-s'] if cross else [])+['-o',binary],timeout=180)
    receipt={'kind':'native-SyncScan-graphics-build','graphics':'SDL2 software renderer','SDL':spec,'source_sha256':source_inputs(),'binary_sha256':digest_file(binary),'binary_bytes':binary.stat().st_size,'target':'ARM Linux reference' if cross else os.uname().sysname,'qnx_compiled':False,'factory_sync_executed':False,'elapsed_seconds':round(time.monotonic()-started,3)}
    atomic_json(destination/'native-build.json',receipt)
    return binary,receipt
