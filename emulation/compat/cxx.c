/* Independently implemented ARM C++ lifecycle subset; cooperative guards are explicitly opt-in.
 * ARM CPPABI32/RTABI32 and the generic C++ DSO destruction protocol describe
 * these interfaces. No vendor CRT or SDK implementation is copied.
 * https://github.com/ARM-software/abi-aa/blob/main/cppabi32/cppabi32.rst
 * https://itanium-cxx-abi.github.io/cxx-abi/abi.html#dso-dtor-runtime-api
 * No exception unwinder, RTTI, preemptive synchronization or QNX claim.
 */
static struct cxx_finalizer {void (*c)(void);void (*cpp)(void *);void *object,*dso;unsigned kind;} cxx_finalizers[32];
static unsigned cxx_finalizer_count;
static int cxx_register(void (*c)(void),void (*cpp)(void *),void *object,void *dso,unsigned kind){struct cxx_finalizer *r;
 if(cxx_finalizer_count==32||(!c&&!cpp))return -1;r=cxx_finalizers+cxx_finalizer_count++;r->c=c;r->cpp=cpp;r->object=object;r->dso=dso;r->kind=kind;return 0;
}
int atexit(void (*callback)(void)){return cxx_register(callback,0,0,0,1);}
int __cxa_atexit(void (*callback)(void *),void *object,void *dso){return cxx_register(0,callback,object,dso,2);}
int __aeabi_atexit(void *object,void (*callback)(void *),void *dso){return __cxa_atexit(callback,object,dso);}
static void cxx_invoke(unsigned i){struct cxx_finalizer r=cxx_finalizers[i];cxx_finalizers[i].kind=0;
 while(cxx_finalizer_count&&!cxx_finalizers[cxx_finalizer_count-1].kind)cxx_finalizer_count--;
 if(r.kind==1)r.c();else if(r.kind==2)r.cpp(r.object);
}
void __cxa_finalize(void *dso){unsigned budget=256,n;
 for(;;){for(n=cxx_finalizer_count;n;n--)if(cxx_finalizers[n-1].kind&&(!dso||cxx_finalizers[n-1].dso==dso))break;
  if(!n)return;if(!budget--)fail("C++ finalizer budget");cxx_invoke(n-1);
 }
}
void exit(int code){__cxa_finalize(0);finish(code);}
#ifdef SS_COMPAT_THREAD_CXX
/* ARM guards occupy four bytes. The private owner table is separate from the
 * public guard word; no vendor mutex layout or native QNX TCB is assumed.
 * Cooperative scheduling allows another owner to complete while this caller
 * waits. Dead/recursive initializers refuse rather than publishing an object. */
static struct cxx_guard_owner {unsigned *guard,owner;} cxx_guards[64];
static void cxx_guard_address(unsigned *guard){if(!guard||((uintptr_t)guard&3)||!ss_user_writable((u32)(uintptr_t)guard,4))fail("C++ guard address");}
static int cxx_guard_index(unsigned *guard){unsigned i;for(i=0;i<64;i++)if(cxx_guards[i].guard==guard)return (int)i;return -1;}
int __cxa_guard_acquire(unsigned *guard){unsigned turns=0,i;int index;cxx_guard_address(guard);
 for(;;){if(*guard&1){__asm__ volatile("dmb sy":::"memory");return 0;}
  index=cxx_guard_index(guard);
  if(*guard&2){if(index<0)fail("C++ guard missing owner");if(cxx_guards[index].owner==pthread_self())fail("recursive C++ static initialization");
   if(!ss_thread_live(cxx_guards[index].owner))fail("unfinished C++ initializer context");
   if(++turns>65536)fail("C++ initializer wait budget");sched_yield();continue;}
  if(index>=0)fail("C++ guard owner state");for(i=0;i<64;i++)if(!cxx_guards[i].guard)break;if(i==64)fail("C++ guard owner capacity");
  cxx_guards[i].guard=guard;cxx_guards[i].owner=pthread_self();*guard|=2;__asm__ volatile("dmb sy":::"memory");return 1;
 }
}
static int cxx_guard_owned(unsigned *guard){int index;cxx_guard_address(guard);index=cxx_guard_index(guard);
 if((*guard&3)!=2||index<0||cxx_guards[index].owner!=pthread_self())fail("C++ guard owner state");return index;
}
void __cxa_guard_release(unsigned *guard){int index=cxx_guard_owned(guard);__asm__ volatile("dmb sy":::"memory");*guard=(*guard&~2u)|1;cxx_guards[index].guard=0;}
void __cxa_guard_abort(unsigned *guard){int index=cxx_guard_owned(guard);__asm__ volatile("dmb sy":::"memory");*guard&=~2u;cxx_guards[index].guard=0;}
#else
int __cxa_guard_acquire(unsigned *guard){if(!guard||((uintptr_t)guard&3))fail("C++ guard address");
 if(*guard&1){__asm__ volatile("dmb sy":::"memory");return 0;}
 if(*guard&2)fail("recursive C++ static initialization");*guard|=2;__asm__ volatile("dmb sy":::"memory");return 1;
}
void __cxa_guard_release(unsigned *guard){if(!guard||((uintptr_t)guard&3)||(*guard&3)!=2)fail("C++ guard state");__asm__ volatile("dmb sy":::"memory");*guard=(*guard&~2u)|1;}
void __cxa_guard_abort(unsigned *guard){if(!guard||((uintptr_t)guard&3)||(*guard&3)!=2)fail("C++ guard state");__asm__ volatile("dmb sy":::"memory");*guard&=~2u;}
#endif
void __cxa_pure_virtual(void){abort();}
