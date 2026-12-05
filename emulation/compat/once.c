/* Independently authored once behavior in an OPT-IN reference word profile.
 * Zero=uninitialized,1=in progress,2=complete. These values are OUR layout,
 * not recovered QNX PTHREAD_ONCE_INIT or a vendor structure ABI. Real callbacks
 * run on real cooperative contexts; no cancellation or preemption is supplied.
 * https://www.qnx.com/developers/docs/6.6.0.update/com.qnx.doc.neutrino.lib_ref/topic/p/pthread_once.html
 */
static struct ss_once_owner {unsigned *object,owner;} ss_once_owners[64];
static int ss_once_index(unsigned *object){unsigned i;for(i=0;i<64;i++)if(ss_once_owners[i].object==object)return (int)i;return -1;}
int pthread_once(unsigned *object,void (*initialize)(void)){unsigned i,turns=0;int index;
 if(!object||((uintptr_t)object&3)||!ss_user_writable((u32)(uintptr_t)object,4))return 14;if(!initialize)return 22;
 for(;;){unsigned state=__atomic_load_n(object,__ATOMIC_ACQUIRE);if(state==2)return 0;if(state>2)return 22;index=ss_once_index(object);
  if(state==1){if(index<0)fail("once missing initializer owner");if(ss_once_owners[index].owner==pthread_self())fail("recursive once initialization");
   if(!ss_thread_live(ss_once_owners[index].owner))fail("unfinished once initializer context");if(++turns>65536)fail("once initializer wait budget");sched_yield();continue;}
  if(index>=0)fail("once owner state");for(i=0;i<64;i++)if(!ss_once_owners[i].object)break;if(i==64)return 12;
  ss_once_owners[i].object=object;ss_once_owners[i].owner=pthread_self();__atomic_store_n(object,1,__ATOMIC_RELEASE);
  initialize();if(ss_once_owners[i].object!=object||ss_once_owners[i].owner!=pthread_self()||*object!=1)fail("once initializer modified state");
  __atomic_store_n(object,2,__ATOMIC_RELEASE);ss_once_owners[i].object=0;return 0;
 }
}
