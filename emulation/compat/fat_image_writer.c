/* Own host adapter for reviewed FatFs. O_EXCL creates only a fresh regular
 * image in the isolated build sandbox. No physical device or mount API. */
#define _DARWIN_C_SOURCE
#include <stdio.h>
#include <stdlib.h>
#include <fcntl.h>
#include <unistd.h>
#include <sys/stat.h>
#include <string.h>
#include "ff.h"
#include "diskio.h"
static int disk=-1;
DSTATUS disk_initialize(BYTE p){return p?STA_NOINIT:0;}
DSTATUS disk_status(BYTE p){return p?STA_NOINIT:0;}
DRESULT disk_read(BYTE p,BYTE *out,LBA_t sector,UINT n){if(p||!n||sector>=131072||n>131072-sector)return RES_PARERR;return pread(disk,out,n*512,(off_t)sector*512)==(ssize_t)n*512?RES_OK:RES_ERROR;}
DRESULT disk_write(BYTE p,const BYTE *in,LBA_t sector,UINT n){if(p||!n||sector>=131072||n>131072-sector)return RES_PARERR;return pwrite(disk,in,n*512,(off_t)sector*512)==(ssize_t)n*512?RES_OK:RES_ERROR;}
DRESULT disk_ioctl(BYTE p,BYTE command,void *out){if(p)return RES_PARERR;switch(command){case CTRL_SYNC:return fsync(disk)?RES_ERROR:RES_OK;case GET_SECTOR_COUNT:*(LBA_t *)out=131072;return RES_OK;case GET_BLOCK_SIZE:*(DWORD *)out=1;return RES_OK;default:return RES_PARERR;}}
int main(int argc,char **argv){FATFS fs;FIL file;MKFS_PARM parameters={FM_FAT32,1,1,512,512};unsigned char work[4096],data[4096];UINT wrote;int input;ssize_t n;struct stat info;
 if(argc!=3||strncmp(argv[1],"/Users/",7)||strstr(argv[1],"/../")||!strstr(argv[1],"/Library/Caches/SyncScanEngineering/omap5-lab/build/"))return 2;
 disk=open(argv[1],O_CREAT|O_EXCL|O_RDWR|O_NOFOLLOW,0600);if(disk<0||fstat(disk,&info)||!S_ISREG(info.st_mode)||info.st_nlink!=1||ftruncate(disk,64*1024*1024))return 3;
 input=open(argv[2],O_RDONLY|O_NOFOLLOW);if(input<0||fstat(input,&info)||!S_ISREG(info.st_mode)||info.st_size>1048840||info.st_size<264)return 4;
 if(f_mkfs("0:",&parameters,work,sizeof(work))||f_mount(&fs,"0:",1)||f_open(&file,"0:/SYNCSCAN.SSP",FA_CREATE_NEW|FA_WRITE))return 5;
 while((n=read(input,data,sizeof(data)))>0)if(f_write(&file,data,(UINT)n,&wrote)||wrote!=(UINT)n)return 6;
 if(n<0||f_close(&file)||f_mount(0,"0:",0)||fsync(disk)||close(input)||close(disk))return 7;
 puts("SS_OWNED_FAT32_IMAGE_AND_PACKAGE_CREATED");return 0;
}
