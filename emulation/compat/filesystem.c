/* littlefs-backed, single-account private VM namespace. No host path mapping,
 * APIM storage access, automatic formatting or claimed QNX filesystem ABI.
 * Actual sector I/O, checksummed littlefs commits and explicit error returns.
 */
#include "lfs.h"
enum {FS_START_SECTOR=4096,FS_BLOCKS=1024,FS_BLOCK_BYTES=4096,FS_FILE_LIMIT=1048576,
 FS_RESERVE=1048576,FS_HANDLES=8,FS_PATH=192};
static lfs_t filesystem;
static unsigned char fs_read_cache[512],fs_prog_cache[512],fs_lookahead[32];
static int fs_mounted,fs_failed;
static unsigned fs_sector_writes;
unsigned ss_fs_programmed_sectors(void){return fs_sector_writes;}
struct fs_handle {int used,directory,flags,locked;char path[FS_PATH];lfs_file_t file;struct lfs_file_config config;unsigned char cache[512];};
static struct fs_handle fs_handles[FS_HANDLES];
static int fs_error(int e){*__get_errno_ptr()=e;return -1;}
static int fs_result(int code){if(code>=0)return code;switch(code){
 case LFS_ERR_NOENT:return fs_error(ENOENT);case LFS_ERR_EXIST:return fs_error(EEXIST);
 case LFS_ERR_BADF:return fs_error(EBADF);case LFS_ERR_NOTDIR:return fs_error(ENOTDIR);
 case LFS_ERR_ISDIR:return fs_error(EISDIR);case LFS_ERR_NOSPC:return fs_error(ENOSPC);
 case LFS_ERR_NAMETOOLONG:return fs_error(ENAMETOOLONG);case LFS_ERR_INVAL:return fs_error(EINVAL);
 default:return fs_error(EIO);}}
void ss_lfs_assert_fail(void){fail("littlefs invariant");}
static int fs_range(lfs_block_t b,lfs_off_t off,lfs_size_t n){return b<FS_BLOCKS&&off<=FS_BLOCK_BYTES&&n<=FS_BLOCK_BYTES-off&&!(off%512)&&!(n%512);}
static int fs_device_read(const struct lfs_config *c,lfs_block_t block,lfs_off_t off,void *out,lfs_size_t n){
 uint32_t sector[128];unsigned i;(void)c;if(!fs_range(block,off,n))return LFS_ERR_INVAL;
 for(i=0;i<n;i+=512){mmc_sector(FS_START_SECTOR+block*8+(off+i)/512,sector,media_block_addressed);memcpy((unsigned char *)out+i,sector,512);}return 0;}
static int fs_device_prog(const struct lfs_config *c,lfs_block_t block,lfs_off_t off,const void *in,lfs_size_t n){
 uint32_t sector[128],verify[128];unsigned i;(void)c;if(!fs_range(block,off,n))return LFS_ERR_INVAL;
 for(i=0;i<n;i+=512){unsigned address=FS_START_SECTOR+block*8+(off+i)/512;memcpy(sector,(const unsigned char *)in+i,512);
  media_write(address,sector,media_block_addressed);mmc_sector(address,verify,media_block_addressed);if(memcmp(sector,verify,512))return LFS_ERR_IO;fs_sector_writes++;
#ifdef SS_COMPAT_FS_CUT_AFTER
  if(fs_sector_writes==SS_COMPAT_FS_CUT_AFTER){text("SS_FS_INTERRUPTED_AFTER_REAL_SECTOR_WRITE\n");halt(42);}
#endif
 }return 0;}
