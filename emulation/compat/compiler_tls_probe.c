/* Own compiler-generated TLS caller. GNU emutls in the one actual execution
 * context, not proprietary QNX __tls or a claim of cross-thread isolation. */
#include <stddef.h>
#include <stdint.h>
extern int printf(const char *,...);
extern int atexit(void (*)(void));
extern void _exit(int) __attribute__((noreturn));
extern int ss_tls_other(void);
#define CHECK(x,n) do{if(!(x))return n;}while(0)
#ifdef SS_TLS_OOM
static __thread volatile unsigned char oversized[9*1024*1024];
static void forbidden_exit(void){printf("SS_TLS_UNEXPECTED_ATEXIT\n");}
int main(void){if(atexit(forbidden_exit))return 1;printf("SS_TLS_OOM_ATTEMPT\n");oversized[0]=7;return 2;}
#else
struct sample {unsigned number;char bytes[17];};
__thread volatile unsigned initialized=0x12345678;
static __thread volatile unsigned zero;
static __thread volatile struct sample aligned __attribute__((aligned(128)))={73,"compiler template"};
static unsigned constructed;
static void constructor(void) __attribute__((constructor));
static void constructor(void){if(initialized==0x12345678&&zero==0){zero=19;constructed=1;}}
int main(void){unsigned i;volatile unsigned *address=&initialized;
 CHECK(constructed&&zero==19&&initialized==0x12345678,1);
 CHECK(((uintptr_t)&aligned&127)==0&&aligned.number==73,2);
 for(i=0;i<17;i++)CHECK(aligned.bytes[i]=="compiler template"[i],3);
 CHECK(ss_tls_other()==0&&initialized==0x12345679&& &initialized==address,4);
 aligned.number=97;zero=43;
 CHECK(aligned.number==97&&zero==43&&ss_tls_other()==0&&initialized==0x1234567a,5);
 printf("SS_GNU_COMPILER_TLS_INITIALIZED_ZERO_ALIGNED_CONSTRUCTOR_CROSS_TU_PASS\n");return 0;
}
#endif
