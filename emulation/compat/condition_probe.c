/* Real cooperative condition waits, notification and mutex reacquisition.
 * Independent word objects are opaque addresses, not vendor layouts. */
int pthread_cond_init(void *,const void *);int pthread_cond_destroy(void *);int pthread_cond_wait(void *,void *);int pthread_cond_timedwait(void *,void *,const void *);int pthread_cond_signal(void *);int pthread_cond_broadcast(void *);
int pthread_condattr_init(void *);int pthread_condattr_destroy(void *);int pthread_condattr_setclock(void *,int);int pthread_condattr_getclock(const void *,int *);
int pthread_mutex_init(void *,const void *);int pthread_mutex_destroy(void *);int pthread_mutex_lock(void *);int pthread_mutex_trylock(void *);int pthread_mutex_unlock(void *);
int pthread_create(unsigned *,const void *,void *(*)(void *),void *);int pthread_join(unsigned,void **);int sched_yield(void);int printf(const char *,...);int clock_gettime(int,void *);
struct stamp {unsigned seconds;int nanos;};
static unsigned mutex,other,cond,attr,ready,finished,go,errors,token;
static const unsigned readonly;
static void *consumer(void *arg){unsigned i;(void)arg;for(i=1;i<=32;i++){
 if(pthread_mutex_lock(&mutex))return (void *)1;
 while(!token)if(pthread_cond_wait(&cond,&mutex))return (void *)2;
 if(token!=i||pthread_mutex_trylock(&mutex)!=16)return (void *)3;token=0;
 if(pthread_cond_signal(&cond)||pthread_mutex_unlock(&mutex))return (void *)4;sched_yield();
 }return (void *)73;}
static void *waiter(void *arg){(void)arg;if(pthread_mutex_lock(&mutex))return (void *)1;ready++;
 while(!go)if(pthread_cond_wait(&cond,&mutex))return (void *)2;
 if(pthread_mutex_trylock(&mutex)!=16)return (void *)3;finished++;if(pthread_mutex_unlock(&mutex))return (void *)4;return (void *)74;}
int main(void){unsigned thread[2],i;void *result;struct stamp now,deadline;int clockid;
#ifdef SS_COND_CAPACITY
 unsigned objects[33];for(i=0;i<32;i++)if(pthread_cond_init(objects+i,0))return 1;
 if(pthread_cond_init(objects+32,0)!=12)return 2;for(i=0;i<32;i++)if(pthread_cond_destroy(objects+i))return 3;
 if(pthread_cond_init(objects+32,0)||pthread_cond_destroy(objects+32))return 4;
 printf("SS_ARM_CONDITION_CAPACITY_REUSE_PASS\n");return 0;
#endif
 if(pthread_cond_wait(&cond,&mutex)!=22||pthread_cond_signal(&cond)!=22||pthread_cond_destroy(&cond)!=22)return 1;
 if(pthread_cond_init((void *)&readonly,0)!=14||pthread_cond_init((void *)0x48020000,0)!=14)return 2;
 if(pthread_cond_init(&cond,0)||pthread_cond_init(&cond,0)!=16||pthread_cond_signal(&cond)||pthread_cond_broadcast(&cond))return 3;
 if(pthread_mutex_init(&mutex,0)||pthread_mutex_init(&other,0)||pthread_cond_wait(&cond,&mutex)!=1)return 4;
 if(pthread_create(thread,0,consumer,0))return 5;
 for(i=1;i<=32;i++){if(pthread_mutex_lock(&mutex))return 6;while(token)if(pthread_cond_wait(&cond,&mutex))return 7;token=i;
  if(pthread_cond_signal(&cond)||pthread_mutex_unlock(&mutex))return 8;sched_yield();}
 if(pthread_join(thread[0],&result)||result!=(void *)73||token)return 9;
 printf("SS_ARM_CONDITION_PRODUCER_CONSUMER_32_ROUNDS_PASS\n");
 if(pthread_create(thread,0,waiter,0)||pthread_create(thread+1,0,waiter,0))return 10;
 while(ready!=2)sched_yield();if(pthread_mutex_lock(&mutex)||pthread_cond_destroy(&cond)!=16||pthread_mutex_destroy(&mutex)!=16)return 11;
 if(pthread_mutex_lock(&other)||pthread_cond_wait(&cond,&other)!=22||pthread_mutex_unlock(&other))return 12;
 if(pthread_cond_signal(&cond))return 13;go=1;for(i=0;i<4;i++)sched_yield();if(finished)return 14;
 if(pthread_mutex_unlock(&mutex))return 15;for(i=0;i<4;i++)sched_yield();if(finished!=1)return 16;
 if(pthread_mutex_lock(&mutex)||pthread_cond_broadcast(&cond)||pthread_mutex_unlock(&mutex))return 17;
 for(i=0;i<2;i++)if(pthread_join(thread[i],&result)||result!=(void *)74)return 18;
 if(finished!=2||pthread_cond_destroy(&cond))return 19;
 printf("SS_ARM_CONDITION_SIGNAL_ONE_BROADCAST_AND_REACQUIRE_PASS\n");
 if(pthread_condattr_init(&attr)||pthread_condattr_getclock(&attr,&clockid)||clockid!=0||pthread_condattr_setclock(&attr,99)!=22||pthread_condattr_setclock(&attr,1)!=48)return 20;
 if(pthread_cond_init(&cond,&attr)||pthread_mutex_lock(&mutex))return 21;deadline.seconds=0;deadline.nanos=0;
 if(pthread_cond_timedwait(&cond,&mutex,&deadline)!=48||pthread_mutex_trylock(&mutex)!=16||pthread_mutex_unlock(&mutex)||pthread_cond_destroy(&cond))return 22;
 if(pthread_condattr_setclock(&attr,2)||pthread_condattr_getclock(&attr,&clockid)||clockid!=2||pthread_cond_init(&cond,&attr)||pthread_condattr_destroy(&attr))return 23;
 if(pthread_mutex_lock(&mutex)||clock_gettime(2,&now))return 24;deadline=now;deadline.nanos+=2000000;if(deadline.nanos>=1000000000){deadline.nanos-=1000000000;deadline.seconds++;}
 if(pthread_cond_timedwait(&cond,&mutex,&deadline)!=260||pthread_mutex_trylock(&mutex)!=16||clock_gettime(2,&now))return 25;
 if(now.seconds<deadline.seconds||(now.seconds==deadline.seconds&&now.nanos<deadline.nanos))return 26;
 deadline.nanos=1000000000;if(pthread_cond_timedwait(&cond,&mutex,&deadline)!=22)return 27;
 if(pthread_mutex_unlock(&mutex)||pthread_cond_destroy(&cond)||pthread_mutex_destroy(&mutex)||pthread_mutex_destroy(&other))return 28;
 printf("SS_ARM_CONDITION_MONOTONIC_REAL_TIMEOUT_AND_REALTIME_REFUSAL_PASS\n");return 0;
}
