/* Independent zero-initialized 32-bit once profile; not a QNX structure claim. */
int pthread_once(unsigned *,void (*)(void));int pthread_create(unsigned *,const void *,void *(*)(void *),void *);int pthread_join(unsigned,void **);int sched_yield(void);void pthread_exit(void *) __attribute__((noreturn));int printf(const char *,...);
static unsigned control,other,calls,ready,nested_calls;static const unsigned readonly;
static void nested(void){nested_calls++;sched_yield();}
static void initializer(void){calls++;
#ifdef SS_ONCE_RECURSIVE
 pthread_once(&control,initializer);
#elif defined(SS_ONCE_ABANDONED)
 pthread_exit((void *)7);
#else
 sched_yield();if(pthread_once(&other,nested))return;sched_yield();ready=83;
#endif
}
static void *worker(void *arg){(void)arg;for(unsigned i=0;i<4;i++){if(pthread_once(&control,initializer)||ready!=83||nested_calls!=1)return 0;sched_yield();}return (void *)83;}
int main(void){unsigned ids[2];void *r;
#ifdef SS_ONCE_BAD_STATE
 control=73;if(pthread_once(&control,initializer)!=22||calls)return 3;
 printf("SS_ARM_ONCE_INVALID_STATE_REFUSED_PASS\n");return 0;
#endif
 if(pthread_once(0,initializer)!=14||pthread_once((unsigned *)&readonly,initializer)!=14||pthread_once((unsigned *)0x48020000,initializer)!=14||pthread_once(&control,0)!=22)return 1;
 if(pthread_create(ids,0,worker,0)||pthread_create(ids+1,0,worker,0))return 2;
 for(unsigned i=0;i<2;i++)if(pthread_join(ids[i],&r)||r!=(void *)83)return 3;
 if(calls!=1||nested_calls!=1||pthread_once(&control,initializer)||calls!=1)return 4;
 printf("SS_ARM_ONCE_TWO_CONTEXTS_ONE_REAL_INITIALIZER_AND_NESTED_INIT_PASS\n");return 0;
}
