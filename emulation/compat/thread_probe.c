/* Actual owned ARM contexts, stacks and per-context values. Cooperative
 * reference subset only; no QNX scheduler, native TCB or preemption claim. */
#include <stddef.h>
#include <stdint.h>
extern int pthread_create(unsigned *,const void *,void *(*)(void *),void *);extern int pthread_join(unsigned,void **);extern int pthread_detach(unsigned);extern unsigned pthread_self(void);extern int sched_yield(void);
extern int pthread_key_create(unsigned *,void (*)(void *));extern int pthread_key_delete(unsigned);extern int pthread_setspecific(unsigned,const void *);extern void *pthread_getspecific(unsigned);
extern int *__get_errno_ptr(void);extern int printf(const char *,...);extern void *malloc(size_t);extern void free(void *);extern void _exit(int) __attribute__((noreturn));
static unsigned key,ids[2],destructors,completed;
static void destructor(void *value){if(!value||pthread_getspecific(key)!=NULL)_exit(51);destructors++;}
static void *worker(void *value){unsigned n=(unsigned)(uintptr_t)value;register double saved __asm__("d8")=20.5+(double)n;unsigned before,control;
 if(pthread_self()!=ids[n-1])_exit(52);*__get_errno_ptr()=100+(int)n;if(pthread_setspecific(key,value))_exit(53);
 __asm__ volatile("vmrs %0,fpscr":"=r"(before));control=n==1?0x800000:0xc00000;before=(before&~0xc00000u)|control;__asm__ volatile("vmsr fpscr,%0"::"r"(before));
 for(unsigned i=0;i<32;i++){unsigned after;__asm__ volatile("":"+w"(saved)::"memory");sched_yield();__asm__ volatile("":"+w"(saved)::"memory");__asm__ volatile("vmrs %0,fpscr":"=r"(after));
  if(saved!=20.5+(double)n||(after&0xc00000)!=control||*__get_errno_ptr()!=100+(int)n||pthread_getspecific(key)!=value)_exit(54);
 }
 return (void *)(uintptr_t)(n+7);
}
static void *simple(void *value){completed++;return value;}
#ifdef SS_THREADS_UNSUPPORTED
extern int ThreadCtl(int,void *);
#endif
int main(void){unsigned self=pthread_self();int *error=__get_errno_ptr();*error=77;
#ifdef SS_THREADS_UNSUPPORTED
 return ThreadCtl(0,NULL);
#elif defined(SS_THREADS_CAPACITY)
 unsigned threads[7],extra=0xdead;void *value;
 for(unsigned i=0;i<7;i++)if(pthread_create(threads+i,NULL,simple,(void *)(uintptr_t)(i+1)))return 1;
 if(pthread_create(&extra,NULL,simple,NULL)!=11||extra!=0xdead||completed)return 2;
 for(unsigned i=0;i<7;i++)if(pthread_join(threads[i],&value)||value!=(void *)(uintptr_t)(i+1)||pthread_join(threads[i],NULL)!=3)return 3;
 extra=0;if(pthread_create(&extra,NULL,simple,(void *)99)||extra==threads[0]||pthread_join(extra,&value)||value!=(void *)99||completed!=8)return 4;
 printf("SS_REAL_ARM_THREAD_CAPACITY_STALE_REUSE_PASS\n");return 0;
#elif defined(SS_THREADS_DETACH)
 unsigned thread,untouched=0xdead;int attr=0;
 if(pthread_create(&untouched,&attr,simple,NULL)!=48||untouched!=0xdead)return 5;
 if(pthread_create(&thread,NULL,simple,NULL)||pthread_detach(thread)||pthread_join(thread,NULL)!=22)return 6;
 sched_yield();if(completed!=1||pthread_join(thread,NULL)!=3||pthread_join(self,NULL)!=45||*error!=77)return 7;
 printf("SS_REAL_ARM_THREAD_DETACH_ATTRIBUTE_REFUSAL_SELF_JOIN_PASS\n");return 0;
#else
 register double saved __asm__("d8")=10.25;unsigned fpscr;void *value,*memory;
 __asm__ volatile("vmrs %0,fpscr":"=r"(fpscr));fpscr=(fpscr&~0xc00000u)|0x400000;__asm__ volatile("vmsr fpscr,%0"::"r"(fpscr));
 if(pthread_key_create(&key,destructor)||pthread_setspecific(key,(void *)99)||pthread_create(ids,NULL,worker,(void *)1)||pthread_create(ids+1,NULL,worker,(void *)2))return 8;
 __asm__ volatile("":"+w"(saved)::"memory");
 if(pthread_join(ids[0],&value)||value!=(void *)8||pthread_join(ids[1],&value)||value!=(void *)9)return 9;
 __asm__ volatile("":"+w"(saved)::"memory");__asm__ volatile("vmrs %0,fpscr":"=r"(fpscr));
 if(saved!=10.25||(fpscr&0xc00000)!=0x400000||pthread_self()!=self||*error!=77||pthread_getspecific(key)!=(void *)99||destructors!=2||pthread_key_delete(key))return 10;
 memory=malloc(8*1024*1024-4096);if(!memory)return 11;free(memory);
 printf("SS_REAL_ARM_STACKS_VFP_FPSCR_KEYS_ERRNO_JOIN_AND_RECLAIM_PASS\n");return 0;
#endif
}