static int fs_device_erase(const struct lfs_config *c,lfs_block_t block){uint32_t empty[1024];if(block>=FS_BLOCKS)return LFS_ERR_INVAL;memset(empty,255,sizeof(empty));return fs_device_prog(c,block,0,empty,sizeof(empty));}
static int fs_device_sync(const struct lfs_config *c){uint32_t status;(void)c;
 /* The owned launch profile requires cache=writethrough (host verifies it).
  * This model has no card write cache: CMD13 must confirm ready/TRANSFER. */
 status=mmc_cmd(13,1u<<16,2u<<16);__asm__ volatile("dsb sy":::"memory");
 return (status&(1u<<8))&&((status>>9)&15)==4?0:LFS_ERR_IO;
}
static const struct lfs_config fs_config={.read=fs_device_read,.prog=fs_device_prog,.erase=fs_device_erase,.sync=fs_device_sync,
 .read_size=512,.prog_size=512,.block_size=FS_BLOCK_BYTES,.block_count=FS_BLOCKS,.block_cycles=100,
 .cache_size=512,.lookahead_size=32,.read_buffer=fs_read_cache,.prog_buffer=fs_prog_cache,.lookahead_buffer=fs_lookahead,
 .name_max=63,.file_max=FS_FILE_LIMIT};
static int fs_mount(void){int result;if(fs_mounted)return 0;if(fs_failed)return fs_error(EIO);
 result=lfs_mount(&filesystem,&fs_config);if(result){fs_failed=1;text("SS_FS_MOUNT_FAILED_NO_FORMAT\n");return fs_result(result);}fs_mounted=1;return 0;}
int ss_fs_format_owned(void){
#ifdef SS_COMPAT_FS_FORMAT
 unsigned block,off,i;uint32_t data[128];int result;if(fs_mounted)return fs_error(EBUSY);
 /* Explicit formatter only. Existing nonblank content is always protected. */
 for(block=0;block<FS_BLOCKS;block++)for(off=0;off<8;off++){
  mmc_sector(FS_START_SECTOR+block*8+off,data,media_block_addressed);
  for(i=0;i<128;i++)if(data[i]!=0&&data[i]!=0xffffffffu){text("SS_FS_NONBLANK_FORMAT_REFUSED\n");return fs_error(EACCES);}}
 result=lfs_format(&filesystem,&fs_config);if(result)return fs_result(result);fs_failed=0;text("SS_FS_OWN_BLANK_VOLUME_FORMATTED\n");return 0;
#else
 return fs_error(EACCES);
#endif
}
static struct fs_handle *fs_handle(int fd){if(fd<3||fd>=3+FS_HANDLES||!fs_handles[fd-3].used)return 0;return fs_handles+fd-3;}
#ifdef SS_COMPAT_PIPES
static int fs_descriptor_mode(int fd){struct fs_handle *h=fs_handle(fd);return !h?-1:h->directory?-2:h->flags&3;}
#endif
static int fs_path(int dir,const char *name,char out[FS_PATH]){
 const char *p=name;size_t used=0;struct fs_handle *h;if(!p||!*p)return fs_error(EINVAL);
 out[0]='/';out[1]=0;used=1;
 if(*p!='/'){if(dir!=-2){h=fs_handle(dir);if(!h)return fs_error(EBADF);if(!h->directory)return fs_error(ENOTDIR);strcpy(out,h->path);used=strlen(out);}}
 while(*p){size_t n=0;const char *start;while(*p=='/')p++;if(!*p)break;start=p;
  while(*p&&*p!='/'){unsigned ch=(unsigned char)*p;if(!((ch>='a'&&ch<='z')||(ch>='A'&&ch<='Z')||(ch>='0'&&ch<='9')||ch=='.'||ch=='_'||ch=='-'))return fs_error(EINVAL);p++;n++;if(n>63)return fs_error(ENAMETOOLONG);}
  if(n==1&&*start=='.')continue;if(n==2&&start[0]=='.'&&start[1]=='.')return fs_error(EACCES);
  if(n>63||used+n+2>=FS_PATH)return fs_error(ENAMETOOLONG);if(used>1)out[used++]='/';memcpy(out+used,start,n);used+=n;out[used]=0;
 }return 0;
}
static int fs_room(size_t growth){lfs_ssize_t used=lfs_fs_size(&filesystem);uint64_t free_bytes;if(used<0)return fs_result((int)used);free_bytes=(uint64_t)(FS_BLOCKS-used)*FS_BLOCK_BYTES;
 if(free_bytes<FS_RESERVE+FS_BLOCK_BYTES||growth>free_bytes-FS_RESERVE-FS_BLOCK_BYTES)return fs_error(ENOSPC);return 0;}
