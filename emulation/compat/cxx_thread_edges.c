/* Independently authored opaque ARM guard lifecycle controls. */
int __cxa_guard_acquire(unsigned *);void __cxa_guard_release(unsigned *);void __cxa_guard_abort(unsigned *);
int pthread_create(unsigned *,const void *,void *(*)(void *),void *);int pthread_join(unsigned,void **);int printf(const char *,...);
static unsigned guards[65];static const unsigned readonly_guard;
#ifdef SS_CXX_GUARD_WRONG_OWNER
static void *worker(void *arg){__cxa_guard_release(arg);return 0;}
#endif
int main(void){unsigned i;
#ifdef SS_CXX_GUARD_READONLY
 __cxa_guard_acquire((unsigned *)&readonly_guard);
#elif defined(SS_CXX_GUARD_MMIO)
 __cxa_guard_acquire((unsigned *)0x48020000);
#elif defined(SS_CXX_GUARD_CAPACITY)
 for(i=0;i<65;i++)if(__cxa_guard_acquire(guards+i)!=1)return 1;
#elif defined(SS_CXX_GUARD_WRONG_OWNER)
 unsigned thread;if(__cxa_guard_acquire(guards)!=1||pthread_create(&thread,0,worker,guards)||pthread_join(thread,0))return 2;
#else
 for(i=0;i<64;i++)if(__cxa_guard_acquire(guards+i)!=1)return 3;
 for(i=0;i<64;i++)__cxa_guard_abort(guards+i);
 for(i=0;i<64;i++){if(__cxa_guard_acquire(guards+i)!=1)return 4;__cxa_guard_release(guards+i);if(__cxa_guard_acquire(guards+i)!=0)return 5;}
 printf("SS_ARM_CXX_GUARD_ABORT_RETRY_AND_CAPACITY_REUSE_PASS\n");return 0;
#endif
 return 10;
}
