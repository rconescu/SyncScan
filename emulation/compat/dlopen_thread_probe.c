/* Real resident ELF code lookup and distinct pending loader errors per context. */
void *dlopen(const char *,int);void *dlsym(void *,const char *);int dlclose(void *);char *dlerror(void);
int pthread_create(unsigned *,const void *,void *(*)(void *),void *);int pthread_join(unsigned,void **);int sched_yield(void);int strcmp(const char *,const char *);int printf(const char *,...);
static unsigned stage;static void *shared;
static void *worker(void *arg){unsigned id=(unsigned)arg,error=0;const char *message;int (*value)(void);void *h;
 if(dlerror())error=1;
 if(id==1){if(dlopen("missing.so.1",2))return (void *)2;stage=1;while(stage!=2)sched_yield();message=dlerror();
  stage=3;if(!message||strcmp(message,"Library is not already loaded"))error=3;
 }else{while(stage!=1)sched_yield();if(dlsym(shared,"missing_symbol"))return (void *)4;stage=2;while(stage!=3)sched_yield();message=dlerror();
  if(!message||strcmp(message,"Symbol is unavailable in this library scope"))error=5;
 }
 if(error)return (void *)error;
 if(dlerror())return (void *)6;
 for(unsigned i=0;i<16;i++){h=dlopen("libssmiddle.so.1",2);if(!h)return (void *)7;sched_yield();value=(int (*)(void))dlsym(h,"ss_middle_get");if(!value||value()!=12)return (void *)8;sched_yield();if(dlclose(h))return (void *)9;}
 /* Deliberately leave one error pending, then exit. A reused context must not
  * inherit it. No host dynamic loader or new file loading is involved. */
 dlsym(shared,"unconsumed_error");return 0;
}
static void *reused(void *arg){(void)arg;return dlerror()?(void *)1:0;}
int main(void){unsigned threads[2];void *a,*b;shared=dlopen("libssmiddle.so.1",2);if(!shared||pthread_create(threads,0,worker,(void *)1)||pthread_create(threads+1,0,worker,(void *)2))return 1;
 if(pthread_join(threads[0],&a)||pthread_join(threads[1],&b))return 2;
 if(a||b){printf("SS_ARM_CONCURRENT_DLERROR_WRONG_RESULTS:%u:%u\n",(unsigned)a,(unsigned)b);return 42;}
 if(pthread_create(threads,0,reused,0)||pthread_join(threads[0],&a)||a||dlerror()||dlclose(shared)||dlclose(shared)!=-1||!dlerror()||dlerror())return 4;
 printf("SS_ARM_RESIDENT_DSO_THREADS_REAL_CODE_ERROR_ISOLATION_REUSE_PASS\n");return 0;
}