static int fs_open_at(int directory,const char *name,int flags,unsigned mode){
 struct fs_handle *h=0;struct lfs_info info;char path[FS_PATH];unsigned i;int result,lf=0;
 if(flags&~(O_WRONLY|O_RDWR|O_CREAT|O_EXCL|O_DIRECTORY|O_NOFOLLOW|O_APPEND|O_NONBLOCK|O_TRUNC))return fs_error(EINVAL);
 if((flags&3)==3)return fs_error(EINVAL);if((flags&O_CREAT)&&mode!=0600)return fs_error(EACCES);
 if(fs_mount()||fs_path(directory,name,path))return -1;
 for(i=0;i<FS_HANDLES;i++)if(!fs_handles[i].used
#ifdef SS_COMPAT_PIPES
 &&!ss_pipe_descriptor((int)i+3)
#endif
 ){h=fs_handles+i;break;}if(!h)return fs_error(24);
 result=lfs_stat(&filesystem,path,&info);
 if(flags&O_DIRECTORY){if(result<0)return fs_result(result);if(info.type!=LFS_TYPE_DIR)return fs_error(ENOTDIR);if(flags&(O_WRONLY|O_RDWR|O_CREAT|O_TRUNC|O_APPEND))return fs_error(EISDIR);
  memset(h,0,sizeof(*h));h->directory=1;h->used=1;strcpy(h->path,path);return (int)i+3;}
 if(!result&&info.type!=LFS_TYPE_REG)return fs_error(EISDIR);
 if(result<0&&result!=LFS_ERR_NOENT)return fs_result(result);
 if((flags&(O_CREAT|O_EXCL))==(O_CREAT|O_EXCL)&&!result)return fs_error(EEXIST);
 if((flags&O_CREAT)&&fs_room(0))return -1;
 if((flags&3)==O_RDONLY)lf=LFS_O_RDONLY;else if((flags&3)==O_WRONLY)lf=LFS_O_WRONLY;else lf=LFS_O_RDWR;
 if(flags&O_CREAT)lf|=LFS_O_CREAT;if(flags&O_EXCL)lf|=LFS_O_EXCL;if(flags&O_APPEND)lf|=LFS_O_APPEND;if(flags&O_TRUNC)lf|=LFS_O_TRUNC;
 memset(h,0,sizeof(*h));h->config.buffer=h->cache;result=lfs_file_opencfg(&filesystem,&h->file,path,lf,&h->config);if(result<0)return fs_result(result);
 h->used=1;h->flags=flags;strcpy(h->path,path);return (int)i+3;
}
int open(const char *name,int flags,...){unsigned mode=0;if(flags&O_CREAT){va_list a;va_start(a,flags);mode=va_arg(a,unsigned);va_end(a);}return fs_open_at(-2,name,flags,mode);}
int openat(int dir,const char *name,int flags,...){unsigned mode=0;if(flags&O_CREAT){va_list a;va_start(a,flags);mode=va_arg(a,unsigned);va_end(a);}return fs_open_at(dir,name,flags,mode);}
ssize_t read(int fd,void *out,size_t n){struct fs_handle *h;
#ifdef SS_COMPAT_PIPES
 if(ss_pipe_descriptor(fd))return ss_pipe_read(fd,out,n);
#endif
 h=fs_handle(fd);if(!h||(h->flags&3)==O_WRONLY)return fs_error(EBADF);if(h->directory)return fs_error(EISDIR);if(!out||n>FS_FILE_LIMIT)return fs_error(EINVAL);return fs_result(lfs_file_read(&filesystem,&h->file,out,n));}
