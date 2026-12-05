/* Explicit unavailable filesystem boundary for the first production graphical
 * execution. Every attempted unsupported operation returns a real error and
 * emits bounded refusal evidence. No successful file/storage/recovery claim.
 * This private ABI is compiled into the lab executable, not shipped to QNX. */
#include <unistd.h>
#include <fcntl.h>
#include <sys/stat.h>
#include <errno.h>
#include <stdio.h>
#include <time.h>
#include "SDL.h"
unsigned long long strtoull(const char *s,char **end,int base){return SDL_strtoull(s,end,base);}
static unsigned refusals;
static int refuse(void){const char s[]="SS_COMPAT_FILESYSTEM_UNAVAILABLE\n";errno=ENOSYS;if(refusals++<8)write(2,s,sizeof(s)-1);return -1;}
int open(const char *p,int f,...){(void)p;(void)f;return refuse();}
int openat(int d,const char *p,int f,...){(void)d;(void)p;(void)f;return refuse();}
int close(int d){(void)d;return refuse();}
int fsync(int d){(void)d;return refuse();}
int unlinkat(int d,const char *p,int f){(void)d;(void)p;(void)f;return refuse();}
int renameat(int d,const char *p,int n,const char *q){(void)d;(void)p;(void)n;(void)q;return refuse();}
int fstat(int d,struct stat *s){(void)d;(void)s;return refuse();}
int fstatat(int d,const char *p,struct stat *s,int f){(void)d;(void)p;(void)s;(void)f;return refuse();}
int mkdirat(int d,const char *p,unsigned m){(void)d;(void)p;(void)m;return refuse();}
int fcntl(int d,int f,...){(void)d;(void)f;return refuse();}
ssize_t read(int d,void *p,size_t n){(void)d;(void)p;(void)n;return refuse();}
uid_t getuid(void){return 1;} /* Own single-context identity; not host identity. */
time_t time(time_t *p){refuse();if(p)*p=-1;return -1;}
FILE *fopen(const char *p,const char *m){(void)p;(void)m;refuse();return 0;}
int fclose(FILE *p){(void)p;return refuse();}
int fprintf(FILE *stream,const char *f,...){char out[1024];int n;va_list ap;if(stream!=stderr)return refuse();va_start(ap,f);n=vsnprintf(out,sizeof(out),f,ap);va_end(ap);if(n<0)return n;if(n>1023)n=1023;return write(2,out,n);}
