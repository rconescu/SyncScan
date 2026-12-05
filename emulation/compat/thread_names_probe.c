extern int pthread_setname_np(unsigned,const char *),pthread_getname_np(unsigned,char *,int),pthread_create(unsigned *,const void *,void *(*)(void *),void *),pthread_join(unsigned,void **),strcmp(const char *,const char *),puts(const char *);
extern unsigned pthread_self(void);
static void *worker(void *arg){char out[64];(void)arg;if(pthread_getname_np(0,out,sizeof(out))||*out||pthread_setname_np(pthread_self(),"worker")||pthread_getname_np(0,out,sizeof(out))||strcmp(out,"worker"))return (void *)1;return 0;}
int main(void){char out[64],large[65];unsigned id,i;void *r;
 if(pthread_getname_np(0,out,64)||*out||pthread_setname_np(0,"root")||pthread_getname_np(pthread_self(),out,64)||strcmp(out,"root"))return 1;
 for(i=0;i<12;i++)if(pthread_create(&id,0,worker,0)||pthread_join(id,&r)||r)return 2;
 if(pthread_getname_np(0,out,64)||strcmp(out,"root")||pthread_getname_np(0,out,4)!=22||pthread_setname_np(99,"other")!=1||pthread_getname_np(99,out,64)!=1||pthread_setname_np(0,(void *)0x60000000)!=14||pthread_getname_np(0,(void *)0x60000000,64)!=14)return 3;
 for(i=0;i<64;i++)large[i]='x';large[64]=0;if(pthread_setname_np(0,large)!=7||pthread_getname_np(0,out,64)||strcmp(out,"root"))return 4;
 if(pthread_setname_np(0,0)||pthread_getname_np(0,out,64)||*out)return 5;
 puts("SS_ARM_THREAD_NAMES_REAL_STATE_GENERATION_CLEAR_BOUNDS_AUTHORITY_PASS");return 0;
}
