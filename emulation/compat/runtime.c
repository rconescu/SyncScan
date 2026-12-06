/* Independent, bounded single-process compatibility subset. Not QNX.
 * Executes reviewed OWN ELF files with an exact import allowlist, plus narrow
 * separately reviewed permissively licensed component API experiments.
 * No proprietary libc/kernel code, IPC, filesystem or security-success stubs.
 */
#ifdef SS_COMPAT_THREADS
#if !defined(SS_COMPAT_SERVICES) || (defined(SS_COMPAT_CXX) && !defined(SS_COMPAT_THREAD_CXX)) || (defined(SS_COMPAT_DLOPEN) && !defined(SS_COMPAT_THREAD_DL)) || (defined(SS_COMPAT_GRAPHICS) && !defined(SS_COMPAT_THREAD_GRAPHICS))
#error Cooperative console contexts are not qualified with C++/dlerror/graphics threading
#endif
#endif
#if defined(SS_COMPAT_THREAD_CXX) && (!defined(SS_COMPAT_THREADS) || !defined(SS_COMPAT_CXX))
#error Cooperative C++ guard qualification requires both runtime subsets
#endif
#if defined(SS_COMPAT_THREAD_MUTEX) && !defined(SS_COMPAT_THREADS)
#error Cooperative mutex operations require the actual context scheduler
#endif
#if defined(SS_COMPAT_THREAD_SLEEP) && !defined(SS_COMPAT_THREADS)
#error Cooperative sleep requires actual context scheduling
#endif
#if defined(SS_COMPAT_THREAD_EVENTS) && !defined(SS_COMPAT_THREADS)
#error Cooperative Screen waits require actual context scheduling
#endif
#if defined(SS_COMPAT_THREAD_GRAPHICS) && (!defined(SS_COMPAT_THREADS) || !defined(SS_COMPAT_GRAPHICS) || !defined(SS_COMPAT_EGL))
#error Cooperative graphics qualification requires actual contexts and EGL
#endif
#if defined(SS_COMPAT_THREAD_DL_INIT) && (!defined(SS_COMPAT_THREAD_DL) || !defined(SS_COMPAT_DLOPEN_INIT))
#error Concurrent initialization requires the resident threaded lookup and initializer subsets
#endif
#if defined(SS_COMPAT_THREAD_DL) && (!defined(SS_COMPAT_THREADS) || !defined(SS_COMPAT_DLOPEN) || (defined(SS_COMPAT_DLOPEN_INIT) && !defined(SS_COMPAT_THREAD_DL_INIT)))
#error Concurrent resident lookup requires threads and excludes unqualified constructor threading
#endif
#if defined(SS_COMPAT_THREAD_ONCE) && !defined(SS_COMPAT_THREADS)
#error One-time initialization requires actual context scheduling
#endif
#if defined(SS_COMPAT_THREAD_COND) && !defined(SS_COMPAT_THREAD_MUTEX)
#error Condition waits require the qualified mutex subset
#endif
#if defined(SS_COMPAT_THREAD_ATTR) && !defined(SS_COMPAT_THREADS)
#error Thread attributes require actual thread contexts
#endif
#if defined(SS_COMPAT_SCREEN_EVENT_WINDOW) && (!defined(SS_COMPAT_USB) || !defined(SS_COMPAT_THREAD_EVENTS))
#error Native pointer metadata requires actual USB reports and threaded events
#endif
#if defined(SS_COMPAT_QTGUI_APPLICATION) && defined(SS_COMPAT_FS)
#error Native Qt open flags are not the private littlefs ABI
#endif
#if defined(SS_COMPAT_EMBEDDED_QT_COMPONENTS) && (!defined(SS_COMPAT_EMBEDDED_PROGRAM) || !defined(SS_COMPAT_QT_QNX_PLUGIN) || !defined(SS_COMPAT_LARGE_LOADER) || !defined(SS_COMPAT_MODULE_TABLE))
#error Embedded reviewed Qt components require the isolated complete component profile
#endif
#if defined(SS_COMPAT_SCREEN_BLIT) && !defined(SS_COMPAT_SCREEN_FILL)
#error Software blits require the qualified synchronous native fill/flush profile
#endif
#if (defined(SS_COMPAT_SCREEN_NATIVE_DIRTY) || defined(SS_COMPAT_WINDOW_TRANSPARENCY) || defined(SS_COMPAT_SCREEN_FILL)) && !defined(SS_COMPAT_WINDOW_PRESENT)
#error Native window operations require the real presentation profile
#endif
#if defined(SS_COMPAT_WINDOW_RGBA) && !defined(SS_COMPAT_WINDOW_PRESENT)
#error RGBA window compositor requires real presentation profile
#endif
#if defined(SS_COMPAT_THREAD_NATIVE_TLS) && !defined(SS_COMPAT_THREADS)
#error Observed native TLS access requires real per-context lifetime
#endif
#if defined(SS_COMPAT_ELF_TLS) && (!defined(SS_COMPAT_THREADS) || defined(SS_COMPAT_MULTI))
#error Native ELF TLS qualification currently requires single executable and contexts
#endif
#if defined(SS_COMPAT_IPC) && !defined(SS_COMPAT_THREADS)
#error Local message passing requires actual cooperative contexts
#endif
#if defined(SS_COMPAT_IPC_VECTORS) && !defined(SS_COMPAT_IPC)
#error Vector messages require local IPC
#endif
#if defined(SS_COMPAT_PIPES) && !defined(SS_COMPAT_THREADS)
#error Pipe waits require actual cooperative contexts
#endif
#if defined(SS_COMPAT_QTGUI_API) && (!defined(SS_COMPAT_QTCORE_API) || !defined(SS_COMPAT_MULTI) || !defined(SS_COMPAT_MODULE_TABLE))
#error Reviewed QtGui components require the explicit multi-image API profile
#endif
#if defined(SS_COMPAT_CXX_ALLOC) && !defined(SS_COMPAT_CXX)
#error C++ allocation requires actual C++ lifecycle subset
#endif
#if defined(SS_COMPAT_NATIVE_TIMEZONE) && (!defined(SS_COMPAT_GNU_STREAMS) || !defined(SS_COMPAT_MULTI) || !defined(SS_COMPAT_REFERENCE_RTC))
#error Native timezone subset requires the reviewed free provider and reference clock profile
#endif
typedef __UINTPTR_TYPE__ uintptr_t;
typedef __UINT64_TYPE__ uint64_t;
typedef __INT64_TYPE__ int64_t;
#define SIZE_MAX __SIZE_MAX__
#include <stddef.h>
#include <stdarg.h>
#include "safety.h"
typedef unsigned int u32;
static void text(const char *);
static void finish(int) __attribute__((noreturn));
static void halt(int) __attribute__((noreturn));
#ifdef SS_COMPAT_FS
#if !defined(SS_COMPAT_EMMC) || !defined(SS_COMPAT_SERVICES)
#error Filesystem qualification requires initialized owned media and services
#endif
#include "fs_api.h"
static int media_block_addressed;
static uint64_t boot_epoch;
#ifdef SS_COMPAT_FS_DEPLOY
static void installed_boot(u32 *);
static int ss_compat_install(void);
static int ss_compat_stage_installed_boot(void);
#ifdef SS_COMPAT_USB
extern int ss_usb_storage_present(void);
#endif
#endif
#endif
void *memset(void *p,int v,size_t n){unsigned char *q=p;while(n--)*q++=(unsigned char)v;return p;}
void *memcpy(void *p,const void *v,size_t n){unsigned char *q=p;const unsigned char *r=v;while(n--)*q++=*r++;return p;}
int memcmp(const void *a,const void *b,size_t n){const unsigned char *x=a,*y=b;while(n--){if(*x!=*y)return *x-*y;x++;y++;}return 0;}
size_t strlen(const char *s){size_t n=0;while(s[n])n++;return n;}
int strcmp(const char *a,const char *b){while(*a && *a==*b){a++;b++;}return (unsigned char)*a-(unsigned char)*b;}
int strncmp(const char *a,const char *b,size_t n){while(n--){if(*a!=*b)return (unsigned char)*a-(unsigned char)*b;if(!*a)return 0;a++;b++;}return 0;}
char *strcpy(char *a,const char *b){char *p=a;while((*p++=*b++)){}return a;}
char *strchr(const char *s,int c){for(;;s++){if((unsigned char)*s==(unsigned char)c)return (char *)s;if(!*s)return 0;}}
size_t strspn(const char *s,const char *set){size_t n=0;while(s[n]&&strchr(set,s[n]))n++;return n;}
size_t strcspn(const char *s,const char *set){size_t n=0;while(s[n]&&!strchr(set,s[n]))n++;return n;}
int __popcountsi2(unsigned v){unsigned i,n=0;for(i=0;i<32;i++)n+=(v>>i)&1;return (int)n;}
static void uart_byte(unsigned char b){unsigned n=100000;while(!(*(volatile u32 *)0x48020014&0x20)&&--n){}if(!n)halt(90);*(volatile u32 *)0x48020000=b;}
static void text(const char *s){while(*s)uart_byte((unsigned char)*s++);}
static void halt(int code){
#ifndef SS_COMPAT_DISPLAY_HALT
 u32 status[2]={0x20026,(u32)code};__asm__ volatile("mov r0,#0x20;mov r1,%0;svc #0x123456"::"r"(status):"r0","r1","memory");
#else
 /* The native bridge deliberately disables semihosting. Do not recurse into
  * an SVC fault while trying to terminate its owned reference guest. */
 (void)code;
#endif
 for(;;)__asm__ volatile("wfi");}
static void finish(int code){
#ifdef SS_COMPAT_FS
 if(!code&&ss_fs_shutdown())code=80;
#endif
 text(code?"\nSS_COMPAT_FAILURE\n":"\nSS_COMPAT_PROCESS_EXIT\n");halt(code);}
static void hex32(u32);
static void fail(const char *reason){
#ifdef SS_COMPAT_QTGUI_API
 if(!strcmp(reason,"Original Qt scanout not active")||!strcmp(reason,"Qt GL actual scanout disabled")){text("SS_QT_SCANOUT_FAILURE_REGISTERS control=");hex32(*(volatile u32 *)0x58001040);text(" base=");hex32(*(volatile u32 *)0x58001080);text(" attributes=");hex32(*(volatile u32 *)0x580010a0);text(" status=");hex32(*(volatile u32 *)0x58001018);text("\n");}
#endif
 text("SS_COMPAT_REJECT:");text(reason);finish(80);}
/* Single-context bounded heap. Separate free nodes avoid scanning every live
 * SDL draw command on each allocation; physical neighbours permit O(1)
 * coalescing. Checked headers retain foreign/interior/double-free refusal.
 * No concurrent allocator or protected process-isolation claim. */
