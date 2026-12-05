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

def build(ex,storage=False,hub=False):
 if hub and not storage:raise ValueError('Concurrent hub qualification requires actual MSC and HID drivers')
 source=verified_source(ex.t.root/'sources'/('tinyusb-'+COMMIT[:12]),repository='hathach/tinyusb',commit=COMMIT,archive_sha256=ARCHIVE,tree_sha256=TREE,select=lambda p:p.parts[0]=='src' or str(p)=='LICENSE')
 folder=ex.t.root/'build'/('usb-hub-compat' if hub else 'usb-msc-compat' if storage else 'usb-compat');folder.mkdir(exist_ok=True)
 inc=folder/'include';shutil.copytree(ROOT/'platforms/qnx/analysis-include',inc,dirs_exist_ok=True)
 shutil.copyfile(ex.prefix.parent/'build/engine-link/platforms/qnx/analysis-include/stdint-gcc.h',inc/'stdint-gcc.h')
 (inc/'inttypes.h').write_text('#include <stdint.h>\n#define PRIu32 "u"\n#define PRIx32 "x"\n')
 shutil.copyfile(ROOT/'emulation/compat/tusb_config.h',inc/'tusb_config.h')
 shutil.copyfile(ROOT/'emulation/compat/usb_input.c',folder/'usb_input.c')
 # Standard EHCI adaptation, not ChipIdea/NXP speed/TT register assumptions.
 ehci=(source/'src/portable/ehci/ehci.c').read_text()
 ehci='/* ALTERED for standard QEMU EHCI in SyncScan reference. */\n'+ehci
 ehci=ehci.replace('EHCI_USBCMD_POS_FRAMELIST_SIZE','EHCI_USBCMD_FRAMELIST_SIZE_SHIFT')
 # EHCI1.0 section4.10.4 retires the actual qTD. A different endpoint's
 # interrupt can arrive before a newly attached qTD is fetched; its old QH
 # overlay is then inactive. Never publish completion from that stale overlay.
 observed='  if ( !qtd_overlay->active && qhd->attached_qtd != NULL ) {\n    ehci_qtd_t *pending=qhd->attached_qtd;\n    hcd_dcache_invalidate(pending,sizeof(ehci_qtd_t));\n    if(pending->active){\n      extern void ss_usb_evidence(const char *);static unsigned races;\n      if(races++<3)ss_usb_evidence("SS_EHCI_DEFER_UNRETIRED_QTD\\n");\n      return;\n    }'
 old='  if ( !qtd_overlay->active && qhd->attached_qtd != NULL ) {'
 if ehci.count(old)!=1:raise ValueError('Unexpected pinned EHCI completion structure')
 ehci=ehci.replace(old,observed)

 # QEMU advertises no programmable frame-list length. The first actual attempt
 # correctly refused the upstream256-frame assumption; use standard1024 entries.
 ehci=ehci.replace('#define FRAMELIST_SIZE_BIT_VALUE      2u','#define FRAMELIST_SIZE_BIT_VALUE      0u')
 # Actual CPU snapshot found ISR traversal at interval16 reading beyond four
 # allocated periodic heads. Retain the supported1/2/4/8ms topology, repeat it
 # across1024 frames, and explicitly refuse unsupported interrupt intervals.
 maximum=256 if hub else 8
 ehci=ehci.replace('i <= FRAMELIST_SIZE; i *= 2','i <= '+str(maximum)+'; i *= 2')
 ehci=ehci.replace('tu_min32(FRAMELIST_SIZE, interval_ms)','tu_min32('+str(maximum)+', interval_ms)')
 if hub:
  ehci=ehci.replace('ehci_qhd_t period_head_arr[4];','ehci_qhd_t period_head_arr[9];')
  begin=ehci.index('  // Build the polling interval tree');end=ehci.index('  head_1ms->terminate = 1;',begin)+len('  head_1ms->terminate = 1;')
  ehci=ehci[:begin]+'''  /* ALTERED: real 1..256ms periodic heads, repeating across1024 frames. */
  for(uint32_t i=0;i<9;i++){
    ehci_data.period_head_arr[i].int_smask=1;
    ehci_data.period_head_arr[i].qtd_overlay.halted=1;
  }
  for(uint32_t i=0;i<FRAMELIST_SIZE;i++){
    ehci_data.period_framelist[i].address=(uint32_t)&ehci_data.period_head_arr[0];
    ehci_data.period_framelist[i].type=EHCI_QTYPE_QHD;
  }
  for(uint32_t interval=2,index=1;interval<=256;interval*=2,index++)
    for(uint32_t i=interval/2-1;i<FRAMELIST_SIZE;i+=interval)
      list_insert(ehci_data.period_framelist+i,(ehci_link_t *)&ehci_data.period_head_arr[index],EHCI_QTYPE_QHD);
  ehci_data.period_head_arr[0].next.terminate=1;'''+ehci[end:]
  ehci=ehci.replace('(uint8_t) tu_min16( 1 << (interval-4), 255 )','(uint16_t) tu_min16( 1 << (interval-4), 256 )')
 else:ehci=ehci.replace('  list_insert(framelist + 3, head_8ms, EHCI_QTYPE_QHD);','  for(uint32_t i=3;i<FRAMELIST_SIZE;i+=8)list_insert(framelist+i,head_8ms,EHCI_QTYPE_QHD);')
 ehci=ehci.replace('  // TODO not support ISO yet','  if(ep_desc->bmAttributes.xfer==TUSB_XFER_INTERRUPT && ep_desc->bInterval>'+('12' if hub else '7')+')return false;\n  // TODO not support ISO yet')
 ehci=ehci.replace('return (tusb_speed_t) ehci_data.regs->portsc_bm.nxp_port_speed; // NXP specific port speed','return (ehci_data.regs->portsc & 4) ? TUSB_SPEED_HIGH : TUSB_SPEED_INVALID; // Standard EHCI: no companion driver')
 ehci=ehci.replace('  regs->nxp_tt_control = 0;','  /* No NXP TT register on this standard EHCI model. */')
 if hub:
  ehci+='''
/* ALTERED: bounded actual controller/queue-state failure diagnostics. */
extern void ss_usb_evidence(const char *);
void ss_ehci_dump(void){char line[200];
 for(unsigned i=0;i<QHD_MAX;i++){ehci_qhd_t *q=&ehci_data.qhd_pool[i];
  if(q->used){snprintf(line,sizeof(line),"SS_EHCI_QH i=%u dev=%u ep=%u pid=%u attached=%08x active=%u halt=%u error=%u remaining=%u next=%08x\\n",i,q->dev_addr,q->ep_number,q->pid,(unsigned)q->attached_qtd,q->qtd_overlay.active,q->qtd_overlay.halted,q->qtd_overlay.xact_err,q->qtd_overlay.total_bytes,(unsigned)q->next.address);ss_usb_evidence(line);}
 }
}
'''
 (folder/'ehci.c').write_text(ehci)
 header=(source/'src/portable/ehci/ehci.h').read_text()
 if hub:header=header.replace('uint8_t interval_ms;','uint16_t interval_ms;').replace('uint8_t TU_RESERVED[4];','uint8_t TU_RESERVED[2];')
 (folder/'ehci.h').write_text(header)
 # ehci.c retains includes relative to its original source directory.
 flags=[*ex.flags,'-I',inc,'-I',source/'src','-I',source/'src/portable/ehci',
 '-DSYNCSCAN_INERT_LINK_ANALYSIS=1','-DSS_QEMU_TABLET_DESCRIPTOR_FNV=0xb7b3e2b4u']
 flags[flags.index('-I'):flags.index('-I')]=['-I',inc]
 if storage:flags+=['-DCFG_TUH_MSC=1','-DCFG_TUH_MSC_MAXLUN=1']
 if hub:flags+=['-DCFG_TUH_HUB=1','-DCFG_TUH_DEVICE_MAX=2']
 files=[source/'src'/p for p in ['tusb.c','common/tusb_fifo.c','host/usbh.c','class/hid/hid_host.c']+(['class/msc/msc_host.c'] if storage else [])+(['host/hub.c'] if hub else [])]+[folder/'ehci.c',folder/'usb_input.c']
 if hub:
  flags+=['-I',source/'src/host']
  for name in ['usbh.c','hub.c']:
   original=source/'src/host'/name;traced='/* ALTERED: bounded actual enumeration observations only. */\nextern void ss_usb_trace(unsigned,unsigned);\n'+original.read_text()
   if name=='usbh.c':traced=traced.replace('static void process_enumeration(tuh_xfer_t* xfer) {','static void process_enumeration(tuh_xfer_t* xfer) {\n ss_usb_trace(7,(unsigned)xfer->user_data);')
   else:
    traced=traced.replace('  TU_ASSERT(tuh_edpt_open(dev_addr, desc_ep));','  ss_usb_trace(9,((unsigned)desc_ep->bInterval<<16)|tu_edpt_packet_size(desc_ep));\n  TU_ASSERT(tuh_edpt_open(dev_addr, desc_ep));')
    for signature,observation in [('bool hub_open(uint8_t rhport, uint8_t dev_addr, tusb_desc_interface_t const *itf_desc, uint16_t max_len)','ss_usb_trace(1,dev_addr);'),('bool hub_set_config(uint8_t dev_addr, uint8_t itf_num)','ss_usb_trace(2,dev_addr);'),('static void config_set_port_power (tuh_xfer_t* xfer)','ss_usb_trace(3,xfer->result);'),('static void config_port_power_complete (tuh_xfer_t* xfer)','ss_usb_trace(4,((unsigned)xfer->result<<16)|xfer->setup->wIndex);'),('static void hub_port_get_status_complete (tuh_xfer_t* xfer)','ss_usb_trace(6,xfer->result);')]:
     old=signature+'\n{'
     if traced.count(old)!=1:raise ValueError('Unexpected hub trace location')
     traced=traced.replace(old,old+'\n '+observation)
    traced=traced.replace('bool hub_xfer_cb(uint8_t dev_addr, uint8_t ep_addr, xfer_result_t result, uint32_t xferred_bytes) {','bool hub_xfer_cb(uint8_t dev_addr, uint8_t ep_addr, xfer_result_t result, uint32_t xferred_bytes) {\n ss_usb_trace(5,result);')
   derived=folder/name;derived.write_text(traced);files[files.index(original)]=derived
 outputs=[]
 for i,p in enumerate(files):
  out=folder/('usb-'+str(i)+'.o');ex.t.command([*flags,'-c',p,'-o',out],folder,'usb-compile-'+str(i),seconds=30);outputs.append(out)
 atomic_json(folder/'build-inputs.json',{'source_commit':COMMIT,'source_archive_sha256':ARCHIVE,'license':'MIT',
 'files':{str(p.relative_to(source)) if p.is_relative_to(source) else p.name:digest_file(p) for p in files},'physical_USB':False})
 return outputs
