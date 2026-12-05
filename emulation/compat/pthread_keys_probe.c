/* Own linked caller of documented POSIX key operations imported by retained
 * QtCore. Main execution context only; no cross-thread/QNX qualification. */
#include <stddef.h>
#include <stdint.h>
typedef unsigned key_t;
extern int pthread_key_create(key_t *,void (*)(void *));extern int pthread_key_delete(key_t);extern int pthread_setspecific(key_t,const void *);extern void *pthread_getspecific(key_t);extern void pthread_exit(void *) __attribute__((noreturn));
extern int atexit(void (*)(void));extern void _exit(int) __attribute__((noreturn));extern int printf(const char *,...);extern int *__get_errno_ptr(void);
#define CHECK(x,n) do{if(!(x))return n;}while(0)
static key_t live;static unsigned callbacks,forbidden;static int tag;
static void forbidden_destructor(void *value){(void)value;forbidden++;}
static void repeated_destructor(void *value){if(value!=&tag||pthread_getspecific(live)!=NULL)_exit(41);callbacks++;if(pthread_setspecific(live,&tag))_exit(42);}
static void final_check(void){if(callbacks!=4||forbidden||pthread_getspecific(live)!=&tag)_exit(43);printf("SS_POSIX_KEYS_ACTUAL_DESTRUCTOR_LIMIT_PASS iterations=%u\n",callbacks);}
static void normal_exit_check(void){if(forbidden)_exit(44);printf("SS_POSIX_KEYS_PROCESS_EXIT_NO_THREAD_DESTRUCTOR_PASS\n");}
#ifdef SS_KEYS_CREATE_UNSUPPORTED
extern int pthread_create(unsigned *,const void *,void *(*)(void *),void *);static void *worker(void *p){return p;}
#endif
int main(void){
#ifdef SS_KEYS_CREATE_UNSUPPORTED
 unsigned thread;return pthread_create(&thread,NULL,worker,NULL);
#elif defined(SS_KEYS_NORMAL_EXIT)
 CHECK(pthread_key_create(&live,forbidden_destructor)==0&&pthread_setspecific(live,&tag)==0&&atexit(normal_exit_check)==0,1);return 0;
#else
 key_t keys[128],extra=0xdead,old;unsigned i;int *error=__get_errno_ptr();*error=0x5a;
 for(i=0;i<128;i++){CHECK(pthread_key_create(keys+i,forbidden_destructor)==0,2);CHECK(pthread_getspecific(keys[i])==NULL&&pthread_setspecific(keys[i],(void *)(uintptr_t)(i+1))==0&&pthread_getspecific(keys[i])==(void *)(uintptr_t)(i+1),3);}
 CHECK(pthread_key_create(&extra,NULL)==11&&extra==0xdead&&*error==0x5a,4);old=keys[0];CHECK(pthread_key_delete(old)==0&&forbidden==0&&pthread_key_delete(old)==22&&pthread_setspecific(old,&tag)==22&&pthread_getspecific(old)==NULL,5);
 CHECK(pthread_key_create(keys,NULL)==0&&keys[0]!=old&&pthread_getspecific(keys[0])==NULL,6);
 for(i=1;i<128;i++)CHECK(pthread_getspecific(keys[i])==(void *)(uintptr_t)(i+1),7);
 for(i=0;i<128;i++)CHECK(pthread_key_delete(keys[i])==0,8);CHECK(forbidden==0&&*error==0x5a,9);
 CHECK(pthread_key_create(&live,repeated_destructor)==0&&pthread_setspecific(live,&tag)==0&&atexit(final_check)==0,10);
 printf("SS_POSIX_KEYS_CAPACITY_STALE_DELETE_VALUE_PASS\n");pthread_exit(NULL);
#endif
}