typedef struct block {size_t size;struct block *next,*previous;u32 free;struct block *free_next,*free_previous;u32 magic,pad;} Block;
#ifdef SS_COMPAT_THREADS
static unsigned ss_thread_slot(void);
#endif
static union {uint64_t align;unsigned char bytes[8388608];} heap;
static Block *blocks,*free_blocks;
static u32 block_magic(Block *b){return (u32)(uintptr_t)b^0x5353424cu;}
static int block_address(Block *b){uintptr_t p=(uintptr_t)b,base=(uintptr_t)heap.bytes;return p>=base&&p<=base+sizeof(heap.bytes)-sizeof(Block)&&!(p&7);}
static void free_unlink(Block *b){if(b->free_previous)b->free_previous->free_next=b->free_next;else free_blocks=b->free_next;if(b->free_next)b->free_next->free_previous=b->free_previous;b->free_next=b->free_previous=0;}
static void free_insert(Block *b){b->free_previous=0;b->free_next=free_blocks;if(free_blocks)free_blocks->free_previous=b;free_blocks=b;}
static Block *allocation(void *p){uintptr_t a=(uintptr_t)p,base=(uintptr_t)heap.bytes;Block *b;
 if(a<base+sizeof(Block)||a>=base+sizeof(heap.bytes)||(a&7))fail("invalid free");b=(Block *)(a-sizeof(Block));
 if(!block_address(b)||b->magic!=block_magic(b)||b->free||!b->size||(b->size&7)||b->size>base+sizeof(heap.bytes)-a)fail("invalid free");
 if(b->next&&(!block_address(b->next)||b->next->magic!=block_magic(b->next)||(uintptr_t)b->next!=a+b->size||b->next->previous!=b))fail("invalid free");
 if(b->previous&&(!block_address(b->previous)||b->previous->magic!=block_magic(b->previous)||b->previous->next!=b||(uintptr_t)(b->previous+1)+b->previous->size!=(uintptr_t)b))fail("invalid free");
 if(!b->previous&&b!=blocks)fail("invalid free");return b;
}
void *calloc(size_t n,size_t size){Block *b;size_t needed;if(size&&n>SIZE_MAX/size)return 0;needed=n*size;if(needed>sizeof(heap.bytes)-sizeof(Block)-7)return 0;needed=(needed+7)&~7u;if(!needed)needed=8;
 if(!blocks){blocks=(Block *)heap.bytes;blocks->size=sizeof(heap.bytes)-sizeof(Block);blocks->next=blocks->previous=0;blocks->free=1;blocks->magic=block_magic(blocks);free_insert(blocks);}
 for(b=free_blocks;b;b=b->free_next)if(b->size>=needed)break;if(!b)return 0;free_unlink(b);
 if(b->size>=needed+sizeof(Block)+8){Block *tail=(Block *)((unsigned char *)(b+1)+needed);tail->size=b->size-needed-sizeof(Block);tail->next=b->next;tail->previous=b;tail->free=1;tail->magic=block_magic(tail);tail->pad=0;if(tail->next)tail->next->previous=tail;b->next=tail;b->size=needed;free_insert(tail);}
 b->free=0;
#ifdef SS_COMPAT_THREADS
 b->pad=ss_thread_slot(); /* Actual allocation context; no payload inspection. */
#endif
 memset(b+1,0,b->size);return b+1;
}
void free(void *p){Block *b,*other;if(!p)return;b=allocation(p);b->free=1;
 if(b->next&&b->next->free){other=b->next;free_unlink(other);b->size+=sizeof(Block)+other->size;b->next=other->next;if(b->next)b->next->previous=b;other->magic=0;}
 if(b->previous&&b->previous->free){other=b->previous;free_unlink(other);other->size+=sizeof(Block)+b->size;other->next=b->next;if(other->next)other->next->previous=other;b->magic=0;b=other;}
 free_insert(b);
}
void *malloc(size_t n){return calloc(1,n);}
void *realloc(void *p,size_t n){Block *b;void *q;if(!p)return malloc(n);if(!n){free(p);return 0;}b=allocation(p);q=malloc(n);if(!q)return 0;memcpy(q,p,n<b->size?n:b->size);free(p);return q;}
void *memmove(void *out,const void *in,size_t n){unsigned char *d=out;const unsigned char *v=in;if((uintptr_t)d<(uintptr_t)v)return memcpy(out,in,n);while(n){n--;d[n]=v[n];}return out;}
void abort(void) __attribute__((noreturn));
#if defined(SS_COMPAT_THREAD_CXX) || defined(SS_COMPAT_THREAD_MUTEX) || defined(SS_COMPAT_THREAD_ONCE) || defined(SS_COMPAT_THREAD_ATTR) || defined(SS_COMPAT_LIBXML_LIBC) || defined(SS_COMPAT_IPC) || defined(SS_COMPAT_PIPES) || defined(SS_COMPAT_SCREEN_DISPLAY) || defined(SS_COMPAT_SCREEN_USER_EVENTS) || defined(SS_COMPAT_CANCEL_STATE) || defined(SS_COMPAT_THREAD_NAMES) || defined(SS_COMPAT_REFERENCE_RTC) || defined(SS_COMPAT_WINDOW_GROUP) || defined(SS_COMPAT_WINDOW_PRESENT) || defined(SS_COMPAT_GNU_DIVMOD) || defined(SS_COMPAT_WINDOW_BUFFER_INFO) || defined(SS_COMPAT_SCREEN_FILL) || defined(SS_COMPAT_PPS_CLIENT_LIFETIME) || defined(SS_COMPAT_SCREEN_EVENT_WINDOW) || defined(SS_COMPAT_GLES)
static int ss_user_writable(u32,u32);
#if defined(SS_COMPAT_THREAD_ATTR) || defined(SS_COMPAT_IPC) || defined(SS_COMPAT_PIPES)
static int ss_user_access(u32,u32,unsigned);
#endif
#if defined(SS_COMPAT_THREAD_COND) || defined(SS_COMPAT_SCREEN_USER_EVENTS) || defined(SS_COMPAT_CANCEL_STATE) || defined(SS_COMPAT_THREAD_NAMES) || defined(SS_COMPAT_REFERENCE_RTC) || defined(SS_COMPAT_WINDOW_GROUP) || defined(SS_COMPAT_WINDOW_PRESENT) || defined(SS_COMPAT_GNU_DIVMOD) || defined(SS_COMPAT_WINDOW_BUFFER_INFO) || defined(SS_COMPAT_SCREEN_FILL) || defined(SS_COMPAT_PPS_CLIENT_LIFETIME) || defined(SS_COMPAT_SCREEN_EVENT_WINDOW) || defined(SS_COMPAT_GLES)
static int ss_user_readable(u32,u32);
#endif
#endif
#ifdef SS_COMPAT_THREAD_CXX
unsigned pthread_self(void);
int sched_yield(void);
static int ss_thread_live(unsigned);
#endif
#ifdef SS_COMPAT_CXX
#include "cxx.c"
#else
static void (*finalizers[32])(void);static unsigned finalizer_count;
int atexit(void(*f)(void)){if(!f||finalizer_count==32)return -1;finalizers[finalizer_count++]=f;return 0;}
void exit(int code){while(finalizer_count)finalizers[--finalizer_count]();finish(code);}
#endif
void _exit(int code){finish(code);}
/* No process signal delivery exists yet. Terminate abnormally and observably;
 * never run atexit callbacks or pretend that a SIGABRT handler was delivered. */
void abort(void){text("SS_COMPAT_ABORT_NO_SIGNAL_DELIVERY\n");finish(134);}
#ifdef SS_COMPAT_CXX_ALLOC
#include "cxx_allocate.c"
#endif
#ifdef SS_COMPAT_GNU_RTTI
#include "gnu_rtti_binding.c"
#endif
#ifdef SS_COMPAT_MULTI
static void module_initializers(void);
static void module_finalizers(void);
#endif
char **environ;static int initialized;
void _init_libc(int argc,char **argv,char **env,void *aux,void(*last)(void)){
 if(initialized||argc!=1||!argv||!argv[0]||argv[1]||!env||env[0]||!aux)fail("process vectors");environ=env;initialized=1;if(last && atexit(last))fail("loader finalizer");
#if defined(SS_COMPAT_MULTI) && (!defined(SS_COMPAT_QTGUI_API) || defined(SS_COMPAT_QT_MODULE_INIT))
#ifdef SS_COMPAT_QT_MODULE_INIT
 if(!last&&atexit(module_finalizers))fail("reviewed Qt module finalizer registration");
#endif
 module_initializers();
#endif
}
#ifdef SS_COMPAT_PIPES
struct ss_pipe_fd;
static struct ss_pipe_fd *ss_pipe_descriptor(int);
static ptrdiff_t ss_pipe_write(int,const void *,size_t);
int *__get_errno_ptr(void);
#endif
ptrdiff_t write(int fd,const void *p,size_t n){size_t i;const char *s=p;if(!initialized)return -1;
#ifdef SS_COMPAT_PIPES
 if(ss_pipe_descriptor(fd))return ss_pipe_write(fd,p,n);
#endif
#ifdef SS_COMPAT_FS
 if(fd>=3)return fs_write(fd,p,n);
#endif
 if((fd!=1&&fd!=2)||n>65536){
#ifdef SS_COMPAT_PIPES
 * __get_errno_ptr()=fd!=1&&fd!=2?9:48;
#endif
 return -1;}for(i=0;i<n;i++)uart_byte((unsigned char)s[i]);return (ptrdiff_t)n;}
/* Bounded integer/string/fixed-decimal formatting subset. Unsupported formats
 * are refused, not made-up. Live radio snapshot uses no floating values. */
