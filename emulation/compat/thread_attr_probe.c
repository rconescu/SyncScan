/* Owned executable. Private opaque-address attribute profile, NOT QNX headers.
 * Reference detach enum: joinable=0, detached=1. */
typedef unsigned size_t;
extern int puts(const char *),pthread_attr_init(void *),pthread_attr_destroy(void *);
extern int pthread_attr_setstacksize(void *,size_t),pthread_attr_getstacksize(const void *,size_t *);
extern int pthread_attr_setdetachstate(void *,int),pthread_attr_getdetachstate(const void *,int *);
extern int pthread_attr_setguardsize(void *,size_t),pthread_attr_getguardsize(const void *,size_t *);
extern int pthread_create(unsigned *,const void *,void *(*)(void *),void *),pthread_join(unsigned,void **),sched_yield(void);
extern void *malloc(size_t);extern void free(void *);
static unsigned attributes[20],other[20],entered,completed,stack_address;
static const unsigned readonly_object[20]={1};
static void *worker(void *arg){volatile unsigned payload[20000];unsigned i,sp;__asm__ volatile("mov %0,sp":"=r"(sp));
 if(sp&7)return (void *)1;stack_address=sp;
 for(i=0;i<20000;i++)payload[i]=i^0x5a5a;
 entered++;sched_yield();
 for(i=0;i<20000;i++)if(payload[i]!=(i^0x5a5a))return (void *)2;
 completed++;return arg;
}
static void *small(void *arg){volatile unsigned value=0x1234;unsigned sp;__asm__ volatile("mov %0,sp":"=r"(sp));if(sp&7)return (void *)1;sched_yield();return value==0x1234?arg:(void *)2;}
int main(void){size_t bytes;int detached;unsigned id,second,i;void *result;
 if(pthread_attr_init(attributes)||pthread_attr_getstacksize(attributes,&bytes)||bytes!=65536||pthread_attr_getdetachstate(attributes,&detached)||detached)return 1;
 if(pthread_attr_getguardsize(attributes,&bytes)||bytes!=0||pthread_attr_setguardsize(attributes,4096)!=48)return 2;
 if(pthread_attr_setstacksize(attributes,131072)||pthread_attr_getstacksize(attributes,&bytes)||bytes!=131072)return 3;
 if(pthread_create(&id,attributes,worker,(void *)0x55)||pthread_attr_destroy(attributes))return 4;
 if(pthread_join(id,&result)||result!=(void *)0x55||entered!=1||completed!=1||!stack_address)return 5;
 if(pthread_create(&second,attributes,small,0)!=22||pthread_attr_destroy(attributes)!=22)return 6;
 if(pthread_attr_init(attributes)||pthread_attr_init(attributes)!=16||pthread_attr_setstacksize(attributes,65535)!=22||pthread_attr_setstacksize(attributes,65537)!=22||pthread_attr_setstacksize(attributes,1048584)!=22||pthread_attr_setdetachstate(attributes,2)!=22)return 7;
 if(pthread_attr_setstacksize(attributes,1048576)||pthread_create(&id,attributes,worker,(void *)0x66)||pthread_join(id,&result)||result!=(void *)0x66)return 8;
 if(pthread_attr_setstacksize(attributes,65536)||pthread_attr_setdetachstate(attributes,1)||pthread_attr_getdetachstate(attributes,&detached)||detached!=1||pthread_create(&id,attributes,small,0)||pthread_join(id,0)!=22)return 9;
 sched_yield();sched_yield();if(pthread_join(id,0)!=3)return 10;
 if(pthread_attr_init((void *)readonly_object)!=22||pthread_attr_init((void *)0x48020000)!=22||pthread_attr_init((void *)((char *)other+1))!=22||pthread_attr_getstacksize(attributes,(void *)readonly_object)!=14||pthread_attr_getstacksize(attributes,(void *)0x48020000)!=14)return 11;
 if(pthread_create((void *)readonly_object,attributes,small,0)!=14||pthread_create(&id,attributes,(void *)0x48020000,0)!=14)return 12;
 if(pthread_attr_destroy(attributes))return 13;
 /* Capacity and reuse; no unbounded hidden object registry growth. */
 {unsigned *objects[17];for(i=0;i<17;i++){objects[i]=malloc(80);if(!objects[i])return 14;if(pthread_attr_init(objects[i])!=(i==16?12:0))return 15;}
 for(i=0;i<16;i++)if(pthread_attr_destroy(objects[i]))return 16;
 if(pthread_attr_init(objects[16])||pthread_attr_destroy(objects[16]))return 17;
 for(i=0;i<17;i++)free(objects[i]);}
 /* Repeated varying allocations prove reclamation, not just successful init. */
 for(i=0;i<24;i++){if(pthread_attr_init(attributes)||pthread_attr_setstacksize(attributes,(i&1)?131072:262144)||pthread_create(&id,attributes,worker,(void *)0x77)||pthread_attr_destroy(attributes)||pthread_join(id,&result)||result!=(void *)0x77)return 18;}
 puts("SS_ARM_THREAD_ATTRIBUTES_REAL_STACK_SIZES_ALIGNMENT_SNAPSHOT_DETACH_REUSE_PASS");return 0;
}
