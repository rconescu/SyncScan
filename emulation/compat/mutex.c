/* Independent default mutex operations on explicitly initialized opaque object
 * addresses. All contenders are actual cooperative ARM contexts. No QNX object
 * layout, static initializer, attributes, robust recovery, priority inheritance
 * or preemption compatibility is claimed. Destroy requires unlocked/no waiters;
 * QNX's owner-destroy extension is deliberately unsupported here.
 * https://www.qnx.com/developers/docs/6.6.0.update/com.qnx.doc.neutrino.lib_ref/topic/p/pthread_mutex_init.html
 */
static struct ss_mutex {void *object;unsigned owner,waiters;} ss_mutexes[64];
static struct ss_mutex *ss_mutex_find(void *object){unsigned i;if(!object)return 0;for(i=0;i<64;i++)if(ss_mutexes[i].object==object)return ss_mutexes+i;return 0;}
int pthread_mutex_init(void *object,const void *attributes){unsigned i;
 if(!object||((uintptr_t)object&3)||!ss_user_writable((u32)(uintptr_t)object,4))return 14;
 if(attributes)return 48;if(ss_mutex_find(object))return 16;
 for(i=0;i<64;i++)if(!ss_mutexes[i].object){ss_mutexes[i].object=object;ss_mutexes[i].owner=ss_mutexes[i].waiters=0;return 0;}return 12;
}
int pthread_mutex_destroy(void *object){struct ss_mutex *mutex=ss_mutex_find(object);if(!mutex)return 22;if(mutex->owner||mutex->waiters)return 16;mutex->object=0;return 0;}
int pthread_mutex_trylock(void *object){struct ss_mutex *mutex=ss_mutex_find(object);unsigned expected=0;if(!mutex)return 22;
 return __atomic_compare_exchange_n(&mutex->owner,&expected,pthread_self(),0,__ATOMIC_ACQUIRE,__ATOMIC_RELAXED)?0:16;
}
int pthread_mutex_lock(void *object){struct ss_mutex *mutex=ss_mutex_find(object);unsigned self=pthread_self();if(!mutex)return 22;
 if(__atomic_load_n(&mutex->owner,__ATOMIC_RELAXED)==self)return 45;mutex->waiters++;
 for(;;){unsigned expected=0;if(__atomic_compare_exchange_n(&mutex->owner,&expected,self,0,__ATOMIC_ACQUIRE,__ATOMIC_RELAXED)){mutex->waiters--;return 0;}sched_yield();}
}
int pthread_mutex_unlock(void *object){struct ss_mutex *mutex=ss_mutex_find(object);if(!mutex)return 22;if(__atomic_load_n(&mutex->owner,__ATOMIC_RELAXED)!=pthread_self())return 1;__atomic_store_n(&mutex->owner,0,__ATOMIC_RELEASE);return 0;}
