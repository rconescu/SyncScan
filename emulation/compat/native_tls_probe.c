/* Independently authored test of observed32-bit __tls cleanup slot48 and the
 * documented per-thread errno pointer, not a complete QNX storage header. */
extern unsigned * __tls(void);
extern int *__get_errno_ptr(void),puts(const char *),sched_yield(void);
extern unsigned pthread_self(void);
extern int pthread_create(unsigned *,const void *,void *(*)(void *),void *),pthread_join(unsigned,void **);
static unsigned *main_tls,*worker_tls[2];static unsigned ready;
static void *worker(void *arg){unsigned n=(unsigned)arg,i,frame[2],nested[2];unsigned *tls=__tls();
 if(tls==main_tls||tls[12]||*(int **)(tls+2)!=__get_errno_ptr()||*__get_errno_ptr())return (void *)1;
 worker_tls[n]=tls;frame[0]=tls[12];frame[1]=n+17;tls[12]=(unsigned)frame;*__get_errno_ptr()=(int)n+31;ready|=1u<<n;
 while(ready!=3)sched_yield();
 for(i=0;i<40;i++){nested[0]=tls[12];nested[1]=n+91;tls[12]=(unsigned)nested;sched_yield();
  if(__tls()!=tls||tls[12]!=(unsigned)nested||nested[0]!=(unsigned)frame||*__get_errno_ptr()!=(int)n+31)return (void *)2;
  tls[12]=nested[0];sched_yield();if(tls[12]!=(unsigned)frame)return (void *)3;}
 tls[12]=frame[0];return 0;
}
static void *reuse(void *arg){unsigned *tls=__tls();(void)arg;if(tls[12]||*__get_errno_ptr()||*(int **)(tls+2)!=__get_errno_ptr())return (void *)1;return 0;}
int main(void){unsigned a,b,i,frame[2];void *r;main_tls=__tls();if(!main_tls||main_tls[12]||*(int **)(main_tls+2)!=__get_errno_ptr())return 1;
 frame[0]=0;frame[1]=0x5544;main_tls[12]=(unsigned)frame;*__get_errno_ptr()=70;
 if(pthread_create(&a,0,worker,0)||pthread_create(&b,0,worker,(void *)1)||pthread_join(a,&r)||r||pthread_join(b,&r)||r)return 2;
 if(main_tls[12]!=(unsigned)frame||*__get_errno_ptr()!=70||worker_tls[0]==worker_tls[1])return 3;
 for(i=0;i<24;i++)if(pthread_create(&a,0,reuse,0)||pthread_join(a,&r)||r)return 4;
 main_tls[12]=0;puts("SS_ARM_TLS_REAL_CONTEXT_ERRNO_CLEANUP_CHAINS_AND_REUSE_PASS");return 0;
}