static void emit(char *s,size_t cap,size_t *n,char c){if(*n+1<cap)s[*n]=c;(*n)++;}
int vsnprintf(char *out,size_t cap,const char *f,va_list ap){size_t used=0;while(*f){unsigned width=0,wide=0,precision=6;char pad=' ';if(*f!='%'){emit(out,cap,&used,*f++);continue;}f++;if(*f=='0'){pad='0';f++;}while(*f>='0'&&*f<='9'){width=width*10+(*f++-'0');if(width>64)fail("format width");}if(*f=='.'){f++;precision=0;while(*f>='0'&&*f<='9')precision=precision*10+(*f++-'0');if(precision>6)fail("format precision");}while(*f=='l'){wide++;f++;}if(wide>2)fail("format length");
 if(*f=='s'){const char *v=va_arg(ap,const char *);if(!v)v="(null)";while(*v)emit(out,cap,&used,*v++);}
 else if(*f=='c')emit(out,cap,&used,(char)va_arg(ap,int));
 else if(*f=='%')emit(out,cap,&used,'%');
 else if(*f=='f'){union{double d;uint64_t bits;} x;unsigned scale=1,whole,fraction,j;char digits[16];unsigned count=0;x.d=va_arg(ap,double);if(((x.bits>>52)&2047)==2047)fail("nonfinite format");if(x.bits>>63){emit(out,cap,&used,'-');x.d=-x.d;}if(x.d>1000000000.0)fail("float format range");for(j=0;j<precision;j++)scale*=10;whole=(unsigned)x.d;fraction=(unsigned)((x.d-whole)*scale+0.5);if(fraction==scale){whole++;fraction=0;}do{digits[count++]=(char)('0'+whole%10);whole/=10;}while(whole);while(count)emit(out,cap,&used,digits[--count]);if(precision)emit(out,cap,&used,'.');for(j=0;j<precision;j++){scale/=10;emit(out,cap,&used,(char)('0'+fraction/scale));fraction%=scale;}}

 else if(*f=='d'||*f=='i'||*f=='u'||*f=='x'||*f=='X'){char v[32];unsigned count=0,base=(*f=='x'||*f=='X')?16:10;uint64_t number;int neg=0;if(*f=='d'||*f=='i'){int64_t n=wide==2?va_arg(ap,long long):wide==1?va_arg(ap,long):va_arg(ap,int);neg=n<0;number=neg?0-(uint64_t)n:(uint64_t)n;}else number=wide==2?va_arg(ap,unsigned long long):wide==1?va_arg(ap,unsigned long):va_arg(ap,unsigned int);do{unsigned c=number%base;v[count++]=(char)(c<10?'0'+c:(*f=='X'?'A':'a')+c-10);number/=base;}while(number);if(neg)emit(out,cap,&used,'-');while(width>count){emit(out,cap,&used,pad);width--;}while(count)emit(out,cap,&used,v[--count]);}
 else fail("unsupported format");f++;}
 if(cap)out[used<cap?used:cap-1]=0;return (int)used;
}
int snprintf(char *out,size_t cap,const char *format,...){int n;va_list ap;va_start(ap,format);n=vsnprintf(out,cap,format,ap);va_end(ap);return n;}
int puts(const char *s){size_t n=strlen(s);if(n>65535||write(1,s,n)!=(ptrdiff_t)n||write(1,"\n",1)!=1)return -1;return (int)n+1;}
int printf(const char *format,...){char out[2048];int n;va_list ap;va_start(ap,format);n=vsnprintf(out,sizeof(out),format,ap);va_end(ap);if(n<0||n>=(int)sizeof(out))return -1;return (int)write(1,out,(size_t)n);}
uint64_t ss_udivrem(uint64_t a,uint64_t b,uint64_t *remainder){uint64_t q=0,r=0;int i;if(remainder&&((uintptr_t)remainder&7))fail("unaligned division remainder");if(!b)fail("division by zero");for(i=63;i>=0;i--){unsigned carry=(unsigned)(r>>63);r=(r<<1)|((a>>i)&1);if(carry||r>=b){r-=b;q|=(uint64_t)1<<i;}}if(remainder)*remainder=r;return q;}
#ifdef SS_COMPAT_GNU_DIVMOD
/* Public GCC BPABI helper calling convention, independently backed by the
 * existing checked unsigned division implementation; no GCC source copied. */
static uint64_t ss_gnu_uldivmod(uint64_t a,uint64_t b,uint64_t *remainder){if(!remainder||((u32)remainder&7)||!ss_user_writable((u32)remainder,8))fail("GNU division helper remainder range");return ss_udivrem(a,b,remainder);}
#endif
int64_t ss_sdivrem(int64_t a,int64_t b,uint64_t *remainder){uint64_t r,q=ss_udivrem(a<0?0-(uint64_t)a:(uint64_t)a,b<0?0-(uint64_t)b:(uint64_t)b,&r);if(remainder)*remainder=a<0?0-r:r;return (int64_t)(((a<0)!=(b<0))?0-q:q);}
#ifdef SS_COMPAT_GNU_STREAMS
static int64_t ss_stream_moddi3(int64_t a,int64_t b){uint64_t remainder;ss_sdivrem(a,b,&remainder);return (int64_t)remainder;}
#endif
long long __divdi3(long long a,long long b){return ss_sdivrem(a,b,0);}
unsigned long long __udivdi3(unsigned long long a,unsigned long long b){return ss_udivrem(a,b,0);}
unsigned long long __umoddi3(unsigned long long a,unsigned long long b){uint64_t r;ss_udivrem(a,b,&r);return r;}
int __divsi3(int a,int b){return (int)ss_sdivrem(a,b,0);}
int __modsi3(int a,int b){uint64_t r;ss_sdivrem(a,b,&r);return (int)(int64_t)r;}
unsigned __udivsi3(unsigned a,unsigned b){return (unsigned)ss_udivrem(a,b,0);}
unsigned __umodsi3(unsigned a,unsigned b){uint64_t r;ss_udivrem(a,b,&r);return (unsigned)r;}
#ifdef SS_COMPAT_THREADS
#include "threads.c"
#ifdef SS_COMPAT_THREAD_NAMES
#include "thread_names.c"
#endif
#ifdef SS_COMPAT_CANCEL_STATE
#include "cancel_state.c"
#endif
#ifdef SS_COMPAT_THREAD_ONCE
#include "once.c"
#endif
#endif
#ifdef SS_COMPAT_THREAD_MUTEX
#include "mutex.c"
#endif
#ifdef SS_COMPAT_SERVICES
#include "services.c"
#ifdef SS_COMPAT_PPS_CLIENT_LIFETIME
#include "pps_client_lifetime.c"
#endif
#ifdef SS_COMPAT_REFERENCE_RTC
#include "reference_rtc.c"
#endif
#ifdef SS_COMPAT_PIPES
#include "pipes.c"
#endif
#ifdef SS_COMPAT_IPC
#include "ipc.c"
#endif
#ifdef SS_COMPAT_THREAD_COND
#include "condition.c"
#endif
#endif
#ifdef SS_COMPAT_GRAPHICS
#include "graphics.c"
#ifdef SS_COMPAT_EGL
#include "egl.c"
#endif
#endif
#if defined(SS_COMPAT_ZLIB_API) || defined(SS_COMPAT_LIBXML_API) || defined(SS_COMPAT_QTCORE_API)
#ifdef SS_COMPAT_QTCORE_API
static u32 import_traps[512][4] __attribute__((aligned(4)));static unsigned trap_count;
#ifdef SS_COMPAT_QTGUI_API
static const char *qt_data_guards[16];
#else
static const char *qt_data_guards[12];
#endif
static unsigned qt_data_guard_count;
#elif defined(SS_COMPAT_LIBXML_API)
static u32 import_traps[64][4] __attribute__((aligned(4)));static unsigned trap_count,unsupported_data_count;
#else
static u32 import_traps[32][4] __attribute__((aligned(4)));static unsigned trap_count;
#endif
static void unsupported_called(const char *name){text(name);fail("unsupported import called");}
#endif
#ifdef SS_COMPAT_SERVICES
#include "pthread_keys.c"
#endif
#ifdef SS_COMPAT_PROCESS_IDENTITY
#include "process_identity.c"
#endif
#if defined(SS_COMPAT_LIBXML_LIBC) || defined(SS_COMPAT_PROCESS_ENV)
#include "environment.c"
#endif
#if defined(SS_COMPAT_LIBXML_LIBC) || defined(SS_COMPAT_QTGUI_WINDOW)
#include "component_prng.c"
#endif
#ifdef SS_COMPAT_LIBXML_LIBC
#if !defined(SS_COMPAT_LIBXML_API) || defined(SS_COMPAT_FS)
#error Narrow component libc services require isolated component profile
#endif
#include "xml_libc.c"
extern unsigned __aeabi_uidivmod(unsigned,unsigned);
#endif
#ifdef SS_COMPAT_DLOPEN
#ifndef SS_COMPAT_MULTI
#error Resident dynamic lookup requires the actual dependency loader
#endif
void *dlopen(const char *,int);void *dlsym(void *,const char *);int dlclose(void *);char *dlerror(void);
#endif
#ifdef SS_COMPAT_STACK_AVAIL
size_t __stackavail(void);
#endif
#ifdef SS_COMPAT_QTCORE_API
/* Existing independently qualified RTABI quotient/remainder register bridges.
 * Only their addresses are used here; the actual guest observes r0..r3. */
extern unsigned __aeabi_uidivmod(unsigned,unsigned);
extern uint64_t __aeabi_uldivmod(uint64_t,uint64_t);
extern int64_t __aeabi_ldivmod(int64_t,int64_t);
#endif
#if defined(SS_COMPAT_QTCORE_APPLICATION) && !defined(SS_COMPAT_THREAD_ONCE)
static int ss_qt_once_initial_inspection(void *object,void (*initialize)(void)){
 if(!ss_user_writable((u32)object,4))fail("Qt once object address");(void)initialize;
 printf("SS_ORIGINAL_QT_ONCE_INITIAL_WORD:%u\n",*(u32 *)object);
 fail("native Qt once initializer not yet qualified");return 48;
}
#endif
#ifdef SS_COMPAT_C_LOCALE
#include "c_locale.c"
#include "component_string.c"
#include "charset_lookup.c"
#endif
#if defined(SS_COMPAT_QTCORE_APPLICATION) && defined(SS_COMPAT_PIPES)
#include "native_pipe_flags.c"
#endif
#if defined(SS_COMPAT_QT_QNX_PLUGIN) && defined(SS_COMPAT_THREAD_ATTR)
/* Actual default Qt QThread path calls INHERIT_SCHED0. Every reference
 * context uses the same immutable cooperative scheduling policy; no priority
 * mutation or explicit realtime policy exists. Children genuinely inherit it.
 * Non-inherit modes remain unsupported, not successful ignored hints. */
static int ss_qt_inherit_default_policy(void *attribute,int mode){if(!ss_attr_find(attribute))return 22;return mode?48:0;}
static int ss_qnx_display_query_trace(void *display,int property,int *out){int result=screen_get_display_property_iv(display,property,out);
 if(result&&*__get_errno_ptr()==48){printf("SS_ORIGINAL_QNX_DISPLAY_PROPERTY:%d DISPLAY:%08X\n",property,(unsigned)display);fail("native display property not yet qualified");}return result;
}
#ifdef SS_COMPAT_QTGUI_WINDOW
static int ss_qt_window_get_observe(void *window,int property,int *value){int result=screen_get_window_property_iv(window,property,value);if(result){printf("SS_ORIGINAL_QNX_WINDOW_GET_PROPERTY:%d ERROR:%d\n",property,*__get_errno_ptr());fail("native window getter not yet qualified");}return result;}
static int ss_qt_buffer_get_observe(void *buffer,int property,int *value){int result=screen_get_buffer_property_iv(buffer,property,value);if(result){printf("SS_ORIGINAL_QNX_BUFFER_GET_PROPERTY:%d ERROR:%d\n",property,*__get_errno_ptr());fail("native buffer getter not yet qualified");}return result;}
static int ss_qt_window_property_observe(void *window,int property,const int *value){int result=screen_set_window_property_iv(window,property,value);
 if(result&&*__get_errno_ptr()==48){printf("SS_ORIGINAL_QNX_WINDOW_PROPERTY:%d VALUE:%d\n",property,value&&ss_user_readable((u32)value,4)?*value:-999);fail("native window property not yet qualified");}return result;}
