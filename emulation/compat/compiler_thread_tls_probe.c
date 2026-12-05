/* Owned compiler TLS across actual cooperative ARM contexts. GNU emutls,
 * not QNX __tls/TCB or C++ thread_local destructor qualification. */
#include <stddef.h>
#include <stdint.h>
extern int pthread_create(unsigned *,const void *,void *(*)(void *),void *);extern int pthread_join(unsigned,void **);extern int sched_yield(void);
extern int printf(const char *,...);extern void *malloc(size_t);extern void free(void *);
extern int ss_tls_many(unsigned,unsigned);
static __thread unsigned initialized=31,zero;
static __thread unsigned aligned __attribute__((aligned(128)))=7;
static unsigned failed;
static void *worker(void *argument){unsigned id=(unsigned)(uintptr_t)argument;
 if(initialized!=31||zero||aligned!=7||((uintptr_t)&aligned&127)){failed=1;return NULL;}
 initialized=100+id;aligned=id+17;
 for(unsigned round=0;round<8;round++){
  if(initialized!=100+id||zero!=round||aligned!=id+17||ss_tls_many(id,round)){failed=2;return NULL;}
  zero++;sched_yield();
 }
 return argument;
}
int main(void){unsigned ids[2];void *result,*memory;
 if(pthread_create(ids,NULL,worker,(void *)1)||pthread_create(ids+1,NULL,worker,(void *)2))return 1;
 if(initialized!=31||zero||aligned!=7||((uintptr_t)&aligned&127))return 2;initialized=101;aligned=99;
 sched_yield();if(pthread_join(ids[0],&result)||(!failed&&result!=(void *)1)||pthread_join(ids[1],&result)||(!failed&&result!=(void *)2))return 3;
 if(failed||initialized!=101||zero||aligned!=99){printf("SS_COMPILER_TLS_CROSS_CONTEXT_MISMATCH\n");return 42;}
 memory=malloc(8*1024*1024-4096);if(!memory)return 4;free(memory);
 printf("SS_GNU_TLS_ACTUAL_CONTEXT_ISOLATION_GROWTH_ALIGNMENT_RECLAIM_PASS\n");return 0;
}
