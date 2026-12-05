/* Actual TinyUSB MSC/SCSI reads -> reviewed read-only FatFs -> bounded SSPK
 * bytes. No guest USB writes, fabricated transfer results or host path access. */
#include "tusb.h"
#include "ff.h"
#include "diskio.h"
extern int ss_usb_poll(void);
extern unsigned long long ss_compat_milliseconds(void);
extern void ss_usb_evidence(const char *);
static unsigned storage_address,transfer_done,transfer_ok,read_commands;
int ss_usb_storage_present(void){return storage_address!=0;}
/* Process stacks are virtually remapped; controller DMA requires a physical
 * identity-mapped address. Never hand a caller's low VA directly to EHCI. */
static unsigned char dma_sector[512] __attribute__((aligned(64)));
void tuh_msc_mount_cb(uint8_t a){if(storage_address||tuh_msc_get_block_size(a,0)!=512||!tuh_msc_get_block_count(a,0)||tuh_msc_get_block_count(a,0)>131072){ss_usb_evidence("SS_USB_MSC_UNSUPPORTED_CAPACITY\n");return;}storage_address=a;ss_usb_evidence("SS_USB_ACTUAL_MSC_READY\n");}
void tuh_msc_umount_cb(uint8_t a){if(storage_address==a){storage_address=0;transfer_done=1;transfer_ok=0;ss_usb_evidence("SS_USB_MSC_REMOVED\n");}}
static bool completed(uint8_t a,const tuh_msc_complete_data_t *d){transfer_ok=a==storage_address&&d->csw&&d->csw->status==0&&d->csw->data_residue==0;transfer_done=1;return true;}
DSTATUS disk_initialize(BYTE p){return p||!storage_address?STA_NOINIT:0;}
DSTATUS disk_status(BYTE p){return disk_initialize(p);}
DRESULT disk_read(BYTE p,BYTE *out,LBA_t lba,UINT count){UINT i;uint32_t blocks;if(p||!storage_address||!count)return RES_NOTRDY;blocks=tuh_msc_get_block_count(storage_address,0);if(lba>=blocks||count>blocks-lba||count>128)return RES_PARERR;
 for(i=0;i<count;i++){unsigned long long end=ss_compat_milliseconds()+2000;transfer_done=transfer_ok=0;
  if(!tuh_msc_read10(storage_address,0,dma_sector,lba+i,1,completed,0)){extern void ss_usb_dump(void);char line[128];snprintf(line,sizeof(line),"SS_USB_READ_SUBMIT_FAILED address=%u lba=%u ready=%u reads=%u\n",storage_address,(unsigned)(lba+i),tuh_msc_ready(storage_address),read_commands);ss_usb_evidence(line);ss_usb_dump();return RES_ERROR;}
  while(!transfer_done){if(ss_usb_poll()<0||ss_compat_milliseconds()>end){extern void ss_usb_dump(void);ss_usb_evidence("SS_USB_MSC_READ_TIMEOUT\n");ss_usb_dump();return RES_ERROR;}}
  if(!transfer_ok){ss_usb_evidence("SS_USB_SCSI_READ_FAILED\n");return RES_ERROR;}memcpy(out+i*512,dma_sector,512);read_commands++;
  if(read_commands<=3){char line[128];unsigned char *b=out+i*512;snprintf(line,sizeof(line),"SS_USB_READ lba=%u first=%02X%02X%02X%02X signature=%02X%02X\n",(unsigned)(lba+i),b[0],b[1],b[2],b[3],b[510],b[511]);ss_usb_evidence(line);}
#ifdef SS_USB_INTERLEAVE_TEST
  if(read_commands==10){extern int ss_usb_press_release_seen(void);unsigned long long end=ss_compat_milliseconds()+5000;
   ss_usb_evidence("SS_USB_MSC_INTERLEAVE_WAIT\n");
   while(!ss_usb_press_release_seen())if(ss_usb_poll()<0||ss_compat_milliseconds()>end){ss_usb_evidence("SS_USB_INTERLEAVED_INPUT_TIMEOUT\n");return RES_ERROR;}
   ss_usb_evidence("SS_USB_ACTUAL_HID_DURING_MSC_READ\n");
  }
#endif
 }return RES_OK;}
DRESULT disk_ioctl(BYTE p,BYTE command,void *out){if(p||!storage_address)return RES_NOTRDY;if(command==GET_SECTOR_COUNT){*(LBA_t *)out=tuh_msc_get_block_count(storage_address,0);return RES_OK;}return RES_PARERR;}
int ss_usb_load_bundle(unsigned char *out,unsigned capacity,unsigned *size){FATFS fs;FIL file;FRESULT result;UINT got;unsigned used=0;unsigned long long end=ss_compat_milliseconds()+5000;
 while(!storage_address){if(ss_usb_poll()<0||ss_compat_milliseconds()>end){ss_usb_evidence("SS_USB_MSC_ENUMERATION_TIMEOUT\n");return -1;}}
 result=f_mount(&fs,"0:",1);if(result!=FR_OK){char line[80];snprintf(line,sizeof(line),"SS_USB_FAT_MOUNT_FAILED result=%u\n",(unsigned)result);ss_usb_evidence(line);return -1;}
 if(f_open(&file,"0:/SYNCSCAN.SSP",FA_READ)!=FR_OK){f_mount(0,"0:",0);ss_usb_evidence("SS_USB_PACKAGE_NOT_FOUND\n");return -1;}
 if(f_size(&file)<264||f_size(&file)>capacity){f_close(&file);f_mount(0,"0:",0);return -1;}
 end=ss_compat_milliseconds()+45000;
 do{unsigned part=capacity-used>4096?4096:capacity-used;result=f_read(&file,out+used,part,&got);if(result!=FR_OK||ss_compat_milliseconds()>end){f_close(&file);f_mount(0,"0:",0);char line[160];snprintf(line,sizeof(line),"SS_USB_PACKAGE_READ_FAILED result=%u used=%u reads=%u deadline_over_ms=%llu\n",(unsigned)result,used,read_commands,ss_compat_milliseconds()>end?ss_compat_milliseconds()-end:0);ss_usb_evidence(line);return -1;}used+=got;}while(got&&used<capacity);
 result=f_close(&file);f_mount(0,"0:",0);if(result!=FR_OK)return -1;*size=used;
 {char line[128];snprintf(line,sizeof(line),"SS_USB_REAL_FAT_PACKAGE_BYTES=%u SCSI_READ10=%u\n",used,read_commands);ss_usb_evidence(line);}return 0;
}
