/* Owned compiler-generated ARM ELF TLS, not GNU emutls or a QNX TCB. */
extern int puts(const char *),sched_yield(void),pthread_create(unsigned *,const void *,void *(*)(void *),void *),pthread_join(unsigned,void **);
__thread unsigned initialized=41;
__thread unsigned zeroed;
__thread unsigned aligned[8] __attribute__((aligned(32)))={7,8};
static unsigned constructor_ok,ready,first_address[2];
__attribute__((constructor))static void construct(void){if(initialized==41&&!zeroed&&aligned[0]==7&&aligned[1]==8&&!((unsigned)aligned&31)){constructor_ok=1;initialized=91;}}
static void *worker(void *arg){unsigned n=(unsigned)arg,i;
 if(initialized!=41||zeroed||aligned[0]!=7||aligned[1]!=8||((unsigned)aligned&31))return (void *)1;
 first_address[n]=(unsigned)&initialized;initialized=100+n;zeroed=200+n;aligned[0]=300+n;ready|=1u<<n;
 while(ready!=3)sched_yield();
 for(i=0;i<50;i++){sched_yield();if(initialized!=100+n||zeroed!=200+n||aligned[0]!=300+n)return (void *)2;}
 return 0;
}
static void *fresh(void *arg){(void)arg;if(initialized!=41||zeroed||aligned[0]!=7||((unsigned)aligned&31))return (void *)1;return 0;}
int main(void){unsigned a,b,i;void *r;
 if(!constructor_ok||initialized!=91||zeroed)return 1;
 if(pthread_create(&a,0,worker,0)||pthread_create(&b,0,worker,(void *)1)||pthread_join(a,&r)||r||pthread_join(b,&r)||r)return 2;
 if(first_address[0]==first_address[1]||first_address[0]==(unsigned)&initialized||initialized!=91||zeroed)return 3;
 for(i=0;i<32;i++)if(pthread_create(&a,0,fresh,0)||pthread_join(a,&r)||r)return 4;
 puts("SS_ARM_COMPILER_NATIVE_ELF_TLS_INITIALIZED_ZERO_ALIGNED_CONSTRUCTOR_THREADS_REUSE_PASS");return 0;
}
