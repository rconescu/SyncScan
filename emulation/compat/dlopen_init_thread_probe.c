/* Real concurrent opening of an otherwise-unused reviewed ELF dependency group. */
void *dlopen(const char *,int);void *dlsym(void *,const char *);int dlclose(void *);char *dlerror(void);
int pthread_create(unsigned *,const void *,void *(*)(void *),void *);int pthread_join(unsigned,void **);int sched_yield(void);int printf(const char *,...);
static void *worker(void *argument){void *h=dlopen("libssmiddle.so.1",2);int (*value)(void),(*count)(void);(void)argument;
 if(!h){printf("SS_CONCURRENT_INIT_OPEN_FAILED:%s\n",dlerror());return (void *)1;}
 value=(int (*)(void))dlsym(h,"ss_middle_get");count=(int (*)(void))dlsym(h,"ss_middle_initializations");sched_yield();
 if(!value||!count||value()!=12||count()!=1||dlclose(h))return (void *)2;return 0;}
int main(void){unsigned threads[2];void *a,*b;if(pthread_create(threads,0,worker,0)||pthread_create(threads+1,0,worker,0)||pthread_join(threads[0],&a)||pthread_join(threads[1],&b))return 1;
 if(a||b){printf("SS_CONCURRENT_INIT_WRONG_RESULTS:%u:%u\n",(unsigned)a,(unsigned)b);return 42;}
 printf("SS_ARM_CONCURRENT_DLOPEN_REAL_CONSTRUCTORS_ONCE_AND_CALLS_PASS\n");return 0;}