#endif
static int ss_qt_native_detach_observe(void *attribute,int state){int result=pthread_attr_setdetachstate(attribute,state);printf("SS_ORIGINAL_QT_ATTR_DETACH_STATE:%d RESULT:%d\n",state,result);return result;}
#endif
#ifdef SS_COMPAT_IEEE_NAN
#include "native_nan.c"
#endif
#ifdef SS_COMPAT_NATIVE_TIMEZONE
#include "timezone.c"
#endif
#ifdef SS_COMPAT_ANON_MAPS
static void *ss_native_mmap(void *,size_t,int,int,int,unsigned);
static int ss_native_munmap(void *,size_t);
static void ss_maps_initialize(void);
static int ss_maps_access(u32,u32,unsigned);
#endif
#ifdef SS_COMPAT_NATIVE_STRTOD
static double ss_native_strtod(const char *,char **);
#endif
#ifdef SS_COMPAT_NATIVE_MATH
static double ss_native_floor(double);
static short ss_native_dtest(const double *);
static int ss_native_dsign(double);
static double ss_native_fabs(double);
static double ss_native_fmod(double,double);
static int ss_native_fltrounds(void);
static float ss_native_fsin(float,unsigned);
#endif
#ifdef SS_COMPAT_NATIVE_CONSOLE
#include "native_console.c"
#endif
#ifdef SS_COMPAT_NATIVE_CASE_TABLE
#include "native_case.c"
#endif
static uintptr_t symbol(const char *s,int function,int weak){
#define BIND(x) if(!strcmp(s,#x))return (uintptr_t)x
#ifdef SS_COMPAT_NATIVE_CASE_TABLE
 if(!strcmp(s,"_Touptab"))return ss_native_upper_table();
#endif
#ifdef SS_COMPAT_NATIVE_CONSOLE
 if(!strcmp(s,"_Stderr"))return (uintptr_t)SS_NATIVE_STDERR;
 if(!strcmp(s,"_Stdout"))return (uintptr_t)SS_NATIVE_STDOUT;
 if(!strcmp(s,"fprintf"))return (uintptr_t)ss_native_fprintf;
 if(!strcmp(s,"fflush"))return (uintptr_t)ss_native_fflush;
#endif
#ifdef SS_COMPAT_NATIVE_MATH
 if(!strcmp(s,"_Fltrounds"))return (uintptr_t)ss_native_fltrounds;
 if(!strcmp(s,"_FSin"))return (uintptr_t)ss_native_fsin;
 if(!strcmp(s,"_Dtest"))return (uintptr_t)ss_native_dtest;
 if(!strcmp(s,"_Dsign"))return (uintptr_t)ss_native_dsign;
 if(!strcmp(s,"floor"))return (uintptr_t)ss_native_floor;
 if(!strcmp(s,"fabs"))return (uintptr_t)ss_native_fabs;
 if(!strcmp(s,"fmod"))return (uintptr_t)ss_native_fmod;
#endif
#ifdef SS_COMPAT_NATIVE_STRTOD
 if(!strcmp(s,"strtod"))return (uintptr_t)ss_native_strtod;
#endif
#ifdef SS_COMPAT_IEEE_NAN
 if(!strcmp(s,"_Nan"))return (uintptr_t)&ss_native_nan;
#endif
#ifdef SS_COMPAT_NATIVE_TIMEZONE
 if(!strcmp(s,"tzset"))return (uintptr_t)ss_native_tzset;
 if(!strcmp(s,"mktime"))return (uintptr_t)ss_native_mktime;
 if(!strcmp(s,"localtime_r"))return (uintptr_t)ss_native_localtime_r;
 if(!strcmp(s,"gmtime_r"))return (uintptr_t)ss_native_gmtime_r;
 if(!strcmp(s,"timezone"))return (uintptr_t)&ss_native_timezone;
 if(!strcmp(s,"daylight"))return (uintptr_t)&ss_native_daylight;
 if(!strcmp(s,"tzname"))return (uintptr_t)ss_native_tzname;
#endif
#ifdef SS_COMPAT_ANON_MAPS
 if(!strcmp(s,"mmap"))return (uintptr_t)ss_native_mmap;
 if(!strcmp(s,"munmap"))return (uintptr_t)ss_native_munmap;
#endif
#ifdef SS_COMPAT_GNU_STREAMS
 /* Private free-library syscall namespace, never a proprietary libc ABI. */
 if(!strcmp(s,"__moddi3"))return (uintptr_t)ss_stream_moddi3;
 if(!strcmp(s,"ss_stream_heap_allocate"))return (uintptr_t)malloc;
 if(!strcmp(s,"ss_stream_heap_resize"))return (uintptr_t)realloc;
 if(!strcmp(s,"ss_stream_heap_release"))return (uintptr_t)free;
 if(!strcmp(s,"ss_stream_console_write"))return (uintptr_t)write;
 if(!strcmp(s,"ss_stream_abnormal_exit"))return (uintptr_t)_exit;
#endif
#if defined(SS_COMPAT_QT_QNX_PLUGIN) && defined(SS_COMPAT_THREAD_ATTR)
#ifdef SS_COMPAT_QTGUI_WINDOW
 if(!strcmp(s,"screen_get_window_property_iv"))return (uintptr_t)ss_qt_window_get_observe;
 if(!strcmp(s,"screen_get_buffer_property_iv"))return (uintptr_t)ss_qt_buffer_get_observe;
 if(!strcmp(s,"screen_set_window_property_iv"))return (uintptr_t)ss_qt_window_property_observe;
#endif
 if(!strcmp(s,"pthread_attr_setdetachstate"))return (uintptr_t)ss_qt_native_detach_observe;
 if(!strcmp(s,"pthread_attr_setinheritsched"))return (uintptr_t)ss_qt_inherit_default_policy;
 if(!strcmp(s,"screen_get_display_property_iv"))return (uintptr_t)ss_qnx_display_query_trace;



#endif
#ifdef SS_COMPAT_QTCORE_APPLICATION
 if(!strcmp(s,"ucnv_getStandardName"))return (uintptr_t)ss_charset_standard_name;
 if(!strcmp(s,"stat64"))return (uintptr_t)ss_process_stat64;
 if(!strcmp(s,"open64"))return (uintptr_t)ss_process_open64;
#if defined(SS_COMPAT_QTGUI_APPLICATION) || defined(SS_COMPAT_QML_API)
 if(!strcmp(s,"open"))return (uintptr_t)ss_process_open;
 if(!strcmp(s,"realpath"))return (uintptr_t)ss_process_realpath;
#endif
 if(!strcmp(s,"sysconf"))return (uintptr_t)ss_process_sysconf;
#ifdef SS_COMPAT_PIPES
 if(!strcmp(s,"fcntl"))return (uintptr_t)ss_native_pipe_fcntl;
#endif
#endif
#ifdef SS_COMPAT_C_LOCALE
 if(!strcmp(s,"setlocale"))return (uintptr_t)ss_c_setlocale;
 if(!strcmp(s,"strrchr"))return (uintptr_t)ss_component_strrchr;
 if(!strcmp(s,"strncpy"))return (uintptr_t)ss_component_strncpy;
 if(!strcmp(s,"strstr"))return (uintptr_t)ss_component_strstr;
 if(!strcmp(s,"strerror"))return (uintptr_t)ss_component_strerror;
#endif
#ifdef SS_COMPAT_PROCESS_ENV
 BIND(getenv);if(!strcmp(s,"environ"))return (uintptr_t)&environ;
#endif
#ifdef SS_COMPAT_PROCESS_IDENTITY
 BIND(getuid);BIND(geteuid);BIND(getgid);BIND(getegid);
 if(!strcmp(s,"getcwd"))return (uintptr_t)ss_process_getcwd;
#endif
#ifdef SS_COMPAT_CXX_ALLOC
 if(!strcmp(s,"_Znwj")||!strcmp(s,"_Znaj"))return (uintptr_t)ss_cpp_allocate;
 if(!strcmp(s,"_ZdlPv")||!strcmp(s,"_ZdaPv"))return (uintptr_t)ss_cpp_deallocate;
 if(!strcmp(s,"_ZnwjRKSt9nothrow_t")||!strcmp(s,"_ZnajRKSt9nothrow_t"))return (uintptr_t)ss_cpp_allocate_nothrow;
 if(!strcmp(s,"_ZSt7nothrow"))return (uintptr_t)&ss_cpp_nothrow_tag;
#endif
#ifdef SS_COMPAT_QTCORE_API
 BIND(__aeabi_ldivmod);BIND(__aeabi_uldivmod);BIND(__aeabi_uidivmod);
 if(!strcmp(s,"__aeabi_uidiv"))return (uintptr_t)__udivsi3;
 if(!strcmp(s,"__aeabi_idiv"))return (uintptr_t)__divsi3;
#endif
#if defined(SS_COMPAT_QTCORE_APPLICATION) && !defined(SS_COMPAT_THREAD_ONCE)
 if(!strcmp(s,"pthread_once"))return (uintptr_t)ss_qt_once_initial_inspection;
#endif
#ifdef SS_COMPAT_STACK_AVAIL
 BIND(__stackavail);
#endif
#ifdef SS_COMPAT_SCREEN_DISPLAY
 BIND(screen_get_context_property_iv);BIND(screen_get_context_property_pv);BIND(screen_get_display_property_iv);BIND(screen_get_display_property_cv);BIND(screen_get_display_property_pv);
#endif
#ifdef SS_COMPAT_PIPES
 BIND(pipe);BIND(select);BIND(read);BIND(close);BIND(fcntl);
#endif
#ifdef SS_COMPAT_IPC_VECTORS
 BIND(MsgSendv);BIND(MsgSendv_r);BIND(MsgSendvnc);BIND(MsgSendvnc_r);BIND(MsgReceivev);BIND(MsgReceivev_r);BIND(MsgReplyv);BIND(MsgReplyv_r);
#endif
#ifdef SS_COMPAT_IPC
 BIND(ChannelCreate);BIND(ChannelCreate_r);BIND(ChannelDestroy);BIND(ChannelDestroy_r);BIND(ConnectAttach);BIND(ConnectAttach_r);BIND(ConnectDetach);BIND(ConnectDetach_r);
 BIND(MsgSend);BIND(MsgSend_r);BIND(MsgSendnc);BIND(MsgSendnc_r);BIND(MsgReceive);BIND(MsgReceive_r);BIND(MsgReply);BIND(MsgReply_r);BIND(MsgRead);BIND(MsgRead_r);BIND(MsgError);BIND(MsgError_r);
#endif
#ifdef SS_COMPAT_QTGUI_WINDOW
 BIND(rand_r);
#endif
#ifdef SS_COMPAT_LIBXML_LIBC
 BIND(getenv);BIND(time);BIND(rand_r);BIND(__aeabi_uidivmod);
 if(!strcmp(s,"_Touptab"))return (uintptr_t)&ss_component_upper;
#endif
#ifdef SS_COMPAT_THREAD_NAMES
 BIND(pthread_setname_np);BIND(pthread_getname_np);
#endif
#ifdef SS_COMPAT_CANCEL_STATE
 BIND(pthread_setcancelstate);BIND(pthread_testcancel);
#endif
#ifdef SS_COMPAT_THREAD_NATIVE_TLS
 BIND(__tls);
#endif
#ifdef SS_COMPAT_THREAD_ATTR
 BIND(pthread_attr_init);BIND(pthread_attr_destroy);BIND(pthread_attr_setstacksize);BIND(pthread_attr_getstacksize);BIND(pthread_attr_setdetachstate);BIND(pthread_attr_getdetachstate);BIND(pthread_attr_setguardsize);BIND(pthread_attr_getguardsize);
#endif
#ifdef SS_COMPAT_THREAD_ONCE
 BIND(pthread_once);
#endif
#ifdef SS_COMPAT_THREAD_COND
 BIND(pthread_cond_init);BIND(pthread_cond_destroy);BIND(pthread_cond_wait);BIND(pthread_cond_timedwait);BIND(pthread_cond_signal);BIND(pthread_cond_broadcast);
 BIND(pthread_condattr_init);BIND(pthread_condattr_destroy);BIND(pthread_condattr_setclock);BIND(pthread_condattr_getclock);
#endif
#ifdef SS_COMPAT_THREAD_MUTEX
 BIND(pthread_mutex_init);BIND(pthread_mutex_destroy);BIND(pthread_mutex_lock);BIND(pthread_mutex_trylock);BIND(pthread_mutex_unlock);
#endif
#ifdef SS_COMPAT_THREADS
 BIND(pthread_create);BIND(pthread_join);BIND(pthread_detach);BIND(pthread_self);BIND(sched_yield);BIND(ss_compat_heap_statistics);
#endif
#ifdef SS_COMPAT_DLOPEN
 BIND(dlopen);BIND(dlsym);BIND(dlclose);BIND(dlerror);
#endif
#ifdef SS_COMPAT_CXX
 BIND(__aeabi_atexit);BIND(__cxa_atexit);BIND(__cxa_finalize);BIND(__cxa_guard_acquire);BIND(__cxa_guard_release);BIND(__cxa_guard_abort);BIND(__cxa_pure_virtual);
#endif
#ifdef SS_COMPAT_GRAPHICS
 BIND(ss_gl_call);BIND(ss_gl_present);
#ifdef SS_COMPAT_EGL
 BIND(eglBindAPI); BIND(eglQueryAPI); BIND(eglQueryString); BIND(eglQuerySurface); BIND(eglQueryContext); BIND(eglGetCurrentContext); BIND(eglGetCurrentDisplay); BIND(eglGetCurrentSurface); BIND(eglReleaseThread); BIND(eglCreatePbufferSurface);
 BIND(eglGetDisplay);BIND(eglInitialize);BIND(eglGetConfigs);BIND(eglChooseConfig);BIND(eglGetConfigAttrib);BIND(eglCreateContext);BIND(eglCreateWindowSurface);BIND(eglMakeCurrent);BIND(eglGetProcAddress);BIND(eglSwapInterval);BIND(eglSwapBuffers);BIND(eglGetError);BIND(eglDestroyContext);BIND(eglDestroySurface);BIND(eglTerminate);
#ifdef SS_COMPAT_GLES
 BIND(glClearColor);BIND(glClear);BIND(glGetError);
 if(function){__eglMustCastToProperFunctionPointerType entry=gles_lookup(s);if(entry)return (uintptr_t)entry;}
#endif
#endif
#endif
 #ifdef SS_COMPAT_SERVICES
 BIND(pthread_key_create);BIND(pthread_key_delete);BIND(pthread_setspecific);BIND(pthread_getspecific);BIND(pthread_exit);
 BIND(screen_create_context);BIND(screen_destroy_context);BIND(screen_create_window);BIND(screen_destroy_window);BIND(screen_set_window_property_iv);BIND(screen_get_window_property_iv);BIND(screen_create_window_buffers);BIND(screen_get_window_property_pv);BIND(screen_get_buffer_property_pv);BIND(screen_get_buffer_property_iv);BIND(screen_post_window);BIND(screen_flush_context);BIND(delay);BIND(__get_errno_ptr);
 #endif
 BIND(malloc);BIND(realloc);BIND(memmove);BIND(strchr);
 BIND(puts);BIND(printf);
#ifdef SS_COMPAT_GNU_DIVMOD
 if(!strcmp(s,"__gnu_uldivmod_helper"))return (uintptr_t)ss_gnu_uldivmod;
#endif
 BIND(__udivsi3);BIND(__divsi3);BIND(__umodsi3);BIND(__modsi3);BIND(__umoddi3);
#ifdef SS_COMPAT_FS
 BIND(open);BIND(openat);BIND(mkdirat);BIND(close);BIND(fsync);BIND(fstat);BIND(fstatat);BIND(read);BIND(lseek);BIND(fcntl);BIND(renameat);BIND(unlinkat);BIND(getuid);BIND(time);BIND(fopen);BIND(fclose);BIND(fprintf);BIND(ss_fs_format_owned);BIND(ss_fs_programmed_sectors);
#ifdef SS_COMPAT_FS_DEPLOY
 BIND(ss_compat_install);
 BIND(ss_compat_stage_installed_boot);
#ifdef SS_COMPAT_USB
 BIND(ss_usb_storage_present);
#endif
#endif
#endif
#ifdef SS_COMPAT_SERVICES
 #ifdef SS_COMPAT_REFERENCE_RTC
 BIND(gettimeofday);
#ifdef SS_COMPAT_QML_API
 if(!strcmp(s,"time"))return (uintptr_t)ss_reference_time;
#endif
 #endif
 BIND(clock_gettime);BIND(clock_getres);BIND(nanosleep);
 #ifdef SS_COMPAT_SCREEN_USER_EVENTS
 BIND(screen_set_event_property_iv);BIND(screen_send_event);BIND(getpid);
 #endif
 #ifdef SS_COMPAT_WINDOW_GROUP
 BIND(screen_create_window_group);BIND(screen_get_window_property_cv);
 #endif
 #if defined(SS_COMPAT_WINDOW_PRESENT) && defined(SS_COMPAT_SCREEN_DISPLAY)
 BIND(screen_set_window_property_pv);
 #endif
 #ifdef SS_COMPAT_SCREEN_EVENT_WINDOW
 BIND(screen_get_event_property_pv);
 #endif
 #ifdef SS_COMPAT_PPS_CLIENT_LIFETIME
 BIND(pps_encoder_initialize);BIND(pps_decoder_initialize);BIND(pps_encoder_cleanup);BIND(pps_decoder_cleanup);BIND(pps_encoder_reset);BIND(pps_encoder_buffer);BIND(pps_encoder_length);
 #endif
 #ifdef SS_COMPAT_SCREEN_FILL
 BIND(screen_fill);BIND(screen_flush_blits);
 #ifdef SS_COMPAT_SCREEN_BLIT
 BIND(screen_blit);
 #endif
 #endif
 BIND(screen_create_event);BIND(screen_destroy_event);BIND(screen_get_event);BIND(screen_get_event_property_iv);BIND(ss_compat_milliseconds);
#endif
#ifdef SS_COMPAT_GNU_RTTI
 if(!strcmp(s,"__dynamic_cast"))return (uintptr_t)ss_gnu_dynamic_cast;
 if(!strcmp(s,"_ZTVN10__cxxabiv117__class_type_infoE"))return (uintptr_t)ss_gnu_class_vtable;
 if(!strcmp(s,"_ZTVN10__cxxabiv120__si_class_type_infoE"))return (uintptr_t)ss_gnu_si_vtable;
 if(!strcmp(s,"_ZTVN10__cxxabiv121__vmi_class_type_infoE"))return (uintptr_t)ss_gnu_vmi_vtable;
#endif
 BIND(abort);BIND(_exit);BIND(_init_libc);BIND(atexit);BIND(calloc);BIND(exit);BIND(free);BIND(memcmp);BIND(memcpy);BIND(memset);BIND(snprintf);BIND(strcmp);BIND(strcpy);BIND(strlen);BIND(strncmp);BIND(vsnprintf);BIND(write);BIND(__divdi3);BIND(__udivdi3);
#undef BIND
 if(weak)return 0; /* ELF undefined weak: absence is null, never fabricated success. */
#if defined(SS_COMPAT_ZLIB_API) || defined(SS_COMPAT_LIBXML_API) || defined(SS_COMPAT_QTCORE_API)
#ifdef SS_COMPAT_QTCORE_API
 {unsigned i;for(i=0;i<trap_count;i++)if(!strcmp((const char *)import_traps[i][2],s))return (uintptr_t)import_traps[i];}
#endif
 if(function && trap_count<sizeof(import_traps)/sizeof(import_traps[0])){u32 *v=import_traps[trap_count++];v[0]=0xe59f0000;v[1]=0xe59ff000;v[2]=(u32)s;v[3]=(u32)unsupported_called;return (uintptr_t)v;}
#ifdef SS_COMPAT_QTCORE_API
 if(!function){static const char *allowed[]={"tzname","_ZTISt9exception","_Stdout","_ZSt7nothrow","_Flt","_Ctype","_Stderr","_ZTVN10__cxxabiv121__vmi_class_type_infoE","_ZTVN10__cxxabiv117__class_type_infoE","environ","timezone","_ZTVN10__cxxabiv120__si_class_type_infoE"
#ifdef SS_COMPAT_QTGUI_API
,"_Dbl","_Inf","_Touptab"
#ifdef SS_COMPAT_QML_API
,"_Tolotab","_Nan" /* Observed unresolved data only; inaccessible on use. */
#endif
#endif
};unsigned i;
  for(i=0;i<qt_data_guard_count;i++)if(!strcmp(qt_data_guards[i],s))return 0x60000000u+i*4;
  for(i=0;i<sizeof(allowed)/sizeof(allowed[0]);i++)if(!strcmp(allowed[i],s)){if(qt_data_guard_count==sizeof(qt_data_guards)/sizeof(qt_data_guards[0]))fail("Qt data guard capacity");text("SS_UNIMPLEMENTED_QT_DATA_GUARD:");text(s);text("\n");qt_data_guards[qt_data_guard_count]=s;return 0x60000000u+4*qt_data_guard_count++;}
 }
#endif
#ifdef SS_COMPAT_LIBXML_API
 /* These exact unresolved data imports remain inaccessible. No fabricated
  * stdio/ctype structures: an attempted use produces a real MMU fault. */
 if(!function&&unsupported_data_count<4&&(!strcmp(s,"_Stdout")||!strcmp(s,"_Stdin")||!strcmp(s,"_Stderr")||!strcmp(s,"_Touptab"))){text("SS_UNSUPPORTED_DATA_GUARD:");text(s);text("\n");return 0x60000000u+4*unsupported_data_count++;}
#endif
#endif
 (void)function;text(s);fail("unsupported import");return 0;
}
/* Larger owned-code loader experiment, driven by observed QtCore file sizes
 * and dynamic tables. The existing production reference keeps its small bounds.
 * Expanded process RAM is disjoint from raw staging, media and graphics RAM. */
