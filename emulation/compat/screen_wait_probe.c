/* Real architectural deadline and cooperative progress while Screen waits. */
#include "services.h"
typedef __UINT64_TYPE__ uint64_t;
int pthread_create(unsigned *,const void *,void *(*)(void *),void *);int pthread_join(unsigned,void **);int sched_yield(void);int printf(const char *,...);int *__get_errno_ptr(void);
static screen_context_t context;static screen_event_t event;static volatile unsigned started,done,heartbeat;static uint64_t elapsed;
static void *worker(void *arg){struct ss_timespec before,after;int type;(void)arg;if(clock_gettime(2,&before))return (void *)1;started=1;
 if(screen_get_event(context,event,2000000)||screen_get_event_property_iv(event,SCREEN_PROPERTY_TYPE,&type)||type!=SCREEN_EVENT_NONE)return (void *)2;
 if(clock_gettime(2,&after))return (void *)3;elapsed=((uint64_t)after.tv_sec-before.tv_sec)*1000000000u+after.tv_nsec-before.tv_nsec;done=1;return 0;
}
int main(void){unsigned thread,refusals=0;void *result;int type;
 if(screen_create_context(&context,0)||screen_create_event(&event))return 1;
 if(pthread_create(&thread,0,worker,0))return 2;while(!started)sched_yield();
 while(!done){if(screen_destroy_event(event)!=-1||*__get_errno_ptr()!=16||screen_destroy_context(context)!=-1||*__get_errno_ptr()!=16||screen_get_event(context,event,0)!=-1||*__get_errno_ptr()!=16){printf("SS_SCREEN_WAIT_FIRST_REFUSAL_OR_MISSING:%d\n",*__get_errno_ptr());return 42;}
  refusals++;heartbeat++;sched_yield();}
 if(pthread_join(thread,&result)||result||!refusals||!heartbeat||elapsed<2000000)return 3;
 if(screen_get_event(context,event,0)||screen_get_event_property_iv(event,SCREEN_PROPERTY_TYPE,&type)||type!=SCREEN_EVENT_NONE)return 4;
 if(screen_get_event(context,event,1000000001ULL)!=-1||*__get_errno_ptr()!=48||screen_get_event(0,event,1)!=-1||*__get_errno_ptr()!=22)return 5;
 if(screen_destroy_event(event)||screen_destroy_context(context))return 6;
 printf("SS_ARM_SCREEN_ACTUAL_TIMED_WAIT_COOPERATIVE_PROGRESS_LIFETIME_PASS:%u\n",heartbeat);return 0;
}
