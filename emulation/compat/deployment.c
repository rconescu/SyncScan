/* Private engineering installer: existing production SSPK070 verifier, real
 * littlefs activation, exact OWN-code admission. Not QNX, USB, FMods or an
 * authorized physical installer. Key and permitted ELF hash are generated
 * outside Git per qualification run. No fallback to raw code on boot error.
 * Snapshot rollback is outside the live generation check's threat model.
 */
#include "syncscan/offline.h"
#include "deployment-trust.h"
enum {DEP_META=264,DEP_MAX=1048576,DEP_SLOT=16384};
static unsigned char deploy_meta[DEP_META];
struct deploy_reader {const unsigned char *data;size_t size,position;};
static size_t deploy_read(void *ctx,unsigned char *out,size_t n){struct deploy_reader *r=ctx;if(n>r->size-r->position)n=r->size-r->position;memcpy(out,r->data+r->position,n);r->position+=n;return n;}
static u32 dep_u32(const unsigned char *p){return (u32)p[0]|(u32)p[1]<<8|(u32)p[2]<<16|(u32)p[3]<<24;}
static int dep_read_file(const char *name,void *out,size_t size){int fd=open(name,O_RDONLY);unsigned char extra;ptrdiff_t n;if(fd<0)return -1;n=read(fd,out,size);if(n!=(ptrdiff_t)size||read(fd,&extra,1)!=0){close(fd);return -1;}return close(fd);}
static int dep_write_file(const char *name,const void *bytes,size_t size){int fd=open(name,O_CREAT|O_TRUNC|O_WRONLY,0600);if(fd<0)return -1;if(fs_write(fd,bytes,size)!=(ptrdiff_t)size||fsync(fd)){close(fd);return -1;}return close(fd);}
static int dep_verify(unsigned char *raw,size_t size,u32 generation,const unsigned char *base,ss_offline_result *result){
 ss_offline_trust trust;struct deploy_reader reader={raw,size,0};ss_offline_error error;
 memset(&trust,0,sizeof(trust));memcpy(trust.key,deploy_key,32);memcpy(trust.vehicle,deploy_vehicle,32);memcpy(trust.hardware,deploy_hardware,32);memcpy(trust.base,base,32);trust.generation=generation;trust.maximum_payload=DEP_MAX;
 error=ss_offline_verify(deploy_read,&reader,&trust,result);
 if(error){text("SS_INSTALL_VERIFY_REFUSED:");text(ss_offline_error_string(error));text("\n");return -1;}
 if(result->files!=1||(result->category!=1&&result->category!=8)||memcmp(raw+128,"SyncScan.elf\0",12)||result->payload_bytes!=deploy_app_bytes||memcmp(raw+200,deploy_app_hash,32)){text("SS_INSTALL_CODE_ALLOWLIST_REFUSED\n");return -1;}return 0;
}
static unsigned char *dep_current(ss_offline_result *result){unsigned char *raw;u32 n=deploy_app_bytes;
 if(dep_read_file("/activation",deploy_meta,DEP_META))return 0;
 raw=malloc(n+DEP_META);if(!raw)return 0;memcpy(raw,deploy_meta,232);memcpy(raw+232+n,deploy_meta+232,32);
 if(dep_read_file("/application",raw+232,n)||dep_verify(raw,n+DEP_META,dep_u32(raw+16)-1,raw+84,result)) {free(raw);return 0;}
 /* First generation must have a zero baseline, checked by the verifier. Later
  * state is a keyed package; this is not a hardware monotonic counter. */
 return raw;
}
static int ss_compat_install(void){u32 sector[128],size,i;unsigned char *candidate,*current;unsigned char base[32]={0};u32 generation=0;ss_offline_result old,result;struct stat st;int app_present;
 if(fs_mount())return -1;
 if(fstatat(-2,"/activation",&st,0)==0){current=dep_current(&old);if(!current){text("SS_INSTALL_EXISTING_STATE_CORRUPT\n");return -1;}generation=old.generation;memcpy(base,old.package_sha256,32);free(current);}else if(*__get_errno_ptr()!=ENOENT)return -1;
#ifdef SS_COMPAT_USB_PACKAGE
 {extern int ss_usb_load_bundle(unsigned char *,unsigned,unsigned *);candidate=malloc(DEP_MAX+DEP_META);if(!candidate)return -1;if(ss_usb_load_bundle(candidate,DEP_MAX+DEP_META,&size)){free(candidate);return -1;}}
#else
 mmc_sector(DEP_SLOT,sector,media_block_addressed);size=sector[0];if(sector[1]!=0x5353504b||size<DEP_META||size>DEP_MAX+DEP_META){text("SS_INSTALL_INPUT_BOUND_REFUSED\n");return -1;}
 candidate=malloc(size);if(!candidate)return -1;
 for(i=0;i<size;i+=512){unsigned n=size-i<512?size-i:512;mmc_sector(DEP_SLOT+1+i/512,sector,media_block_addressed);memcpy(candidate+i,sector,n);}
#endif
 if(dep_verify(candidate,size,generation,base,&result)){free(candidate);return -1;}
 app_present=fstatat(-2,"/application",&st,0)==0;
 if(app_present){unsigned char hash[32],*bytes=malloc(deploy_app_bytes);if(!bytes){free(candidate);return -1;}i=dep_read_file("/application",bytes,deploy_app_bytes);ss_sha256_hash(bytes,deploy_app_bytes,hash);free(bytes);if(i||memcmp(hash,deploy_app_hash,32)){free(candidate);text("SS_INSTALL_EXISTING_OBJECT_CORRUPT\n");return -1;}}
 else {if(*__get_errno_ptr()!=ENOENT||dep_write_file("/application.new",candidate+232,deploy_app_bytes)||renameat(-2,"/application.new",-2,"/application")){free(candidate);return -1;}}
 memcpy(deploy_meta,candidate,232);memcpy(deploy_meta+232,candidate+232+deploy_app_bytes,32);free(candidate);
 /* Object is immutable/read-back verified before atomic activation publish. */
 if(dep_write_file("/activation.new",deploy_meta,DEP_META)||renameat(-2,"/activation.new",-2,"/activation"))return -1;
 current=dep_current(&old);if(!current||old.generation!=result.generation){free(current);return -1;}free(current);
 {char line[120];snprintf(line,sizeof(line),"SS_INSTALL_AUTHENTICATED_GENERATION=%u CATEGORY=%u SECTORS=%u\n",result.generation,(unsigned)result.category,ss_fs_programmed_sectors());text(line);}return 0;
}
static void installed_boot(u32 *size){ss_offline_result result;unsigned char *raw=dep_current(&result);if(!raw)fail("installed application authentication or storage");*size=(u32)result.payload_bytes;memcpy((void *)0x82000000,raw+232,*size);free(raw);}
/* Only the independent VM's owned bootstrap record, never an APIM bootloader.
 * A verified installed object must exist before selecting its next cold boot. */
static int ss_compat_stage_installed_boot(void){ss_offline_result result;unsigned char *raw=dep_current(&result);u32 header[128],verified[128];if(!raw)return -1;free(raw);mmc_sector(0,header,media_block_addressed);if(header[0]!=0x4c455353u)return -1;header[1]=52;header[2]=1;media_write(0,header,media_block_addressed);mmc_sector(0,verified,media_block_addressed);if(memcmp(header,verified,512))return -1;text("SS_OWN_REFERENCE_NEXT_BOOT_AUTHENTICATED_OBJECT\n");return 0;}
