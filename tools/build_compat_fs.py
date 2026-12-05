#!/usr/bin/env python3
"""Reviewed BSD-3-Clause littlefs on owned reference media, never APIM formatting."""
import shutil
from pathlib import Path
from syncscan.package import ROOT
from syncscan.engineering_source import verified_source

COMMIT='6cb4e86540eca0d9ba62500a298385c9d863c8be'
ARCHIVE='4803faf6db6c60093558a315a10c50926d2cfa5668a3f03fa2523fd09b10b747'
TREE='8e94c5f4c8b275b028ed76d13deed68103a5dc1e0318b14dca9680e22783408a'

def source(ex):
 return verified_source(ex.t.root/'sources'/('littlefs-'+COMMIT[:12]),repository='littlefs-project/littlefs',commit=COMMIT,archive_sha256=ARCHIVE,tree_sha256=TREE,select=lambda p:str(p) in {'lfs.c','lfs.h','lfs_util.c','lfs_util.h','LICENSE.md','DESIGN.md','SPEC.md'})

def build(ex,*,formatter=False,cut_after=None,deployment=False,usb_package=False,display=False,hub=False,gles=False,dma=False,pipes=False):
 if pipes and (formatter or deployment or usb_package or display or gles or cut_after):raise ValueError('Pipe/filesystem qualification is separate from formatter/deployment/graphics profiles')
 if gles and (not deployment or not usb_package or formatter):raise ValueError('Graphics installed runtime requires actual USB deployment, never formatting')
 if dma and not gles:raise ValueError('Shared graphics transfer requires GLES runtime')
 if usb_package and (not deployment or formatter):raise ValueError('USB package mode requires real deployment, never formatting')
 if display and (not usb_package or cut_after):raise ValueError('Native display requires installed USB/HID runtime, not a fault variant')
 if hub and not usb_package:raise ValueError('Hub qualification requires actual USB package delivery')
 if cut_after is not None and (type(cut_after) is not int or not 1<=cut_after<=16384):raise ValueError('Owned fault-injection bound')
 tree=source(ex);inc=ex.folder/'fs-include';shutil.copytree(ROOT/'emulation/compat/include',inc,dirs_exist_ok=True)
 (inc/'inttypes.h').write_text('#include <stdint.h>\n#define PRIu32 "u"\n#define PRIx32 "x"\n')
 (inc/'assert.h').write_text('void ss_lfs_assert_fail(void);\n#define assert(test) ((test)?(void)0:ss_lfs_assert_fail())\n')
 # Public C string declarations missing from the deliberately tiny earlier set.
 (inc/'string.h').write_text((ROOT/'platforms/qnx/analysis-include/string.h').read_text()+'\nsize_t strspn(const char *,const char *);size_t strcspn(const char *,const char *);char *strchr(const char *,int);\n')
 flags=[*ex.flags,'-I',tree,'-DSYNCSCAN_INERT_LINK_ANALYSIS=1','-DLFS_NO_DEBUG','-DLFS_NO_WARN','-DLFS_NO_ERROR','-DLFS_NO_MALLOC']
 flags[flags.index('-I'):flags.index('-I')]=['-I',inc]
 objects=[]
 for name in ['lfs.c','lfs_util.c']:
  out=ex.folder/(name+'.o');ex.t.command([*flags,'-c',tree/name,'-o',out],ex.folder,'fs-compile-'+name,seconds=30);objects.append(out)
 for name in ['filesystem.c','fs_api.h']:shutil.copyfile(ROOT/'emulation/compat'/name,ex.folder/name)
 if deployment:
  for name in ('deployment.c',):shutil.copyfile(ROOT/'emulation/compat'/name,ex.folder/name)
  import json
  ex.t.profile.write_text(ex.t.profile.read_text().replace('(allow file-read* ', '(allow file-read* (subpath '+json.dumps(str(ROOT/'core'))+') ',1))
 if usb_package:
  from build_compat_usb import build as usb_build
  from build_compat_fat import build as fat_build
  objects+=usb_build(ex,True,hub)+fat_build(ex,hub)
 runtime=ex.folder/('fs-hub-display-runtime.elf' if hub and display else 'fs-hub-runtime.elf' if hub else 'fs-installed-display-runtime.elf' if display else 'fs-usb-deploy-cut-'+str(cut_after)+'.elf' if usb_package and cut_after else 'fs-usb-deploy-runtime.elf' if usb_package else 'fs-formatter-runtime.elf' if formatter else 'fs-deploy-cut-'+str(cut_after)+'.elf' if deployment and cut_after else 'fs-deploy-runtime.elf' if deployment else 'fs-cut-'+str(cut_after)+'-runtime.elf' if cut_after else 'fs-runtime.elf')
 if pipes:
  for name in ['pipes.c','pipes_api.h','threads.c','threads.S']:shutil.copyfile(ROOT/'emulation/compat'/name,ex.folder/name)
  flags+=['-DSS_COMPAT_THREADS','-DSS_COMPAT_PIPES'];objects.append(ex.folder/'threads.S');runtime=ex.folder/'fs-pipes-runtime.elf'
 if gles:
  from syncscan.gles_transport import generate
  generate(ex.folder)
  for name in ['graphics.c','graphics_api.h','egl.c','gles.c']:shutil.copyfile(ROOT/'emulation/compat'/name,ex.folder/name)
  shutil.copyfile(ROOT/'emulation/graphics/bridge_protocol.h',ex.folder/'bridge_protocol.h')
  headers=Path.home()/'Library/Caches/SyncScanEngineering/software-graphics/sources/mesa-24.3.4/include'
  for name in ['EGL','GLES2','KHR']:shutil.copytree(headers/name,ex.folder/'egl-include'/name,dirs_exist_ok=True)
  flags+=['-I',ex.folder/'egl-include','-DSS_COMPAT_GRAPHICS','-DSS_COMPAT_EGL','-DSS_COMPAT_GLES']+(['-DSS_COMPAT_GRAPHICS_DMA'] if dma else [])
  runtime=runtime.with_name(runtime.stem+'-gles'+('-ram' if dma else '')+runtime.suffix)
 ex.t.command([*flags,'-static','-Wl,--build-id=none','-Wl,-T,runtime.ld','start.S','runtime.c',*objects,
 '-DSS_COMPAT_SERVICES','-DSS_COMPAT_EMMC','-DSS_COMPAT_FS',*(['-DSS_COMPAT_FS_FORMAT'] if formatter else []),
 *(['-DSS_COMPAT_FS_DEPLOY','-I',ROOT/'core/include',ROOT/'core/src/offline.c'] if deployment else []),
 *(['-DSS_COMPAT_USB','-DSS_COMPAT_USB_PACKAGE'] if usb_package else []),
 *(['-DSS_COMPAT_DISPLAY_HALT'] if display else []),
 *(['-DSS_COMPAT_FS_CUT_AFTER='+str(int(cut_after))] if cut_after else []),'-o',runtime],ex.folder,'fs-runtime-build',seconds=30)
 return runtime
