/* State is real and generation-bound; request delivery is deliberately absent. */
extern int pthread_setcancelstate(int,int *),pthread_create(unsigned *,const void *,void *(*)(void *),void *),pthread_join(unsigned,void **),sched_yield(void),puts(const char *);
extern void pthread_testcancel(void);
static volatile unsigned ready;static void *worker(void *unused){int old=-1;(void)unused;if(pthread_setcancelstate(1,&old)||old!=0)return (void *)1;ready++;sched_yield();pthread_testcancel();if(pthread_setcancelstate(0,&old)||old!=1)return (void *)2;return 0;}
int main(void){unsigned thread,i;void *result;int old=-1;
 if(pthread_setcancelstate(1,&old)||old!=0||pthread_setcancelstate(2,&old)!=22||old!=0||pthread_setcancelstate(0,(int *)0x60000000)!=14)return 1;
 for(i=0;i<12;i++){if(pthread_create(&thread,0,worker,0)||pthread_join(thread,&result)||result)return 2;}
 if(ready!=12||pthread_setcancelstate(0,&old)||old!=1)return 3;pthread_testcancel();
 puts("SS_ARM_CANCEL_CONTROL_REAL_STATE_ISOLATION_REUSE_REFUSAL_PASS_NO_REQUEST_API");return 0;
}