#ifdef SS_COMPAT_LARGE_LOADER
#define SS_IMAGE_LIMIT 0x800000u
#define SS_PROCESS_END 0x1f00000u
#define SS_SYMBOL_LIMIT 16384u
#define SS_RELOCATION_LIMIT 262144u
#define SS_STACK_BASE 0x1fff000u
#define SS_NEEDED_LIMIT 16u
#else
#define SS_IMAGE_LIMIT 1048576u
#define SS_PROCESS_END 0x300000u
#define SS_SYMBOL_LIMIT 4096u
#define SS_RELOCATION_LIMIT 8192u
#define SS_STACK_BASE 0x3ff000u
#define SS_NEEDED_LIMIT 8u
#endif
#ifdef SS_COMPAT_STACK_AVAIL
#ifndef SS_COMPAT_THREADS
#error Stack availability requires actual current-context bounds
#endif
/* Measured current ARM SP, not a nominal stack size or vendor TCB copy.
 * Child bounds exclude both actual8-byte canaries; root uses the declared
 * process stack. Privileged boot/out-of-stack calls return zero conservatively.
 * No protected page, dynamic growth or alternate signal stack is advertised. */
size_t __stackavail(void){u32 sp,low,high;struct ss_thread *thread;ss_thread_setup();thread=ss_threads+ss_current;
 __asm__ volatile("mov %0,sp":"=r"(sp));
 if(!ss_current){low=SS_STACK_BASE-131072;high=SS_STACK_BASE;}
 else{unsigned bytes=SS_THREAD_STACK_BYTES;
#ifdef SS_COMPAT_THREAD_ATTR
 bytes=thread->stack_bytes;
#endif
 if(!thread->stack||bytes<16)return 0;low=(u32)thread->stack+8;high=(u32)thread->stack+bytes-8;}
 if(sp<low||sp>high)return 0;return sp-low;
}
#endif
static u32 table[4096] __attribute__((aligned(16384)));
static void mmu(void){u32 i,base=(u32)table,domain=1;
 /* ARMv7 short descriptors: TEX=1,C=B=0 is Normal noncacheable RAM.
  * TEX=C=B=0 was Strongly Ordered and faulted on a real compiler-generated
  * unaligned VLD1.64 of the media epoch. MMIO remains ordered and XN. */
 u32 ram=0x11c02;
 memset(table,0,sizeof(table));for(i=0x800;i<0x900;i++)table[i]=(i<<20)|ram;for(i=0x400;i<0x500;i++)table[i]=(i<<20)|0xc12;for(i=1;i<4;i++)table[i]=((0x80f+i)<<20)|ram;table[0x580]=0x58000c12;
#ifdef SS_COMPAT_LARGE_LOADER
 for(i=4;i<32;i++)table[i]=((0x840+i-4)<<20)|ram;
#endif
#ifdef SS_COMPAT_ANON_MAPS
 ss_maps_initialize();
#endif
 __asm__ volatile("dsb sy;mcr p15,0,%0,c2,c0,0;mcr p15,0,%1,c3,c0,0;mov r0,#0;mcr p15,0,r0,c8,c7,0;mrc p15,0,r2,c1,c0,0;orr r2,r2,#1;mcr p15,0,r2,c1,c0,0;isb"::"r"(base),"r"(domain):"r0","r2","memory");}
