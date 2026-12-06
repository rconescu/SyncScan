/* Own adapters for a private, single-context GNU/newlib stream DSO.
 * Newlib's public headers describe only this DSO's ABI, never QNX FILE/stat.
 * Captured output and null standard input are explicit launch policy. No host
 * file/device/network access. Unsupported requests return real errors.
 */
#include <sys/types.h>
#include <sys/stat.h>
#include <reent.h>
#include <errno.h>
#include <stddef.h>
#include <stdint.h>
extern void *ss_stream_heap_allocate(size_t),*ss_stream_heap_resize(void *,size_t);
extern void ss_stream_heap_release(void *);
extern int ss_stream_console_write(int,const void *,size_t);
extern void ss_stream_abnormal_exit(int) __attribute__((noreturn));
static unsigned char closed[3];
void *malloc(size_t n){void *p=ss_stream_heap_allocate(n);if(!p)errno=ENOMEM;return p;}
void free(void *p){ss_stream_heap_release(p);}
void *calloc(size_t n,size_t size){size_t bytes;if(size&&n>SIZE_MAX/size){errno=ENOMEM;return 0;}bytes=n*size;/* Runtime allocation is zeroed. */return malloc(bytes);}
void *realloc(void *p,size_t n){void *q=ss_stream_heap_resize(p,n);if(!q&&n)errno=ENOMEM;return q;}
void *_malloc_r(struct _reent *r,size_t n){void *p=malloc(n);if(!p)r->_errno=errno;return p;}
void _free_r(struct _reent *r,void *p){(void)r;free(p);}
void *_calloc_r(struct _reent *r,size_t n,size_t s){void *p=calloc(n,s);if(!p)r->_errno=errno;return p;}
void *_realloc_r(struct _reent *r,void *p,size_t n){void *q=realloc(p,n);if(!q&&n)r->_errno=errno;return q;}
int _write(int fd,const void *p,size_t n){int out;if(fd<1||fd>2||closed[fd]){errno=EBADF;return -1;}if(n>65536){errno=EOVERFLOW;return -1;}out=ss_stream_console_write(fd,p,n);if(out<0)errno=EIO;return out;}
int _read(int fd,void *p,size_t n){(void)p;(void)n;if(fd!=0||closed[0]){errno=EBADF;return -1;}return 0;}
int _close(int fd){if(fd<0||fd>2||closed[fd]){errno=EBADF;return -1;}closed[fd]=1;return 0;}
int _fstat(int fd,struct stat *s){if(fd<0||fd>2||closed[fd]){errno=EBADF;return -1;}if(!s){errno=EFAULT;return -1;}*s=(struct stat){0};s->st_mode=S_IFCHR|0600;s->st_nlink=1;return 0;}
int _isatty(int fd){if(fd<0||fd>2||closed[fd])errno=EBADF;else errno=ENOTTY;return 0;}
off_t _lseek(int fd,off_t offset,int whence){(void)offset;(void)whence;errno=fd<0||fd>2||closed[fd]?EBADF:ESPIPE;return (off_t)-1;}
int _open(const char *path,int flags,...){(void)path;(void)flags;errno=ENOSYS;return -1;}
void *_sbrk(ptrdiff_t n){(void)n;errno=ENOMEM;return (void *)-1;}
int _getpid(void){return 1;}
int _kill(int pid,int signal){(void)pid;(void)signal;errno=EPERM;return -1;}
void _exit(int code){ss_stream_abnormal_exit(code);}
void abort(void){ss_stream_abnormal_exit(134);}

int ss_stream_syscall_probe(void){
 struct stat state;char c;
 if(_open("/syncscan-unavailable",0)!=-1||errno!=ENOSYS)return 1;
 if(_read(4,&c,1)!=-1||errno!=EBADF)return 2;
 if(_lseek(1,0,0)!=(off_t)-1||errno!=ESPIPE)return 3;
 if(_fstat(4,&state)!=-1||errno!=EBADF)return 4;
 if(_fstat(1,&state)||!S_ISCHR(state.st_mode))return 5;
 if(_write(1,0,65537)!=-1||errno!=EOVERFLOW)return 6;
 if(calloc(SIZE_MAX,2)||errno!=ENOMEM)return 7;
 if(malloc(9*1024*1024)||errno!=ENOMEM)return 8;
 if(_close(0)||_close(0)!=-1||errno!=EBADF)return 9;
 if(_read(0,&c,1)!=-1||errno!=EBADF)return 10;
 return 0;
}
