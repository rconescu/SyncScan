/* Independently authored GNU internal gthread adapter for the explicitly
 * cooperative reference runtime. These are private adapter types, NOT QNX
 * pthread_mutex_t/pthread_once_t layouts or a proprietary header replacement.
 * Used with unchanged, verified GCC libgcc/emutls.c. No vendor code copied. */
#define __GTHREADS 1
typedef unsigned __gthread_key_t;
typedef struct {unsigned owner;} __gthread_mutex_t;
typedef struct {unsigned state,owner;} __gthread_once_t;
#define __GTHREAD_MUTEX_INIT {0}
#define __GTHREAD_ONCE_INIT {0,0}
extern unsigned pthread_self(void);extern int sched_yield(void);
extern int pthread_key_create(unsigned *,void (*)(void *));extern int pthread_setspecific(unsigned,const void *);extern void *pthread_getspecific(unsigned);
static inline int __gthread_active_p(void){return 1;}
static inline int __gthread_key_create(__gthread_key_t *key,void (*destroy)(void *)){return pthread_key_create(key,destroy);}
static inline void *__gthread_getspecific(__gthread_key_t key){return pthread_getspecific(key);}
static inline int __gthread_setspecific(__gthread_key_t key,const void *value){return pthread_setspecific(key,value);}
static inline int __gthread_once(__gthread_once_t *once,void (*initialize)(void)){
 unsigned self=pthread_self();
 for(;;){unsigned state=__atomic_load_n(&once->state,__ATOMIC_ACQUIRE),expected=0;
  if(state==2)return 0;if(state==0&&__atomic_compare_exchange_n(&once->state,&expected,1,0,__ATOMIC_ACQ_REL,__ATOMIC_ACQUIRE))break;
  if(state>2||__atomic_load_n(&once->owner,__ATOMIC_ACQUIRE)==self)abort();sched_yield();
 }
 __atomic_store_n(&once->owner,self,__ATOMIC_RELEASE);
#ifdef SS_GTHREAD_STRESS_YIELD
 sched_yield();
#endif
 initialize();__atomic_store_n(&once->owner,0,__ATOMIC_RELEASE);__atomic_store_n(&once->state,2,__ATOMIC_RELEASE);return 0;
}
static inline int __gthread_mutex_lock(__gthread_mutex_t *mutex){unsigned self=pthread_self();
 for(;;){unsigned expected=0;if(__atomic_compare_exchange_n(&mutex->owner,&expected,self,0,__ATOMIC_ACQUIRE,__ATOMIC_RELAXED))break;if(expected==self)abort();sched_yield();}
#ifdef SS_GTHREAD_STRESS_YIELD
 sched_yield();
#endif
 return 0;
}
static inline int __gthread_mutex_unlock(__gthread_mutex_t *mutex){if(__atomic_load_n(&mutex->owner,__ATOMIC_RELAXED)!=pthread_self())abort();__atomic_store_n(&mutex->owner,0,__ATOMIC_RELEASE);return 0;}
