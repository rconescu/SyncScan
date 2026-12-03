#define _POSIX_C_SOURCE 200809L
#include "syncscan/offline.h"
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <fcntl.h>
#include <unistd.h>
#include <sys/stat.h>
#include <errno.h>
#include <limits.h>
#ifndef O_NOFOLLOW
#define O_NOFOLLOW 0
#endif
typedef struct {const uint8_t *raw;size_t size,at;} memory_reader;
static size_t read_bytes(void *context,uint8_t *out,size_t n){memory_reader *r=context;if(n>r->size-r->at)n=r->size-r->at;memcpy(out,r->raw+r->at,n);r->at+=n;return n;}
#ifdef __linux__
static uint64_t little64(const uint8_t *p){uint64_t n=0;unsigned i;for(i=0;i<8;i++)n|=(uint64_t)p[i]<<(i*8);return n;}
#endif
static int extract_reference(const uint8_t *raw,size_t size,const char *destination,const ss_offline_trust *trust,const ss_offline_result *result){
#ifdef __linux__
 const char *prefix="/mnt/internal/releases/.stage-";uint8_t vehicle[32],hardware[32];size_t at=128;uint32_t i;int directory;
 ss_sha256_hash("syncscan-linux-reference",24,vehicle);ss_sha256_hash("arm-linux-reference",19,hardware);
 if(memcmp(vehicle,trust->vehicle,32)||memcmp(hardware,trust->hardware,32)||strncmp(destination,prefix,strlen(prefix))||strchr(destination+strlen(prefix),'/')||strstr(destination,".."))return 0;
 directory=open(destination,O_RDONLY|O_DIRECTORY|O_NOFOLLOW);if(directory<0)return 0;
 for(i=0;i<result->files;i++){char name[64];uint64_t n;int fd;size_t written=0;
  if(at+104>size){close(directory);return 0;}memcpy(name,raw+at,64);name[63]=0;n=little64(raw+at+64);at+=104;
  if(strchr(name,'/')||n>size-at){close(directory);return 0;}
  fd=openat(directory,name,O_WRONLY|O_CREAT|O_EXCL|O_NOFOLLOW,0600);if(fd<0){close(directory);return 0;}
  while(written<n){ssize_t part=write(fd,raw+at+written,(size_t)n-written);if(part<=0){close(fd);close(directory);return 0;}written+=(size_t)part;}
  if(fsync(fd)){close(fd);close(directory);return 0;}close(fd);at+=(size_t)n;
 }
 if(fsync(directory)){close(directory);return 0;}close(directory);return 1;
#else
 (void)raw;(void)size;(void)destination;(void)trust;(void)result;return 0;
#endif
}
static int hex(const char *s,uint8_t *out){unsigned i;if(strlen(s)!=64)return 0;for(i=0;i<32;i++){int a,b;char x=s[2*i],y=s[2*i+1];a=x>='0'&&x<='9'?x-'0':x>='a'&&x<='f'?x-'a'+10:-1;b=y>='0'&&y<='9'?y-'0':y>='a'&&y<='f'?y-'a'+10:-1;if(a<0||b<0)return 0;out[i]=(uint8_t)(a*16+b);}return 1;}
static FILE *regular(const char *path,size_t bound){int fd=open(path,O_RDONLY|O_NOFOLLOW|O_NONBLOCK);struct stat s;FILE *f;if(fd<0)return NULL;if(fstat(fd,&s)||!S_ISREG(s.st_mode)||s.st_size<0||(uint64_t)s.st_size>bound){close(fd);return NULL;}f=fdopen(fd,"rb");if(!f)close(fd);return f;}
int main(int argc,char **argv){
 char sha[65];unsigned j;uint8_t *raw;size_t length;memory_reader reader;ss_offline_trust t;ss_offline_result r;ss_offline_error error;FILE *key,*package;char *end;unsigned long generation;uint8_t extra;
 if(argc!=7&&argc!=8)return 64;
 memset(&t,0,sizeof(t));
 if(!hex(argv[3],t.vehicle)||!hex(argv[4],t.hardware)||!hex(argv[5],t.base))return 64;
 errno=0;generation=strtoul(argv[6],&end,10);if(errno||!*argv[6]||*end||generation>UINT32_MAX)return 64;
 t.generation=(uint32_t)generation;t.maximum_payload=SS_OFFLINE_MAX_PAYLOAD;
 key=regular(argv[2],32);if(!key)return 65;if(fread(t.key,1,32,key)!=32||fread(&extra,1,1,key)){fclose(key);return 65;}fclose(key);
 package=regular(argv[1],SS_OFFLINE_MAX_PAYLOAD+SS_OFFLINE_HEADER_BYTES+SS_OFFLINE_MAX_FILES*SS_OFFLINE_RECORD_BYTES+32);if(!package)return 65;
 if(fseek(package,0,SEEK_END)||ftell(package)<0){fclose(package);return 65;}length=(size_t)ftell(package);rewind(package);
 raw=malloc(length?length:1);if(!raw){fclose(package);return 65;}if(fread(raw,1,length,package)!=length||fgetc(package)!=EOF||ferror(package)){free(raw);fclose(package);return 65;}fclose(package);
 /* A bounded immutable memory snapshot prevents changing USB bytes between
  * authentication and reference extraction. The core verifier itself streams. */
 reader.raw=raw;reader.size=length;reader.at=0;error=ss_offline_verify(read_bytes,&reader,&t,&r);
 if(error==SS_OFFLINE_OK&&argc==8&&!extract_reference(raw,length,argv[7],&t,&r))error=SS_OFFLINE_POLICY;
 memset(t.key,0,32);free(raw);
 if(error!=SS_OFFLINE_OK){printf("{\"verified\":false,\"error\":%u,\"physical_activation\":false}\n",(unsigned)error);return 1;}
 for(j=0;j<32;j++)snprintf(sha+2*j,3,"%02x",r.package_sha256[j]);
 printf("{\"package_sha256\":\"%s\",\"verified\":true,\"schema\":%u,\"category\":%u,\"generation\":%lu,\"files\":%lu,\"payload_bytes\":%llu,\"physical_activation\":false}\n",sha,r.schema,r.category,(unsigned long)r.generation,(unsigned long)r.files,(unsigned long long)r.payload_bytes);return 0;
}
