/* Real counter-based waits must allow another cooperative context to progress. */
#include "services.h"
typedef __UINT64_TYPE__ uint64_t;
int pthread_create(unsigned *,const void *,void *(*)(void *),void *);int pthread_join(unsigned,void **);int sched_yield(void);int printf(const char *,...);int *__get_errno_ptr(void);
static volatile unsigned stage,done,heartbeat[2];static uint64_t elapsed;
static void *worker(void *argument){struct ss_timespec before,after,request={0,2000000},remaining={77,88};(void)argument;
 if(clock_gettime(2,&before))return (void *)1;stage=1;if(delay(2))return (void *)2;stage=2;
 if(nanosleep(&request,&remaining)||remaining.tv_sec||remaining.tv_nsec||clock_gettime(2,&after))return (void *)3;
 elapsed=((uint64_t)after.tv_sec-before.tv_sec)*1000000000u+after.tv_nsec-before.tv_nsec;
 if(delay(1001)!=1001||*__get_errno_ptr()!=22)return (void *)4;request.tv_nsec=-1;if(nanosleep(&request,0)!=-1||*__get_errno_ptr()!=22)return (void *)5;
 request.tv_sec=2;request.tv_nsec=0;if(nanosleep(&request,0)!=-1||*__get_errno_ptr()!=48)return (void *)6;done=1;return 0;
}
int main(void){unsigned id;void *result;*__get_errno_ptr()=1234;if(pthread_create(&id,0,worker,0))return 1;
 for(unsigned n=0;!done&&n<100000;n++){if(stage==1)heartbeat[0]++;if(stage==2)heartbeat[1]++;sched_yield();}
 if(pthread_join(id,&result)||result||!done||*__get_errno_ptr()!=1234)return 2;
 printf("SS_ARM_SLEEP_OBSERVED_ELAPSED_NS:%llu\n",(unsigned long long)elapsed);
 if(!heartbeat[0]||!heartbeat[1]){printf("SS_ARM_SLEEP_STARVED_PEER:%u:%u\n",heartbeat[0],heartbeat[1]);return 42;}
 if(elapsed<4000000)return 3;
 printf("SS_ARM_REAL_SLEEP_DELAY_PEER_PROGRESS_ERRNO_AND_LIMITS_PASS:%u:%u\n",heartbeat[0],heartbeat[1]);return 0;
}
