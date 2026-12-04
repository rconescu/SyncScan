#if defined(__APPLE__)
#define _DARWIN_C_SOURCE 1
#endif
#define _POSIX_C_SOURCE 200809L
#include "journal.h"
#include "syncscan/offline.h"
#include <sys/stat.h>
#include <fcntl.h>
#include <unistd.h>
#include <errno.h>
#include <string.h>
#include <stdio.h>
#include <time.h>

static void put(uint8_t *p,uint32_t v){unsigned i;for(i=0;i<4;i++)p[i]=(uint8_t)(v>>(8*i));}
static uint32_t get(const uint8_t *p){return (uint32_t)p[0]|((uint32_t)p[1]<<8)|((uint32_t)p[2]<<16)|((uint32_t)p[3]<<24);}
/* Walk from / using directory descriptors. A linked ancestor cannot redirect
 * recovery records. Callers must supply a canonical absolute private path. */
static int private_directory(const char *path){
 char copy[4096],*part,*next;int fd,child;struct stat s;
 if(!path||path[0]!='/'||strlen(path)>=sizeof(copy))return -1;
 strcpy(copy,path);fd=open("/",O_RDONLY|O_DIRECTORY);if(fd<0)return -1;
 part=copy+1;
 while(*part){
  next=strchr(part,'/');if(next)*next=0;
  if(!*part||!strcmp(part,".")||!strcmp(part,"..")){close(fd);return -1;}
  if(!next&&mkdirat(fd,part,0700)<0&&errno!=EEXIST){close(fd);return -1;}
  child=openat(fd,part,O_RDONLY|O_DIRECTORY|O_NOFOLLOW);close(fd);if(child<0)return -1;fd=child;
  if(!next)break;
  part=next+1;if(!*part){close(fd);return -1;}
 }
 if(fstat(fd,&s)<0||s.st_uid!=getuid()||(s.st_mode&0077)){close(fd);return -1;}
 return fd;
}
static int same_file(int fd,size_t maximum){struct stat s;return fstat(fd,&s)==0 && S_ISREG(s.st_mode) && s.st_uid==getuid() && s.st_nlink==1 && !(s.st_mode&0077) && s.st_size>=0 && (uint64_t)s.st_size<=maximum;}
static int write_all(int fd,const void *data,size_t n){const uint8_t *p=data;while(n){ssize_t r=write(fd,p,n);if(r<0 && errno==EINTR)continue;if(r<=0)return 0;p+=r;n-=(size_t)r;}return 1;}
static int read_record(int fd,uint8_t p[512]){size_t n=0;while(n<512){ssize_t r=read(fd,p+n,512-n);if(r<0&&errno==EINTR)continue;if(r<0)return -1;if(!r)return n?-1:0;n+=(size_t)r;}return 1;}
static void record(ss_native_journal *j,uint8_t p[512],unsigned kind,unsigned stage,const int *before,const int *after,size_t n,unsigned mask,unsigned revision){
 size_t i;uint64_t clock=(uint64_t)time(NULL);memset(p,0,512);memcpy(p,"SSJRN01",7);p[7]=1;p[8]=(uint8_t)kind;p[9]=(uint8_t)stage;p[10]=(uint8_t)n;
 put(p+12,SS_APP_ABI);put(p+16,j->sequence);put(p+20,mask);put(p+24,revision);put(p+28,(uint32_t)clock);put(p+32,(uint32_t)(clock>>32));
 memcpy(p+40,j->profile,64);memcpy(p+104,j->definitions,64);
 for(i=0;i<n;i++){put(p+168+4*i,(uint32_t)before[i]);put(p+232+4*i,(uint32_t)after[i]);}
 (void)ss_sha256_hash(p,480,p+480);
}
static int valid(ss_native_journal *j,const uint8_t p[512]){
 uint8_t hash[32];size_t i;unsigned mask=get(p+20);
 if(memcmp(p,"SSJRN01",7)||p[7]!=1||p[10]>SS_MAX_CONFIG||get(p+12)!=SS_APP_ABI||memcmp(p+40,j->profile,64)||memcmp(p+104,j->definitions,64)||!ss_sha256_hash(p,480,hash)||memcmp(hash,p+480,32))return 0;
 if(p[8]>2||p[9]>9||(p[9]!=0&&p[9]!=SS_TX_VERIFIED&&p[9]!=SS_TX_UNKNOWN&&p[9]!=SS_TX_MISMATCH&&p[9]!=9)||p[10]!=ss_definitions.config_count||mask>>p[10])return 0;
 for(i=0;i<p[10];i++){
  int a=(int32_t)get(p+168+4*i),b=(int32_t)get(p+232+4*i);
  if(a<ss_definitions.config[i].minimum||a>ss_definitions.config[i].maximum||b<ss_definitions.config[i].minimum||b>ss_definitions.config[i].maximum)return 0;
 }
 return 1;
}
static int snapshot(ss_native_journal *j,const uint8_t p[512],const char *name){
 int fd;uint8_t check[512];const char *temp=".native-record.tmp";
 fd=openat(j->directory,temp,O_CREAT|O_EXCL|O_NOFOLLOW|O_WRONLY,0600);if(fd<0)return 0;
 {int ok=write_all(fd,p,512)&&fsync(fd)==0;close(fd);if(!ok){unlinkat(j->directory,temp,0);return 0;}}
 /* Never replace a linked/non-owned recovery record. */
 fd=openat(j->directory,name,O_RDONLY|O_NOFOLLOW);
 if(fd>=0){int ok=same_file(fd,512);close(fd);if(!ok){unlinkat(j->directory,temp,0);return 0;}}
 else if(errno!=ENOENT){unlinkat(j->directory,temp,0);return 0;}
 if(renameat(j->directory,temp,j->directory,name)<0 || fsync(j->directory)<0)return 0;
 fd=openat(j->directory,name,O_RDONLY|O_NOFOLLOW);if(fd<0)return 0;
 {int ok=same_file(fd,512)&&read_record(fd,check)==1&&!memcmp(check,p,512);close(fd);return ok;}
}
static int append(ss_native_journal *j,const uint8_t p[512]){
 int fd,ok;if(!j->healthy||j->records>=SS_NATIVE_RECORD_LIMIT)return 0;
 fd=openat(j->directory,"history.bin",O_WRONLY|O_CREAT|O_APPEND|O_NOFOLLOW,0600);if(fd<0)return 0;
 ok=same_file(fd,SS_NATIVE_RECORD_BYTES*SS_NATIVE_RECORD_LIMIT)&&write_all(fd,p,512)&&fsync(fd)==0;close(fd);
 if(ok){j->records++;ok=fsync(j->directory)==0;}if(!ok)j->healthy=0;return ok;
}
int ss_native_journal_open(ss_native_journal *j,const char *path,ss_app *app){
 ss_app_view v;int fd,status;uint8_t p[512];unsigned lastseq=0;int values[SS_MAX_CONFIG];size_t i;
 struct flock lock;struct stat staging;
 if(!j)return 0;
 memset(j,0,sizeof(*j));j->directory=-1;j->lock=-1;
 if(!path||!app||ss_app_read_view(app,&v)!=SS_COMPLETE||!v.simulated)return 0;
 j->directory=private_directory(path);if(j->directory<0)goto bad;
 j->lock=openat(j->directory,"journal.lock",O_CREAT|O_RDWR|O_NOFOLLOW,0600);
 memset(&lock,0,sizeof(lock));lock.l_type=F_WRLCK;lock.l_whence=SEEK_SET;
 if(j->lock<0||!same_file(j->lock,0)||fcntl(j->lock,F_SETLK,&lock)<0)goto bad;
 /* One fixed staging slot bounds crash accumulation. Unknown interrupted
  * data is preserved and blocks edits, never silently removed or replaced. */
 if(fstatat(j->directory,".native-record.tmp",&staging,AT_SYMLINK_NOFOLLOW)==0||errno!=ENOENT)goto bad;
 if(strlen(v.profile_id)>=64||strlen(ss_definitions.revision)!=64)goto bad;
 strcpy(j->profile,v.profile_id);strcpy(j->definitions,ss_definitions.revision);j->healthy=1;
 fd=openat(j->directory,"history.bin",O_RDONLY|O_NOFOLLOW);
 if(fd>=0){
  if(!same_file(fd,512*SS_NATIVE_RECORD_LIMIT)){close(fd);goto bad;}
  while((status=read_record(fd,p))==1){
   unsigned seq=get(p+16),stage=p[9];
   if(!valid(j,p)||!seq||seq<lastseq||seq>lastseq+1||p[8]==1||
      (p[9]==0?(j->pending||seq!=lastseq+1):(!j->pending||seq!=lastseq))){close(fd);goto bad;}
   lastseq=seq;j->sequence=seq;j->records++;
   if(p[8]==0||p[8]==2){
    j->pending=stage!=SS_TX_VERIFIED&&stage!=9;
    if(stage==0){j->last_kind=p[8];j->last_mask=get(p+20);for(i=0;i<p[10];i++){j->last_before[i]=(int32_t)get(p+168+4*i);j->last_after[i]=(int32_t)get(p+232+4*i);}}
    j->has_last=stage==SS_TX_VERIFIED;j->last_kind=p[8];
   }
  }
  close(fd);if(status<0)goto bad;
 }else if(errno!=ENOENT)goto bad;
 fd=openat(j->directory,"state.bin",O_RDONLY|O_NOFOLLOW);
 if(fd>=0){
  status=same_file(fd,512)&&read_record(fd,p)==1&&valid(j,p)&&get(p+16)<=j->sequence&&(p[9]==SS_TX_VERIFIED||p[9]==9);close(fd);if(!status)goto bad;
  if(!j->pending&&get(p+16)!=j->sequence)goto bad;
  for(i=0;i<p[10];i++)values[i]=(int32_t)get(p+232+4*i);
  if(ss_app_restore(app,values,p[10],get(p+24),j->pending)!=SS_COMPLETE)goto bad;
 }else if(errno!=ENOENT)goto bad;
 else if(j->pending){if(ss_app_restore(app,v.config_values,v.config_count,v.revision,1)!=SS_COMPLETE)goto bad;}
 else if(j->records)goto bad;
 ss_app_journal(app,ss_native_journal_sink,j);return 1;
bad:j->healthy=0;ss_native_journal_close(j);return 0;
}
void ss_native_journal_close(ss_native_journal *j){if(j){if(j->directory>=0)close(j->directory);if(j->lock>=0)close(j->lock);j->directory=j->lock=-1;j->healthy=0;}}
int ss_native_journal_sink(void *context,int stage,const int *before,const int *after,size_t n,unsigned mask,unsigned revision){
 ss_native_journal *j=context;uint8_t p[512];unsigned kind;
 if(!j||!j->healthy||j->directory<0||!before||!after||n>SS_MAX_CONFIG)return 0;
 /* This adapter persists configuration only. Unsupported record categories
  * fail before the engine can execute an audio change or service. */
 if(stage!=0&&stage!=SS_TX_VERIFIED&&stage!=SS_TX_UNKNOWN&&stage!=SS_TX_MISMATCH)return 0;
 if(n!=ss_definitions.config_count||!mask||mask>>n||(!j->pending&&stage!=0))return 0;
 kind=j->undoing?2u:0u;
 if(stage==0){if(j->pending||j->records+3>SS_NATIVE_RECORD_LIMIT)return 0;j->sequence++;}
 record(j,p,kind,(unsigned)stage,before,after,n,mask,revision);
 if(!valid(j,p))return 0;
 if(stage==SS_TX_VERIFIED&&kind<=2 && !snapshot(j,p,"state.bin"))return 0;
 if(!append(j,p))return 0;
 if(kind<=2){
  if(stage==0){j->last_kind=kind;j->last_mask=mask;memcpy(j->last_before,before,n*sizeof(int));memcpy(j->last_after,after,n*sizeof(int));}
  j->pending=stage!=SS_TX_VERIFIED;j->has_last=stage==SS_TX_VERIFIED;j->last_kind=kind;
 }
 return 1;
}
int ss_native_backup(ss_native_journal *j,ss_app *app){ss_app_view v;uint8_t p[512];if(!j||!j->healthy||j->pending||ss_app_backup(app)!=SS_COMPLETE||ss_app_read_view(app,&v)!=SS_COMPLETE)return 0;record(j,p,1,0,v.config_values,v.config_values,v.config_count,0,v.revision);return snapshot(j,p,"backup.bin");}
int ss_native_undo(ss_native_journal *j,ss_app *app){ss_app_view v;int values[SS_MAX_CONFIG];size_t i;uint64_t token;int result;
 if(!j||!j->healthy||j->pending||!j->has_last||j->last_kind!=0||ss_app_read_view(app,&v)!=SS_COMPLETE)return 0;
 memcpy(values,v.config_values,sizeof(values));for(i=0;i<v.config_count;i++)if(j->last_mask&(1u<<i)){if(values[i]!=j->last_after[i])return 0;values[i]=j->last_before[i];}
 if(!ss_native_backup(j,app))return 0;
 token=ss_app_prepare(app,j->last_mask,values,v.config_count,1);if(!token)return 0;
 j->undoing=1;result=ss_app_commit(app,token,1)==SS_COMPLETE;j->undoing=0;
 return result&&ss_app_read_view(app,&v)==SS_COMPLETE&&v.transaction==SS_TX_VERIFIED&&!v.blocked&&!j->pending;
}
int ss_native_reconcile(ss_native_journal *j,ss_app *app){ss_app_view v;size_t i;int before=1,after=1;uint8_t p[512];
 if(!j||!j->healthy||!j->pending||ss_app_read_view(app,&v)!=SS_COMPLETE||!v.fresh_park||ss_app_check_operation(app,SS_ACTIVE_DIAGNOSTICS)!=SS_COMPLETE)return 0;
 for(i=0;i<v.config_count;i++)if(j->last_mask&(1u<<i)){before&=v.config_values[i]==j->last_before[i];after&=v.config_values[i]==j->last_after[i];}
 if(!before&&!after)return 0;
 record(j,p,j->last_kind,9,v.config_values,v.config_values,v.config_count,j->last_mask,v.revision);
 if(!snapshot(j,p,"state.bin")||!append(j,p)||ss_app_reconcile(app)!=SS_COMPLETE)return 0;
 j->pending=0;j->has_last=0;return 1;
}