static ptrdiff_t fs_write(int fd,const void *in,size_t n){
 struct fs_handle *h=fs_handle(fd);lfs_soff_t pos,size;uint64_t end;if(!h||(h->flags&3)==O_RDONLY)return fs_error(EBADF);if(h->directory)return fs_error(EISDIR);if(!in||n>FS_FILE_LIMIT)return fs_error(EINVAL);
 pos=lfs_file_tell(&filesystem,&h->file);size=lfs_file_size(&filesystem,&h->file);if(pos<0||size<0)return fs_error(EIO);end=(uint64_t)((h->flags&O_APPEND)?size:pos)+n;
 if(end>FS_FILE_LIMIT)return fs_error(ENOSPC);if(fs_room(end>(unsigned)size?(size_t)(end-size):0))return -1;
 return fs_result(lfs_file_write(&filesystem,&h->file,in,n));}
int fsync(int fd){struct fs_handle *h=fs_handle(fd);int result;if(!h)return fs_error(EBADF);if(!h->directory)return fs_result(lfs_file_sync(&filesystem,&h->file));result=lfs_fs_mkconsistent(&filesystem);if(result<0)return fs_result(result);return fs_result(fs_device_sync(&fs_config));}
int close(int fd){struct fs_handle *h;int result=0;
#ifdef SS_COMPAT_PIPES
 if(ss_pipe_descriptor(fd))return ss_pipe_close(fd);
#endif
 h=fs_handle(fd);if(!h)return fs_error(EBADF);if(!h->directory)result=lfs_file_close(&filesystem,&h->file);memset(h,0,sizeof(*h));return fs_result(result);}
off_t lseek(int fd,off_t offset,int whence){struct fs_handle *h=fs_handle(fd);if(!h||h->directory)return fs_error(EBADF);if(whence!=SEEK_SET||offset<0||offset>FS_FILE_LIMIT)return fs_error(EINVAL);return fs_result(lfs_file_seek(&filesystem,&h->file,(lfs_soff_t)offset,LFS_SEEK_SET));}
uid_t getuid(void){return 1;} /* Assigned private single-account namespace. */
static void fs_stat_result(struct stat *out,int directory,off_t size){memset(out,0,sizeof(*out));out->st_mode=(directory?S_IFDIR|0700:S_IFREG|0600);out->st_uid=getuid();out->st_nlink=1;out->st_size=size;}
int fstat(int fd,struct stat *out){struct fs_handle *h=fs_handle(fd);lfs_soff_t n=0;if(!h||!out)return fs_error(EBADF);if(!h->directory){n=lfs_file_size(&filesystem,&h->file);if(n<0)return fs_result(n);}fs_stat_result(out,h->directory,n);return 0;}
int fstatat(int dir,const char *name,struct stat *out,int flags){char path[FS_PATH];struct lfs_info info;int result;if(!out||flags&~AT_SYMLINK_NOFOLLOW)return fs_error(EINVAL);if(fs_mount()||fs_path(dir,name,path))return -1;result=lfs_stat(&filesystem,path,&info);if(result<0)return fs_result(result);fs_stat_result(out,info.type==LFS_TYPE_DIR,info.size);return 0;}
int mkdirat(int dir,const char *name,unsigned mode){char path[FS_PATH];if(mode!=0700)return fs_error(EACCES);if(fs_mount()||fs_path(dir,name,path)||fs_room(0))return -1;return fs_result(lfs_mkdir(&filesystem,path));}
int unlinkat(int dir,const char *name,int flags){char path[FS_PATH];struct lfs_info info;int result;if(flags)return fs_error(EINVAL);if(fs_mount()||fs_path(dir,name,path))return -1;
 result=lfs_stat(&filesystem,path,&info);if(result<0)return fs_result(result);if(info.type!=LFS_TYPE_REG)return fs_error(EISDIR);return fs_result(lfs_remove(&filesystem,path));}
