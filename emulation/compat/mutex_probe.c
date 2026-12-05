/* Opaque owned test storage, NOT a declaration of QNX pthread_mutex_t layout.
 * All operations use public pointer APIs in the cooperative reference runtime. */
extern int pthread_mutex_init(void *,const void *),pthread_mutex_destroy(void *),pthread_mutex_lock(void *),pthread_mutex_trylock(void *),pthread_mutex_unlock(void *);
extern int pthread_create(unsigned *,const void *,void *(*)(void *),void *),pthread_join(unsigned,void **),sched_yield(void);extern int *__get_errno_ptr(void),printf(const char *,...);
struct opaque_mutex {unsigned words[8];};
static struct opaque_mutex mutex;
static volatile unsigned counter,failed;
static void *worker(void *argument){(void)argument;for(unsigned i=0;i<32;i++){
 unsigned previous;if(pthread_mutex_lock(&mutex)){failed=1;return (void *)1;}previous=counter;sched_yield();if(counter!=previous)failed=2;counter=previous+1;if(pthread_mutex_unlock(&mutex))failed=3;sched_yield();
 }return 0;}
int main(void){int *error=__get_errno_ptr();*error=77;
#ifdef SS_MUTEX_CAPACITY
 struct opaque_mutex objects[65];for(unsigned i=0;i<64;i++)if(pthread_mutex_init(objects+i,0))return 1;
 if(pthread_mutex_init(objects+64,0)!=12)return 2;for(unsigned i=0;i<64;i++)if(pthread_mutex_destroy(objects+i))return 3;
 if(pthread_mutex_init(objects+64,0)||pthread_mutex_destroy(objects+64))return 4;printf("SS_COOPERATIVE_MUTEX_CAPACITY_REUSE_PASS\n");return 0;
#else
 unsigned threads[2];struct opaque_mutex unsupported;static const struct opaque_mutex readonly;int attr=0;
 if(pthread_mutex_init(&unsupported,&attr)!=48||pthread_mutex_lock(&unsupported)!=22||pthread_mutex_init(0,0)!=14)return 5;
 if(pthread_mutex_init((void *)&readonly,0)!=14||pthread_mutex_init((void *)0x48020000,0)!=14)return 12;
 if(pthread_mutex_init(&mutex,0)||pthread_mutex_init(&mutex,0)!=16||pthread_mutex_lock(&mutex))return 6;
 if(pthread_create(threads,0,worker,0)||pthread_create(threads+1,0,worker,0))return 7;
 sched_yield();if(counter||pthread_mutex_trylock(&mutex)!=16||pthread_mutex_destroy(&mutex)!=16||pthread_mutex_unlock(&mutex))return 8;
 if(pthread_join(threads[0],0)||pthread_join(threads[1],0)||counter!=64||failed)return 9;
 if(pthread_mutex_unlock(&mutex)!=1||pthread_mutex_destroy(&mutex)||pthread_mutex_lock(&mutex)!=22||pthread_mutex_destroy(&mutex)!=22)return 10;
 if(pthread_mutex_init(&mutex,0)||pthread_mutex_trylock(&mutex)||pthread_mutex_unlock(&mutex)||pthread_mutex_destroy(&mutex)||*error!=77)return 11;
 printf("SS_REAL_ARM_MUTEX_CONTENTION_EXCLUSION_LIFETIME_REFUSALS_PASS\n");return 0;
#endif
}
