#!/usr/bin/env python3
"""Pinned permissive FatFs, read-only guest and isolated owned-image host writer."""
import re,shutil
from syncscan.package import ROOT
from syncscan.engineering_source import verified_source
COMMIT='4f60a12c58c3de4246857ad87c40239ecd93349b'
ARCHIVE='f78729df49629f6c71191784efd58a72a6a565f4e63c394cedf2d97f728b4bbd'
TREE='0a1c3e8f82b8bbd8dccc4604c13c8c56fe365ac7850a243f1e711fdcac8fac08'
def source(ex):
 return verified_source(ex.t.root/'sources'/('fatfs-'+COMMIT[:12]),repository='zephyrproject-rtos/fatfs',commit=COMMIT,archive_sha256=ARCHIVE,tree_sha256=TREE,select=lambda p:str(p) in {'ff.c','include/ff.h','include/ffconf.h','include/diskio.h','README'})
def prepare(ex,host=False):
 tree=source(ex);folder=ex.t.root/'build'/('fatfs-host' if host else 'fatfs-guest');folder.mkdir(exist_ok=True)
 for name in ['ff.h','ffconf.h','diskio.h']:shutil.copyfile(tree/'include'/name,folder/name)
 shutil.copyfile(tree/'ff.c',folder/'ff.c');config=(folder/'ffconf.h').read_text()
 for key,value in {'FF_FS_READONLY':0 if host else 1,'FF_USE_MKFS':1 if host else 0,'FF_CODE_PAGE':437,'FF_FS_NORTC':1}.items():config=re.sub(r'(#define\s+'+key+r'\s+)\d+',lambda m:m[1]+str(value),config)
 (folder/'ffconf.h').write_text('/* ALTERED private profile: bounded own images; guest is read only. */\n'+config)
 return folder

def build(ex,hub=False):
 folder=prepare(ex);shutil.copyfile(ROOT/'emulation/compat/usb_storage.c',folder/'usb_storage.c')
 # The upstream private integer definitions use only ISO C99 types.
 inc=ex.t.root/'build'/('usb-hub-compat/include' if hub else 'usb-msc-compat/include')
 (inc/'string.h').write_text((ROOT/'platforms/qnx/analysis-include/string.h').read_text()+'\nchar *strchr(const char *,int);\n')
 flags=[*ex.flags,'-DSYNCSCAN_INERT_LINK_ANALYSIS=1','-DFS_FATFS_WINDOW_ALIGNMENT=4','-DCFG_TUH_MSC=1','-DCFG_TUH_MSC_MAXLUN=1',*(['-DCFG_TUH_HUB=1','-DCFG_TUH_DEVICE_MAX=2','-DSS_USB_INTERLEAVE_TEST'] if hub else []),'-I',folder,'-I',inc,'-I',ex.t.root/'sources/tinyusb-86ad6e56c170/src']
 flags[flags.index('-I'):flags.index('-I')]=['-I',inc]
 outputs=[]
 for name in ['ff.c','usb_storage.c']:
  out=folder/(name+'.o');ex.t.command([*flags,'-c',folder/name,'-o',out],folder,'fat-compile-'+name,seconds=30);outputs.append(out)
 return outputs

def writer(ex):
 folder=prepare(ex,True);shutil.copyfile(ROOT/'emulation/compat/fat_image_writer.c',folder/'writer.c');out=folder/'fat-image-writer'
 ex.t.command(['/usr/bin/xcrun','clang','-std=c99','-O2','-DFS_FATFS_WINDOW_ALIGNMENT=4','-I',folder,folder/'ff.c',folder/'writer.c','-o',out],folder,'fat-host-writer-build',seconds=30)
 return out
