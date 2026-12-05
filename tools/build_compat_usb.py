#!/usr/bin/env python3
"""Reviewed MIT TinyUSB host/HID/EHCI subset; no scripts or SDK executed."""
import json,shutil
from syncscan.package import ROOT
from syncscan.packages import digest_file
from syncscan.integrity import atomic_json
from syncscan.engineering_source import verified_source

COMMIT='86ad6e56c1700e85f1c5678607a762cfe3aa2f47'
ARCHIVE='9f43fd2a745e2543a42ac79b99774c24155e6ef1e0d2ae3cb16ed4ffacf5c517'
TREE='f2c0a263d39595f2e53a5f75029dc9c4f3258e9b513db426ca0bef3cc4fbbfa2'

def build(ex,storage=False):
 source=verified_source(ex.t.root/'sources'/('tinyusb-'+COMMIT[:12]),repository='hathach/tinyusb',commit=COMMIT,archive_sha256=ARCHIVE,tree_sha256=TREE,select=lambda p:p.parts[0]=='src' or str(p)=='LICENSE')
 folder=ex.t.root/'build'/('usb-msc-compat' if storage else 'usb-compat');folder.mkdir(exist_ok=True)
 inc=folder/'include';shutil.copytree(ROOT/'platforms/qnx/analysis-include',inc,dirs_exist_ok=True)
 shutil.copyfile(ex.prefix.parent/'build/engine-link/platforms/qnx/analysis-include/stdint-gcc.h',inc/'stdint-gcc.h')
 (inc/'inttypes.h').write_text('#include <stdint.h>\n#define PRIu32 "u"\n#define PRIx32 "x"\n')
 shutil.copyfile(ROOT/'emulation/compat/tusb_config.h',inc/'tusb_config.h')
 shutil.copyfile(ROOT/'emulation/compat/usb_input.c',folder/'usb_input.c')
 # Standard EHCI adaptation, not ChipIdea/NXP speed/TT register assumptions.
 ehci=(source/'src/portable/ehci/ehci.c').read_text()
 ehci='/* ALTERED for standard QEMU EHCI in SyncScan reference. */\n'+ehci
 ehci=ehci.replace('EHCI_USBCMD_POS_FRAMELIST_SIZE','EHCI_USBCMD_FRAMELIST_SIZE_SHIFT')
 # QEMU advertises no programmable frame-list length. The first actual attempt
 # correctly refused the upstream256-frame assumption; use standard1024 entries.
 ehci=ehci.replace('#define FRAMELIST_SIZE_BIT_VALUE      2u','#define FRAMELIST_SIZE_BIT_VALUE      0u')
 # Actual CPU snapshot found ISR traversal at interval16 reading beyond four
 # allocated periodic heads. Retain the supported1/2/4/8ms topology, repeat it
 # across1024 frames, and explicitly refuse unsupported interrupt intervals.
 ehci=ehci.replace('i <= FRAMELIST_SIZE; i *= 2','i <= 8; i *= 2')
 ehci=ehci.replace('tu_min32(FRAMELIST_SIZE, interval_ms)','tu_min32(8, interval_ms)')
 ehci=ehci.replace('  list_insert(framelist + 3, head_8ms, EHCI_QTYPE_QHD);','  for(uint32_t i=3;i<FRAMELIST_SIZE;i+=8)list_insert(framelist+i,head_8ms,EHCI_QTYPE_QHD);')
 ehci=ehci.replace('  // TODO not support ISO yet','  if(ep_desc->bmAttributes.xfer==TUSB_XFER_INTERRUPT && ep_desc->bInterval>7)return false;\n  // TODO not support ISO yet')
 ehci=ehci.replace('return (tusb_speed_t) ehci_data.regs->portsc_bm.nxp_port_speed; // NXP specific port speed','return (ehci_data.regs->portsc & 4) ? TUSB_SPEED_HIGH : TUSB_SPEED_INVALID; // Standard EHCI: no companion driver')
 ehci=ehci.replace('  regs->nxp_tt_control = 0;','  /* No NXP TT register on this standard EHCI model. */')
 (folder/'ehci.c').write_text(ehci)
 # ehci.c retains includes relative to its original source directory.
 flags=[*ex.flags,'-I',inc,'-I',source/'src','-I',source/'src/portable/ehci',
 '-DSYNCSCAN_INERT_LINK_ANALYSIS=1','-DSS_QEMU_TABLET_DESCRIPTOR_FNV=0xb7b3e2b4u']
 flags[flags.index('-I'):flags.index('-I')]=['-I',inc]
 if storage:flags+=['-DCFG_TUH_MSC=1','-DCFG_TUH_MSC_MAXLUN=1']
 files=[source/'src'/p for p in ['tusb.c','common/tusb_fifo.c','host/usbh.c','class/hid/hid_host.c']+(['class/msc/msc_host.c'] if storage else [])]+[folder/'ehci.c',folder/'usb_input.c']
 outputs=[]
 for i,p in enumerate(files):
  out=folder/('usb-'+str(i)+'.o');ex.t.command([*flags,'-c',p,'-o',out],folder,'usb-compile-'+str(i),seconds=30);outputs.append(out)
 atomic_json(folder/'build-inputs.json',{'source_commit':COMMIT,'source_archive_sha256':ARCHIVE,'license':'MIT',
 'files':{str(p.relative_to(source)) if p.is_relative_to(source) else p.name:digest_file(p) for p in files},'physical_USB':False})
 return outputs