static int process_address(u32 p,u32 n){return p>=0x100000 && n<=SS_PROCESS_END-0x100000 && p<=SS_PROCESS_END-n;}
#ifdef SS_COMPAT_ANON_MAPS
#include "memory_maps.c"
#endif
struct segment {u32 address,size,flags;};
static struct segment segments[8];static unsigned segment_count;
static int loaded(u32 p,u32 n,unsigned flags){unsigned i;if(!process_address(p,n))return 0;for(i=0;i<segment_count;i++)if((segments[i].flags&flags)==flags && p>=segments[i].address && n<=segments[i].size && p-segments[i].address<=segments[i].size-n)return 1;return 0;}
#if defined(SS_COMPAT_THREAD_MUTEX) || defined(SS_COMPAT_THREAD_CXX) || defined(SS_COMPAT_THREAD_ONCE) || defined(SS_COMPAT_THREAD_ATTR) || defined(SS_COMPAT_LIBXML_LIBC) || defined(SS_COMPAT_IPC) || defined(SS_COMPAT_PIPES) || defined(SS_COMPAT_SCREEN_DISPLAY) || defined(SS_COMPAT_SCREEN_USER_EVENTS) || defined(SS_COMPAT_CANCEL_STATE) || defined(SS_COMPAT_THREAD_NAMES) || defined(SS_COMPAT_REFERENCE_RTC) || defined(SS_COMPAT_WINDOW_GROUP) || defined(SS_COMPAT_WINDOW_PRESENT) || defined(SS_COMPAT_GNU_DIVMOD) || defined(SS_COMPAT_WINDOW_BUFFER_INFO) || defined(SS_COMPAT_SCREEN_FILL) || defined(SS_COMPAT_PPS_CLIENT_LIFETIME) || defined(SS_COMPAT_SCREEN_EVENT_WINDOW) || defined(SS_COMPAT_GLES)
#ifdef SS_COMPAT_MULTI
static int module_access(u32,u32,unsigned);
#endif
static int ss_user_access(u32 p,u32 n,unsigned flags){Block *b;unsigned steps=0;uintptr_t expected=(uintptr_t)heap.bytes,end=expected+sizeof(heap.bytes);
 if(!n)return 0;if(loaded(p,n,flags))return 1;
#ifdef SS_COMPAT_MULTI
 if(module_access(p,n,flags))return 1;
#endif
#ifdef SS_COMPAT_ANON_MAPS
 if(ss_maps_access(p,n,flags))return 1;
#endif
 if(p>=SS_STACK_BASE-131072&&n<=131072&&p<=SS_STACK_BASE-n)return 1;
 for(b=blocks;b;b=b->next){uintptr_t base=(uintptr_t)(b+1);
  if(++steps>262144||!block_address(b)||(uintptr_t)b!=expected||b->magic!=block_magic(b)||!b->size||(b->size&7)||b->free>1||b->size>end-base)fail("mutex heap range metadata");
  expected=base+b->size;if(!b->free&&p>=base&&n<=b->size&&p-base<=b->size-n)return 1;
 }return 0;
}
static int ss_user_writable(u32 p,u32 n){return ss_user_access(p,n,2);}
#if defined(SS_COMPAT_THREAD_COND) || defined(SS_COMPAT_SCREEN_USER_EVENTS) || defined(SS_COMPAT_CANCEL_STATE) || defined(SS_COMPAT_THREAD_NAMES) || defined(SS_COMPAT_REFERENCE_RTC) || defined(SS_COMPAT_WINDOW_GROUP) || defined(SS_COMPAT_WINDOW_PRESENT) || defined(SS_COMPAT_GNU_DIVMOD) || defined(SS_COMPAT_WINDOW_BUFFER_INFO) || defined(SS_COMPAT_SCREEN_FILL) || defined(SS_COMPAT_PPS_CLIENT_LIFETIME) || defined(SS_COMPAT_SCREEN_EVENT_WINDOW) || defined(SS_COMPAT_GLES)
static int ss_user_readable(u32 p,u32 n){return ss_user_access(p,n,4);}
#endif
#endif

extern void enter(u32,u32,u32) __attribute__((noreturn));
static u32 mmc_cmd(unsigned cmd,u32 arg,unsigned kind){volatile u32 *base=(volatile u32 *)0x480b4000;unsigned i;base[0x230/4]=0xffffffffu;base[0x208/4]=arg;base[0x20c/4]=cmd<<24|kind;for(i=0;i<100000;i++){u32 status=base[0x230/4];if(status&0xffff0000u)fail("MMC command");if(status&1)return base[0x210/4];}fail("MMC timeout");return 0;}
static void mmc_sector(u32 sector,u32 *out,int block){volatile u32 *base=(volatile u32 *)0x480b4000;unsigned i;base[0x204/4]=512;mmc_cmd(17,block?sector:sector*512,(2u<<16)|(1u<<21)|(1u<<4));if((base[0x224/4]&0xc00)!=0x800)fail("MMC read buffer state");for(i=0;i<128;i++)out[i]=base[0x220/4];}
static void media_write(u32 sector,const u32 *data,int block){volatile u32 *base=(volatile u32 *)0x480b4000;unsigned i;base[0x204/4]=512;mmc_cmd(24,block?sector:sector*512,(2u<<16)|(1u<<21));if((base[0x224/4]&0xc00)!=0x400)fail("MMC write buffer state");for(i=0;i<128;i++)base[0x220/4]=data[i];if(!(base[0x230/4]&2))fail("MMC write incomplete");}
static void storage_test(int block){u32 before[128],after[128],pattern[128];unsigned i;mmc_sector(511,before,block);for(i=0;i<128;i++)pattern[i]=0x5343414e^i;media_write(511,pattern,block);mmc_sector(511,after,block);if(memcmp(after,pattern,512))fail("MMC write readback");
#ifdef SS_COMPAT_DIRTY_EXIT
 text("SS_COMPAT_INTERRUPTED_STORAGE_WRITE\n");halt(42);
#endif
 media_write(511,before,block);mmc_sector(511,after,block);if(memcmp(after,before,512))fail("MMC restore readback");text("SS_COMPAT_STORAGE_WRITE_READ_RESTORE_PASS\n");}
static void media_boot(void){volatile u32 *base=(volatile u32 *)0x480b4000;u32 header[128],ocr,n,i;base[0x10/4]=1;base[0x228/4]=0xf00;base[0x22c/4]=5;mmc_cmd(0,0,0);ocr=mmc_cmd(1,0x40ff8000u,2u<<16);if(!(ocr>>31))fail("MMC powerup");mmc_cmd(2,0,1u<<16);mmc_cmd(3,1u<<16,2u<<16);mmc_cmd(7,1u<<16,2u<<16);mmc_cmd(16,512,2u<<16);mmc_sector(0,header,!!(ocr&(1u<<30)));if(header[0]!=0x4c455353u||header[1]<52||header[1]>1048576)fail("media header");n=header[1];
#ifdef SS_COMPAT_FS
 media_block_addressed=!!(ocr&(1u<<30));boot_epoch=(uint64_t)header[3]|((uint64_t)header[4]<<32);
#ifdef SS_COMPAT_FS_DEPLOY
 if(header[2]==1){installed_boot(&n);*(volatile u32 *)0x81fff000=n;text("SS_COMPAT_VERIFIED_INSTALLED_BOOT\n");return;}
#endif
#endif
 storage_test(!!(ocr&(1u<<30)));*(volatile u32 *)0x81fff000=n;for(i=0;i<(n+511)/512;i++)mmc_sector(i+1,(u32 *)(0x82000000+i*512),!!(ocr&(1u<<30)));text("SS_COMPAT_EMMC_BOOT\n");}
#ifdef SS_COMPAT_FS
#include "filesystem.c"
#ifdef SS_COMPAT_FS_DEPLOY
#include "deployment.c"
#endif
#endif
extern int ss_div_bridge_test(void);
static void unaligned_ram_probe(void){
 {u32 v[4] __attribute__((aligned(8)))={0,0x11223344,0xaabbccdd,0},lo,hi;
  __asm__ volatile("vld1.64 {d0},[%2];vmov %0,%1,d0":"=r"(lo),"=r"(hi):"r"(v+1):"d0","memory");
  if(lo!=0x11223344||hi!=0xaabbccdd)fail("unaligned NEON RAM readback");}}
static void selftest(void){char b[80];void *a,*c,*r;uint64_t remain;
 unaligned_ram_probe();text("SS_COMPAT_UNALIGNED_NEON_NORMAL_RAM_PASS\n");
 if(!ss_div_bridge_test())fail("division bridge selftest");
 if(ss_udivrem(0xffffffffffffffffULL,2,&remain)!=0x7fffffffffffffffULL||remain!=1)fail("division selftest");
 if(ss_sdivrem(-9223372036854775807LL,97,&remain)!=-95086309658296657LL||(int64_t)remain!=-78)fail("signed division selftest");
 if(snprintf(b,sizeof(b),"%02X %llu %.2f %ld",10u,18446744073709551615ULL,-13.456,-7L)!=33||strcmp(b,"0A 18446744073709551615 -13.46 -7"))fail("format selftest");
 if(snprintf(b,5,"%s","abcdef")!=6||strcmp(b,"abcd"))fail("bounded format selftest");
 a=calloc(1,100);c=calloc(1,100);if(!a||!c||((uintptr_t)a&7)||((unsigned char *)a)[99])fail("allocator selftest");free(a);free(c);r=calloc(1,400000);if(!r||calloc(SIZE_MAX,2))fail("allocator coalesce/overflow");free(r);
 text("SS_COMPAT_RUNTIME_SELFTEST_PASS\n");}
