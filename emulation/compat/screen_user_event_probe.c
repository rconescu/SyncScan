/* Real self-user-event snapshots, bounded queue, peer wake and refusals. */
#include "services.h"
extern int puts(const char *),pthread_create(unsigned *,const void *,void *(*)(void *),void *),pthread_join(unsigned,void **),sched_yield(void);
static screen_context_t context;static screen_event_t receiver;static volatile int started,done;
static void *worker(void *unused){int type;(void)unused;started=1;if(screen_get_event(context,receiver,~(__UINT64_TYPE__)0)||screen_get_event_property_iv(receiver,SCREEN_PROPERTY_TYPE,&type)||type!=SCREEN_EVENT_USER)return (void *)1;done=1;return 0;}
int main(void){screen_event_t sender,stale;screen_context_t other;int type=SCREEN_EVENT_USER,none=SCREEN_EVENT_NONE,i;unsigned thread;void *result;
 if(getpid()!=1||screen_create_context(&context,0)||screen_create_context(&other,0)||screen_create_event(&sender)||screen_create_event(&receiver))return 1;
 if(screen_send_event(context,sender,getpid())!=-1||*__get_errno_ptr()!=48)return 2;
 if(screen_set_event_property_iv(sender,SCREEN_PROPERTY_TYPE,&type)||screen_send_event(context,sender,getpid())||screen_set_event_property_iv(sender,SCREEN_PROPERTY_TYPE,&none)||screen_destroy_event(sender))return 3;
 if(screen_get_event(other,receiver,0)||screen_get_event_property_iv(receiver,SCREEN_PROPERTY_TYPE,&type)||type!=SCREEN_EVENT_NONE||screen_get_event(context,receiver,0)||screen_get_event_property_iv(receiver,SCREEN_PROPERTY_TYPE,&type)||type!=SCREEN_EVENT_USER)return 4;
 if(screen_create_event(&sender)||screen_set_event_property_iv(sender,SCREEN_PROPERTY_TYPE,&type))return 5;
 for(i=0;i<63;i++)if(screen_send_event(context,sender,getpid()))return 6;
 if(screen_send_event(context,sender,getpid())!=-1||*__get_errno_ptr()!=11)return 7;
 for(i=0;i<63;i++)if(screen_get_event(context,receiver,0)||screen_get_event_property_iv(receiver,SCREEN_PROPERTY_TYPE,&type)||type!=SCREEN_EVENT_USER)return 8;
 if(screen_get_event(context,receiver,0)||screen_get_event_property_iv(receiver,SCREEN_PROPERTY_TYPE,&type)||type!=SCREEN_EVENT_NONE)return 9;
 if(pthread_create(&thread,0,worker,0))return 10;while(!started)sched_yield();
 type=SCREEN_EVENT_USER;
 if(screen_set_event_property_iv(receiver,SCREEN_PROPERTY_TYPE,&type)!=-1||*__get_errno_ptr()!=16||screen_send_event(context,receiver,getpid())!=-1||*__get_errno_ptr()!=16)return 11;
 if(screen_send_event(context,sender,getpid()+1)!=-1||*__get_errno_ptr()!=3||screen_set_event_property_iv(sender,SCREEN_PROPERTY_TYPE,(void *)0x60000000)!=-1||*__get_errno_ptr()!=14||screen_set_event_property_iv(sender,999,&type)!=-1||*__get_errno_ptr()!=48)return 12;
 type=SCREEN_EVENT_POINTER;if(screen_set_event_property_iv(sender,SCREEN_PROPERTY_TYPE,&type)!=-1||*__get_errno_ptr()!=48)return 13;
 if(screen_send_event(context,sender,getpid())||pthread_join(thread,&result)||result||!done)return 14;
 stale=sender;if(screen_destroy_event(sender)||screen_set_event_property_iv(stale,SCREEN_PROPERTY_TYPE,&type)!=-1||*__get_errno_ptr()!=22||screen_send_event(context,stale,getpid())!=-1||*__get_errno_ptr()!=22)return 15;
 if(screen_destroy_event(receiver)||screen_destroy_context(context)||screen_destroy_context(other))return 16;
 puts("SS_ARM_SCREEN_REAL_SELF_USER_EVENT_SNAPSHOT_FIFO_WAKE_LIFETIME_REFUSALS_PASS");return 0;
}
