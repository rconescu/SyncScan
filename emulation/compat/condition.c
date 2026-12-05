/* Independent cooperative condition variables. Public QNX/POSIX behavior,
 * normal writable opaque addresses; no vendor layouts, static initializers,
 * process-shared synchronization, priority scheduling, cancellation or signals.
 * Explicit attributes support only REALTIME(default, unavailable timed waits)
 * and MONOTONIC(actual architectural counter). Never fabricate wall time.
 * https://www.qnx.com/developers/docs/6.6.0.update/com.qnx.doc.neutrino.lib_ref/topic/p/pthread_cond_wait.html
 */
static struct ss_condattr {void *object;int clock;} ss_condattrs[16];
static struct ss_cond {void *object,*mutex;unsigned active,sequence;int clock;struct {unsigned id,sequence,notified;} waits[SS_THREAD_LIMIT];} ss_conds[32];
static int ss_sync_address(const void *p){return p&&!((uintptr_t)p&3)&&ss_user_writable((u32)(uintptr_t)p,4);}
static struct ss_condattr *ss_condattr_find(const void *p){unsigned i;if(!p)return 0;for(i=0;i<16;i++)if(ss_condattrs[i].object==p)return ss_condattrs+i;return 0;}
static struct ss_cond *ss_cond_find(void *p){unsigned i;if(!p)return 0;for(i=0;i<32;i++)if(ss_conds[i].object==p)return ss_conds+i;return 0;}
int pthread_condattr_init(void *p){unsigned i;if(!ss_sync_address(p))return 14;if(ss_condattr_find(p))return 16;
 for(i=0;i<16;i++)if(!ss_condattrs[i].object){ss_condattrs[i].object=p;ss_condattrs[i].clock=0;return 0;}return 12;}
int pthread_condattr_destroy(void *p){struct ss_condattr *a=ss_condattr_find(p);if(!a)return 22;a->object=0;return 0;}
int pthread_condattr_setclock(void *p,int clock){struct ss_condattr *a=ss_condattr_find(p);if(!a)return 22;if(clock!=0&&clock!=2)return clock==1||clock==-2||clock==-3?48:22;a->clock=clock;return 0;}
int pthread_condattr_getclock(const void *p,int *clock){struct ss_condattr *a=ss_condattr_find(p);if(!a)return 22;if(!ss_sync_address(clock))return 14;*clock=a->clock;return 0;}
int pthread_cond_init(void *p,const void *attributes){struct ss_condattr *a=0;unsigned i;if(!ss_sync_address(p))return 14;
 if(attributes){a=ss_condattr_find(attributes);if(!a)return 22;}if(ss_cond_find(p))return 16;
 for(i=0;i<32;i++)if(!ss_conds[i].object){memset(ss_conds+i,0,sizeof(ss_conds[i]));ss_conds[i].object=p;ss_conds[i].clock=a?a->clock:0;return 0;}return 12;
}
int pthread_cond_destroy(void *p){struct ss_cond *c=ss_cond_find(p);if(!c)return 22;if(c->active)return 16;c->object=0;return 0;}
int pthread_cond_signal(void *p){struct ss_cond *c=ss_cond_find(p);unsigned i,index=SS_THREAD_LIMIT,first=~0u;if(!c)return 22;
 for(i=0;i<SS_THREAD_LIMIT;i++)if(c->waits[i].id&&!c->waits[i].notified&&c->waits[i].sequence<first){index=i;first=c->waits[i].sequence;}
 if(index<SS_THREAD_LIMIT)c->waits[index].notified=1;return 0;
}
int pthread_cond_broadcast(void *p){struct ss_cond *c=ss_cond_find(p);unsigned i;if(!c)return 22;for(i=0;i<SS_THREAD_LIMIT;i++)if(c->waits[i].id)c->waits[i].notified=1;return 0;}
static int ss_cond_wait(void *p,void *object,const struct ss_timespec *deadline){struct ss_cond *c=ss_cond_find(p);struct ss_mutex *m=ss_mutex_find(object);unsigned slot=ss_thread_slot(),self=pthread_self();int result=0;uint64_t end=0;
 if(!c||!m)return 22;if(m->owner!=self)return 1;if(c->active&&c->mutex!=object)return 22;if(c->waits[slot].id)return 16;
 if(deadline){uint64_t now;if(!ss_user_readable((u32)(uintptr_t)deadline,sizeof(*deadline)))return 14;if(deadline->tv_nsec<0||deadline->tv_nsec>=1000000000)return 22;
  if(c->clock!=2)return 48;end=(uint64_t)deadline->tv_sec*1000000000u+(unsigned)deadline->tv_nsec;now=clock_nanoseconds();if(end>now&&end-now>5000000000ULL)return 48;
 }
 if(c->sequence==~0u){if(c->active)return 79;c->sequence=0;}
 c->waits[slot].id=self;c->waits[slot].sequence=++c->sequence;c->waits[slot].notified=0;c->active++;c->mutex=object;m->waiters++;
 /* No context switch occurs between publication of this waiter and unlock. */
 if(pthread_mutex_unlock(object))fail("condition mutex release");
 while(!c->waits[slot].notified){if(deadline&&clock_nanoseconds()>=end){result=260;break;}sched_yield();}
 /* Keep the mutex alive and association fixed until reacquisition completes. */
 if(pthread_mutex_lock(object))fail("condition mutex reacquisition");m->waiters--;c->waits[slot].id=0;c->active--;if(!c->active)c->mutex=0;return result;
}
int pthread_cond_wait(void *p,void *mutex){return ss_cond_wait(p,mutex,0);}
int pthread_cond_timedwait(void *p,void *mutex,const struct ss_timespec *deadline){if(!deadline)return 14;return ss_cond_wait(p,mutex,deadline);}