static u32 strings,symbols,string_bytes,symbol_count,load_bias;
static u32 image_entry,image_type,image_phoff,image_phnum,rel_address,rel_bytes,plt_address,plt_bytes;
#ifdef SS_COMPAT_MULTI
static u32 dso_init,dso_fini,dso_init_array,dso_init_bytes,dso_fini_array,dso_fini_bytes;
static u32 needed[SS_NEEDED_LIMIT],needed_count,soname;
static uintptr_t module_symbol(const char *);
#endif
static const char *symbol_name(const u32 *symbol_entry){
    u32 offset=symbol_entry[0],n;
    if(offset>=string_bytes)fail("symbol offset");
    for(n=0;n<string_bytes-offset && ((const char *)strings)[offset+n];n++){}
    if(n==string_bytes-offset)fail("symbol string");
    return (const char *)(strings+offset);
}
#ifdef SS_COMPAT_RELOCATION_CACHE
/* One current-image cache, invalidated on every module selection. All modules
 * are parsed before linking; no constructor runs during this pass. Cache only
 * values produced by the unchanged checked resolver, including weak zero. */
static u32 relocation_values[SS_SYMBOL_LIMIT];
static unsigned char relocation_valid[SS_SYMBOL_LIMIT];
static unsigned relocation_cache_hits,relocation_cache_misses;
static void relocation_cache_reset(void){memset(relocation_valid,0,sizeof(relocation_valid));}
#endif
#ifdef SS_COMPAT_RELOCATION_CACHE
static u32 uncached_symbol_value(u32 index){
#else
static u32 symbol_value(u32 index){
#endif
    const u32 *s;
    if(index>=symbol_count)fail("symbol index");
    s=(const u32 *)(symbols+index*16);
    if(s[3]>>16){
        u32 value=s[1]+load_bias;
        if(value<s[1]||!loaded(value&~1u,1,4))fail("defined symbol bounds");
        return value;
    }
#ifdef SS_COMPAT_MULTI
    {uintptr_t value=module_symbol(symbol_name(s));if(value)return value;}
#endif
    return symbol(symbol_name(s),(s[3]&15)==2,(s[3]&0xf0)==0x20);
}
#ifdef SS_COMPAT_RELOCATION_CACHE
static u32 symbol_value(u32 index){
 if(index>=symbol_count||index>=SS_SYMBOL_LIMIT)fail("cached symbol index");
 if(relocation_valid[index]){relocation_cache_hits++;return relocation_values[index];}
 relocation_cache_misses++;relocation_values[index]=uncached_symbol_value(index);relocation_valid[index]=1;return relocation_values[index];
}
#endif
static void relocate(u32 address,u32 bytes){
    u32 i;
    if(!bytes)return;
    if(bytes%8||bytes>SS_RELOCATION_LIMIT||!loaded(address,bytes,4))fail("relocation table");
    for(i=0;i<bytes/8;i++){
#ifdef SS_COMPAT_QTQUICK_API
        if(!(i&4095)){text("SS_QUICK_RELOCATION_PROGRESS:");hex32(i);text("/");hex32(bytes/8);text("\n");}
#endif
        const u32 *rel=(const u32 *)address+i*2;
        u32 target=rel[0]+load_bias,type=rel[1]&255,index=rel[1]>>8;
        if((target&3)||target<rel[0]||!loaded(target,4,2))fail("relocation target");
        if(type==23){
            u32 value=*(u32 *)target+load_bias;
            if(index||value<load_bias||!loaded(value&~1u,1,4))fail("relative relocation");
            *(u32 *)target=value;
        }else if(type==21||type==22)*(u32 *)target=symbol_value(index);
        else if(type==2){u32 value=symbol_value(index),addend=*(u32 *)target;*(u32 *)target=((value&~1u)+addend)|(value&1u);}
        else fail("unsupported relocation");
    }
}
static uintptr_t exported(const char *name){
#ifdef SS_COMPAT_QTGUI_API
 {uintptr_t value=module_symbol(name);if(!value)fail("reviewed component export absent");return value;}
#endif
u32 i;
    for(i=0;i<symbol_count;i++){
        const u32 *s=(const u32 *)(symbols+i*16);
        if((s[3]>>16) && !strcmp(symbol_name(s),name))return symbol_value(i);
    }
    fail("required export");return 0;
}
static void parse_image(const unsigned char *image,u32 image_size,u32 requested_bias){
    const u32 *h=(const u32 *)image;u32 i,entry,phoff,phnum,rel=0,relsz=0,plt=0,pltsz=0,hash=0,syment=0,elf_type,section_offset,section_count;
    segment_count=0;strings=symbols=string_bytes=symbol_count=0;
#ifdef SS_COMPAT_MULTI
    dso_init=dso_fini=dso_init_array=dso_init_bytes=dso_fini_array=dso_fini_bytes=needed_count=soname=0;
#endif
    /* File size, mapped process ranges and dynamic tables remain independently
     * bounded. A larger file never grants access to staging or runtime RAM. */
    if(image_size<52||image_size>SS_IMAGE_LIMIT)fail("image length");
    elf_type=h[4]&0xffff;
    if(h[0]!=0x464c457f||h[1]!=0x10101||(h[4]>>16)!=40||(elf_type!=2&&elf_type!=3))fail("ELF identity");
    load_bias=elf_type==3?requested_bias:0;
    entry=h[6]+load_bias;phoff=h[7];phnum=((const unsigned short *)image)[22];
    if(((const unsigned short *)image)[21]!=32||phoff>image_size||phnum>
#ifdef SS_COMPAT_ELF_TLS
       16
#else
       8
#endif
       ||phnum*32>image_size-phoff||(entry&3))fail("ELF headers");
    for(i=0;i<phnum;i++){
        const u32 *p=(const u32 *)(image+phoff+i*32);
        if(p[0]==1){
            u32 address=p[2]+load_bias,j;
            if(address<p[2]||!process_address(address,p[5])||p[4]>p[5]||p[1]>image_size||p[4]>image_size-p[1]||segment_count==8||(p[6]&3)==3)fail("ELF segment");
            for(j=0;j<segment_count;j++)if(address<segments[j].address+segments[j].size&&segments[j].address<address+p[5])fail("overlapping segment");
            segments[segment_count].address=address;segments[segment_count].size=p[5];segments[segment_count++].flags=p[6];
            memcpy((void *)address,image+p[1],p[4]);memset((void *)(address+p[4]),0,p[5]-p[4]);
        }
    }
    for(i=0;i<phnum;i++){
        const u32 *p=(const u32 *)(image+phoff+i*32);
#ifdef SS_COMPAT_ELF_TLS
        if(p[0]==7){
            if(elf_type!=2||p[1]>image_size||p[4]>image_size-p[1]||p[4]>p[5]||!p[7]||p[7]>4096||(p[7]&(p[7]-1))||p[2]%p[7]!=p[1]%p[7]||!loaded(p[2],p[4],4))fail("ELF TLS file range");
            ss_elf_tls_configure(image+p[1],p[4],p[5],p[7]);
        }
#endif
        if(p[0]==2){
            u32 n;const u32 *d=(const u32 *)(p[2]+load_bias);
            if(!loaded((u32)d,p[5],4)||p[5]>4096)fail("dynamic bounds");
            for(n=0;n<p[5]/8&&d[n*2];n++){
                u32 tag=d[n*2],v=d[n*2+1];
                if(tag==23)plt=v+load_bias;else if(tag==2)pltsz=v;
                else if(tag==17)rel=v+load_bias;else if(tag==18)relsz=v;
                else if(tag==6)symbols=v+load_bias;else if(tag==5)strings=v+load_bias;
                else if(tag==10)string_bytes=v;else if(tag==4)hash=v+load_bias;else if(tag==11)syment=v;
                #ifdef SS_COMPAT_MULTI
                else if(tag==1){if(needed_count==SS_NEEDED_LIMIT)fail("dependency count");needed[needed_count++]=v;}
                else if(tag==14)soname=v;
                else if(tag==12)dso_init=v+load_bias;
                else if(tag==13)dso_fini=v+load_bias;
                else if(tag==25)dso_init_array=v+load_bias;
                else if(tag==27)dso_init_bytes=v;
                else if(tag==26)dso_fini_array=v+load_bias;
                else if(tag==28)dso_fini_bytes=v;
#endif
                else if(elf_type==3&&(tag==12||tag==13||tag==25||tag==26)&&v){
#if !defined(SS_COMPAT_ZLIB_API) && !defined(SS_COMPAT_LIBXML_API) && !defined(SS_COMPAT_QTCORE_API)
                    fail("unsupported DSO lifecycle");
#endif
                }
            }
        }
    }
    section_offset=h[8];section_count=((const unsigned short *)image)[24];
    /* A stripped runtime object may legally have no section table at all.
     * Do not confuse this exact absent-table shape with malformed/extended
     * counts. DT_HASH below remains mandatory and independently bounded. */
    if(!section_offset&&!section_count&&!((const unsigned short *)image)[25]){
        if(((const unsigned short *)image)[23]!=0&&((const unsigned short *)image)[23]!=40)fail("section bounds");
    }else if(!section_offset||!section_count||((const unsigned short *)image)[23]!=40||section_offset>image_size||section_count>256||section_count*40>image_size-section_offset||((const unsigned short *)image)[25]>=section_count)fail("section bounds");
    for(i=0;i<section_count;i++){
        const u32 *sh=(const u32 *)(image+section_offset+i*40);
        if(sh[1]==11){
            if(symbol_count||sh[9]!=16||sh[5]%16||sh[3]+load_bias!=symbols||!loaded(symbols,sh[5],4))fail("symbol section");
            symbol_count=sh[5]/16;
        }
    }
    /* Stripped IFS objects preserve runtime DT_HASH even when the section
     * table no longer describes .dynsym. Count from nchain, never by guessing. */
    if(hash){u32 *words=(u32 *)hash,buckets,count,total,j;
        if(!loaded(hash,8,4))fail("ELF hash header");
        buckets=words[0];count=words[1];
        if(!buckets||buckets>SS_SYMBOL_LIMIT||!count||count>SS_SYMBOL_LIMIT)fail("ELF hash counts");
        total=2+buckets+count;if(!loaded(hash,total*4,4))fail("ELF hash bounds");
        for(j=2;j<total;j++)if(words[j]>=count)fail("ELF hash symbol index");
        if(symbol_count&&symbol_count!=count)fail("ELF symbol count disagreement");
        symbol_count=count;
    }
    if(syment!=16||!symbol_count||symbol_count>SS_SYMBOL_LIMIT||!loaded(symbols,symbol_count*16,4)||!loaded(strings,string_bytes,4)||!string_bytes)fail("dynamic tables");
    if(relsz&&pltsz&&rel<plt+pltsz&&plt<rel+relsz)fail("overlapping relocations");
    image_entry=entry;image_type=elf_type;image_phoff=phoff;image_phnum=phnum;
    rel_address=rel;rel_bytes=relsz;plt_address=plt;plt_bytes=pltsz;

}
static void link_image(void){relocate(rel_address,rel_bytes);relocate(plt_address,plt_bytes);text("SS_COMPAT_ELF_LINKED\n");}
#ifdef SS_COMPAT_MULTI
#include "modules.c"
#ifdef SS_COMPAT_NATIVE_MATH
#include "math_provider.c"
#endif
#ifdef SS_COMPAT_NATIVE_STRTOD
#include "number_provider.c"
#endif
#ifdef SS_COMPAT_NATIVE_TIMEZONE
#include "timezone_provider.c"
#endif
#endif
#ifdef SS_COMPAT_LIBXML_API
#include "xml_api.c"
#endif
#ifdef SS_COMPAT_QTCORE_API
#include "qtcore_api.c"
#endif
#ifdef SS_COMPAT_EMBEDDED_QT_COMPONENTS
/* Same reviewed immutable bytes/staging/table as the separate-loader profile.
 * Embedding allows the existing native RFB harness to launch one owned ELF.
 * Not a firmware image, QNX boot, external package or consumer fallback. */
static void ss_embedded_qt_prepare(void){extern const unsigned char ss_qt_gui_start[],ss_qt_gui_end[],ss_qt_plugin_start[],ss_qt_plugin_end[],ss_qt_table_start[],ss_qt_table_end[],ss_qt_rtc_start[],ss_qt_rtc_end[];
 if((u32)(ss_qt_gui_end-ss_qt_gui_start)!=5716560u||(u32)(ss_qt_plugin_end-ss_qt_plugin_start)!=747940u||(u32)(ss_qt_table_end-ss_qt_table_start)!=176u||(u32)(ss_qt_rtc_end-ss_qt_rtc_start)!=16u)fail("Embedded reviewed Qt image sizes");
 memcpy((void *)0x88000000,ss_qt_gui_start,5716560);memcpy((void *)0x88800000,ss_qt_plugin_start,747940);memcpy((void *)0x81fff200,ss_qt_table_start,176);memcpy((void *)0x81fff400,ss_qt_rtc_start,16);
 text("SS_REVIEWED_QT_COMPONENTS_OWNED_EMBEDDED_BOOTSTRAP\n");
}
#endif
int probe_main(void){
#ifdef SS_COMPAT_EMBEDDED_PROGRAM
    extern const unsigned char ss_program_start[],ss_program_end[];
    const unsigned char *image=ss_program_start;
#else
    const unsigned char *image=(const unsigned char *)0x82000000;
#endif
    u32 entry,phoff,phnum,elf_type;
    u32 image_size=*(volatile u32 *)0x81fff000;
#ifdef SS_COMPAT_EMBEDDED_PROGRAM
    image_size=(u32)(ss_program_end-ss_program_start);
#endif
    text("SS_COMPAT_BOOT\n");
#ifdef SS_COMPAT_UNCONFIGURED_RAM
    text("SS_COMPAT_UNCONFIGURED_RAM_CONTROL\n");unaligned_ram_probe();
#endif
    mmu();text("SS_COMPAT_MMU_ON\n");
#ifdef SS_COMPAT_EMBEDDED_QT_COMPONENTS
    ss_embedded_qt_prepare();
#endif
#ifdef SS_COMPAT_REFERENCE_RTC
    ss_reference_rtc_initialize();
#endif
#ifdef SS_COMPAT_EMMC
    media_boot();image_size=*(volatile u32 *)0x81fff000;
#endif
#ifdef SS_COMPAT_DATA_ABORT
    text("SS_COMPAT_DATA_ABORT_CONTROL\n");
    (void)*(volatile u32 *)0x60000000;
    fail("unmapped memory unexpectedly readable");
#endif
#ifndef SS_COMPAT_NO_VFP
    selftest();
#endif
    parse_image(image,image_size,0x100000);
#ifdef SS_COMPAT_MULTI
    modules_load();
#else
    link_image();
#endif
    entry=image_entry;phoff=image_phoff;phnum=image_phnum;elf_type=image_type;
#ifdef SS_COMPAT_QTCORE_API
    /* Component calls use the declared process stack, not the privileged
     * runtime's boot stack. Stack-argument validation must remain intact. */
    if(elf_type==3)enter((u32)ss_qtcore_apis,SS_STACK_BASE,0);
#endif
#ifdef SS_COMPAT_LIBXML_API
    if(elf_type==3){
#ifdef SS_COMPAT_LIBXML_LIBC
     ss_xml_libc_initialize();
#endif
     ss_xml_memory_apis();}
#endif
#ifdef SS_COMPAT_ELF_TLS
    if(ss_elf_tls_prepare(0))fail("main ELF TLS allocation");ss_elf_tls_activate(0);
#endif
#ifdef SS_COMPAT_ZLIB_API
    if(elf_type==3){
        const char *(*version)(void)=(const char *(*)(void))exported("zlibVersion");
        int (*compress2_)(unsigned char *,u32 *,const unsigned char *,u32,int)=(int (*)(unsigned char *,u32 *,const unsigned char *,u32,int))exported("compress2");
        int (*uncompress_)(unsigned char *,u32 *,const unsigned char *,u32)=(int (*)(unsigned char *,u32 *,const unsigned char *,u32))exported("uncompress");
        static unsigned char original[4096],compressed[5120],restored[4096];u32 size=sizeof(compressed),restored_size=sizeof(restored),j;void *exhaust;
        text("SS_OPEN_SOURCE_API_ONLY_NO_MODULE_CTORS\nSS_ZLIB_VERSION:");text(version());text("\n");
        if(strcmp(version(),"1.2.3"))fail("unexpected zlib component");
        for(j=0;j<sizeof(original);j++)original[j]=(unsigned char)(j*j+17*j);
        if(compress2_(compressed,&size,original,sizeof(original),6)||size>sizeof(compressed))fail("actual compress2");
        if(uncompress_(restored,&restored_size,compressed,size)||restored_size!=sizeof(original)||memcmp(restored,original,sizeof(original)))fail("actual uncompress");
        text("SS_ZLIB_COMPRESSED_HEX:");
        for(j=0;j<size;j++){const char *hex="0123456789abcdef";uart_byte(hex[compressed[j]>>4]);uart_byte(hex[compressed[j]&15]);}text("\n");
        compressed[size-1]^=1;restored_size=sizeof(restored);
        if(uncompress_(restored,&restored_size,compressed,size)!=-3)fail("actual zlib checksum rejection");
        exhaust=calloc(1,sizeof(heap.bytes)-sizeof(Block)-16);if(!exhaust)fail("allocation exhaustion setup");size=sizeof(compressed);
        if(compress2_(compressed,&size,original,sizeof(original),6)!=-4)fail("actual zlib OOM rejection");free(exhaust);
        text("SS_ZLIB_ACTUAL_ROUNDTRIP_CHECKSUM_AND_OOM_PASS\n");exit(0);
    }
#endif
    if(elf_type==3){
        typedef struct ss_app ss_app;
        ss_app *(*create)(int)=(ss_app *(*)(int))exported("ss_app_create_apim");
        size_t (*snapshot)(const ss_app *,char *,size_t)=(size_t (*)(const ss_app *,char *,size_t))exported("ss_app_snapshot");
        void (*destroy)(ss_app *)=(void (*)(ss_app *))exported("ss_app_destroy");
        char buffer[16384],*argv[]={"SyncScan",0},*env[]={0};u32 aux[]={0,0};size_t used;ss_app *app;
        _init_libc(1,argv,env,aux,0);
        app=create(SS_LIVE_READ_ONLY);if(!app)fail("shared engine create");
        used=snapshot(app,buffer,sizeof(buffer));if(!used||used>=sizeof(buffer))fail("shared engine snapshot");
        if(write(1,buffer,used)!=(ptrdiff_t)used)fail("shared engine output");
        /* Call actual unchanged backend exports. This context has no trusted
         * Park, transport or physical qualification; success must be refused. */
        {
            int values[1]={1};
            int (*scenario)(ss_app *,int)=(int (*)(ss_app *,int))exported("ss_app_scenario");
            int (*environment)(ss_app *,int)=(int (*)(ss_app *,int))exported("ss_app_environment");
            int (*navigate)(ss_app *,int)=(int (*)(ss_app *,int))exported("ss_app_navigate");
            uint64_t (*prepare)(ss_app *,unsigned,const int *,size_t,int)=(uint64_t (*)(ss_app *,unsigned,const int *,size_t,int))exported("ss_app_prepare");
            int (*commit)(ss_app *,uint64_t,int)=(int (*)(ss_app *,uint64_t,int))exported("ss_app_commit");
            int (*service)(ss_app *,const char *,int)=(int (*)(ss_app *,const char *,int))exported("ss_app_start_service");
            int (*storage)(ss_app *,uint64_t,uint64_t)=(int (*)(ss_app *,uint64_t,uint64_t))exported("ss_app_storage_model");
            if(scenario(app,0)!=-1||environment(app,1)!=-1||navigate(app,1)!=-1||prepare(app,1,values,1,1)!=0||commit(app,123,1)!=-1||service(app,"virtual-indicator-check",1)!=-1||storage(app,134217728,67108864)!=-1)fail("shared backend guard");
            text("\nSS_COMPAT_SHARED_ENGINE_GUARDS_PASS checks=7\n");
        }
        destroy(app);text("\nSS_COMPAT_SHARED_ENGINE_EXECUTED\n");exit(0);
    }else{
        u32 *stack=(u32 *)SS_STACK_BASE;
        if(!loaded(entry,4,1))fail("entry bounds");
        memset(stack,0,256);stack[0]=1;stack[1]=SS_STACK_BASE+0x100;strcpy((char *)(SS_STACK_BASE+0x100),"SyncScan");
        stack[4]=3;stack[5]=0x100000+phoff;stack[6]=4;stack[7]=32;stack[8]=5;stack[9]=phnum;
        stack[10]=6;stack[11]=4096;stack[12]=9;stack[13]=entry;
        __asm__ volatile("dsb sy;isb":::"memory");enter(entry,(u32)stack,
#ifdef SS_COMPAT_MULTI
        (u32)module_finalizers
#else
        0
#endif
        );
    }
    return 1;
}

static void hex32(u32 value){int i;const char *digits="0123456789ABCDEF";for(i=7;i>=0;i--){char c[2]={digits[(value>>(i*4))&15],0};text(c);}}
void fault_report(u32 link,u32 saved){text("SS_COMPAT_EXCEPTION pc=");hex32(link-4);text(" instruction=");hex32(*(volatile u32 *)(link-4));text(" psr=");hex32(saved);{u32 status,address;__asm__ volatile("mrc p15,0,%0,c5,c0,0;mrc p15,0,%1,c6,c0,0":"=r"(status),"=r"(address));text(" dfsr=");hex32(status);text(" dfar=");hex32(address);}text("\n");finish(91);}