int renameat(int dir,const char *old,int next,const char *name){char a[FS_PATH],b[FS_PATH];if(fs_mount()||fs_path(dir,old,a)||fs_path(next,name,b)||fs_room(0))return -1;return fs_result(lfs_rename(&filesystem,a,b));}
int fcntl(int fd,int command,...){struct fs_handle *h;va_list a;int result=0;
#ifdef SS_COMPAT_PIPES
 if(ss_pipe_descriptor(fd)){int value=0;if(command==SS_F_SETFL||command==SS_F_SETFD){va_start(a,command);value=va_arg(a,int);va_end(a);}return ss_pipe_fcntl(fd,command,value);}
#endif
 h=fs_handle(fd);if(!h)return fs_error(EBADF);if(command==F_GETFL)return h->flags;
 va_start(a,command);if(command==F_SETFL){int flags=va_arg(a,int);if((flags&~O_NONBLOCK)!=(h->flags&~O_NONBLOCK))result=fs_error(EINVAL);else h->flags=flags;}
 else if(command==F_SETLK){struct flock *lock=va_arg(a,struct flock *);unsigned i;if(!lock||lock->l_type!=F_WRLCK||lock->l_whence!=SEEK_SET||lock->l_start||lock->l_len)result=fs_error(EINVAL);
  else {for(i=0;i<FS_HANDLES;i++)if(fs_handles+i!=h&&fs_handles[i].used&&fs_handles[i].locked&&!strcmp(fs_handles[i].path,h->path)){result=fs_error(EAGAIN);break;}if(!result)h->locked=1;}}
 else result=fs_error(EINVAL);va_end(a);return result;}
time_t time(time_t *out){time_t now;if(boot_epoch<946684800ULL||boot_epoch>4102444800ULL){if(out)*out=-1;return fs_error(ENOSYS);}now=(time_t)(boot_epoch+clock_milliseconds()/1000);if(out)*out=now;return now;}
struct ss_compat_FILE {int fd,used;};static FILE fs_streams[4];
FILE *fopen(const char *name,const char *mode){int flags,fd;unsigned i;
 if(!strcmp(mode,"r")||!strcmp(mode,"rb"))flags=O_RDONLY;
 else if(!strcmp(mode,"wx"))flags=O_CREAT|O_EXCL|O_WRONLY;
 else if(!strcmp(mode,"w")||!strcmp(mode,"wb"))flags=O_CREAT|O_TRUNC|O_WRONLY;
 else if(!strcmp(mode,"a")||!strcmp(mode,"ab"))flags=O_CREAT|O_APPEND|O_WRONLY;
 else {fs_error(EINVAL);return 0;}
 for(i=0;i<4;i++)if(!fs_streams[i].used)break;if(i==4){fs_error(24);return 0;}fd=open(name,flags,0600);if(fd<0)return 0;fs_streams[i].fd=fd;fs_streams[i].used=1;return fs_streams+i;
}
int fclose(FILE *stream){unsigned i;for(i=0;i<4;i++)if(stream==fs_streams+i&&stream->used){int result=close(stream->fd);stream->used=0;return result;}return fs_error(EBADF);}
int fprintf(FILE *stream,const char *format,...){char bytes[2048];va_list a;int n,fd=-1;unsigned i;if(stream==stderr)fd=2;else for(i=0;i<4;i++)if(stream==fs_streams+i&&stream->used){fd=stream->fd;break;}if(fd<0)return fs_error(EBADF);
 va_start(a,format);n=vsnprintf(bytes,sizeof(bytes),format,a);va_end(a);if(n<0||n>=(int)sizeof(bytes))return fs_error(EINVAL);return (int)write(fd,bytes,n);}
int ss_fs_shutdown(void){unsigned i;int result=0;if(!fs_mounted)return 0;for(i=0;i<FS_HANDLES;i++)if(fs_handles[i].used&&close(i+3))result=-1;
 if(result)return -1;result=lfs_unmount(&filesystem);if(result<0)return fs_result(result);fs_mounted=0;return 0;}
