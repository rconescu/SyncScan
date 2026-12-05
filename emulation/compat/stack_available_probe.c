/* Actual remaining ARM stack under root, live worker allocations and reuse. */
#include <stddef.h>
extern size_t __stackavail(void);
extern int pthread_attr_init(void *),pthread_attr_destroy(void *),pthread_attr_setstacksize(void *,size_t);
extern int pthread_create(unsigned *,const void *,void *(*)(void *),void *),pthread_join(unsigned,void **),sched_yield(void),puts(const char *);
static size_t child_measured;
static unsigned worker_count;
static size_t consume(void) __attribute__((noinline));
static size_t consume(void){volatile unsigned char storage[8192];size_t remaining;unsigned i;
 for(i=0;i<sizeof(storage);i++)storage[i]=(unsigned char)i;
 __asm__ volatile(""::"r"(storage):"memory");remaining=__stackavail();
 if(storage[0]!=0||storage[8191]!=255)return 0;return remaining;
}
static void *worker(void *expected){size_t bytes=(size_t)expected,before=__stackavail(),during;
 if(before>bytes-16||before<bytes-1024)return (void *)1;during=consume();
 if(!during||before-during<8192||before-during>8400)return (void *)2;
 child_measured=before;worker_count++;sched_yield();
 if(__stackavail()!=before)return (void *)3;return (void *)0x55;
}
int main(void){size_t root=__stackavail(),during=consume(),sizes[]={65536,131072,1048576};unsigned attr[20]={0},id,i;void *result;
 if(root>131072||root<129000||!during||root-during<8192||root-during>8400)return 1;
 for(i=0;i<9;i++){size_t bytes=sizes[i%3];if(pthread_attr_init(attr)||pthread_attr_setstacksize(attr,bytes)||pthread_create(&id,attr,worker,(void *)bytes)||pthread_attr_destroy(attr))return 2;
 if(pthread_join(id,&result)||result!=(void *)0x55||worker_count!=i+1||child_measured<bytes-1024)return 3;
 if(__stackavail()!=root)return 4;}
 puts("SS_ARM_MEASURED_STACK_AVAIL_ROOT_WORKER_DEPTH_CANARIES_REUSE_PASS");return 0;
}
