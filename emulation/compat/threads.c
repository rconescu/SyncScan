/* Independent deterministic cooperative ARM contexts. ONE CPU/address space,
 * eight contexts,64KiB child stacks; reference budgets, not APIM limits.
 * Default NULL attributes; opt-in independent stack/detach profile below.
 * No QNX TCB, preemption, cancellation, signals, scheduling
 * policy or memory-isolation implementation. Unsupported features stay absent.
 * Public behavioral references: QNX pthread_create/join/detach/exit docs.
 */
#define SS_THREAD_LIMIT 8u
#define SS_THREAD_STACK_BYTES 65536u
#ifdef SS_COMPAT_ELF_TLS
#include "elf_tls.c"
#endif
#ifdef SS_COMPAT_THREAD_ATTR
#include "thread_attributes.c"
#endif
enum {SS_THREAD_FREE,SS_THREAD_READY,SS_THREAD_RUNNING,SS_THREAD_EXITED};
struct ss_context {u32 saved[8],sp,lr;uint64_t d8_d15[8];u32 fpscr,pad;};
typedef char ss_context_layout_check[sizeof(struct ss_context)==112&&__builtin_offsetof(struct ss_context,fpscr)==104?1:-1];
static struct ss_thread {struct ss_context context;unsigned generation,state,detached,joiner,waiting;int error;void *stack,*argument,*result;void *(*function)(void *);
#ifdef SS_COMPAT_THREAD_ATTR
 unsigned stack_bytes;
#endif
} ss_threads[SS_THREAD_LIMIT];
static unsigned ss_current,ss_threads_started;
extern void ss_context_swap(struct ss_context *,const struct ss_context *);
void pthread_exit(void *) __attribute__((noreturn));
static void ss_keys_reset_context(unsigned);
static void ss_thread_start(void) __attribute__((noreturn));
static void ss_thread_setup(void){if(!ss_threads_started){ss_threads_started=1;ss_threads[0].state=SS_THREAD_RUNNING;ss_threads[0].generation=1;}}
static unsigned ss_thread_slot(void){ss_thread_setup();return ss_current;}
static int *ss_thread_errno(void){ss_thread_setup();return &ss_threads[ss_current].error;}
/* Snapshot aggregate heap ownership, not process payloads. Allocation creator
 * tags make worker cleanup measurable even when live root allocations fragment
 * the free heap. No per-thread allocator or physical APIM budget is implied. */
int ss_compat_heap_statistics(unsigned *out,unsigned capacity){unsigned data[4+SS_THREAD_LIMIT]={0},steps=0;Block *b;uintptr_t expected=(uintptr_t)heap.bytes,end=expected+sizeof(heap.bytes);
 if(!out||capacity<4+SS_THREAD_LIMIT)return -1;
 for(b=blocks;b;b=b->next){if(++steps>262144||!block_address(b)||(uintptr_t)b!=expected||b->magic!=block_magic(b)||!b->size||(b->size&7)||b->free>1||b->size>end-(uintptr_t)(b+1))fail("heap statistics metadata");
  expected=(uintptr_t)(b+1)+b->size;
  if(b->free){data[1]+=b->size;if(b->size>data[2])data[2]=b->size;}
  else{if(b->pad>=SS_THREAD_LIMIT)fail("heap allocation context");data[0]+=b->size;data[3]++;data[4+b->pad]+=b->size;}
 }
 if(blocks&&expected!=end)fail("heap statistics coverage");memcpy(out,data,sizeof(data));return 0;
}
unsigned pthread_self(void){ss_thread_setup();return (ss_threads[ss_current].generation<<3)|ss_current;}
#ifdef SS_COMPAT_THREAD_NATIVE_TLS
/* Only the cleanup-chain slot48 is corroborated against retained Qt5Core's
 * actual __tls call site. Word2 is this reference profile's errno pointer.
 * This is NOT a complete vendor TCB/header, ELF TLS or cancellation unwinder.
 * Unsupported prefix fields are poisoned rather than fabricated zero-success
 * state. Reused cooperative slots reset before a new thread can observe them. */
static struct {unsigned generation;u32 words[13];} ss_native_tls[SS_THREAD_LIMIT];
void *__tls(void){unsigned slot=ss_thread_slot(),i;u32 *p=ss_native_tls[slot].words;
 if(ss_native_tls[slot].generation!=ss_threads[slot].generation){for(i=0;i<13;i++)p[i]=0xfadebad0u;p[2]=(u32)&ss_threads[slot].error;p[12]=0;ss_native_tls[slot].generation=ss_threads[slot].generation;}
 return p;
}
#endif
static int ss_thread_index(unsigned id){unsigned slot=id&7u;return ss_threads[slot].state!=SS_THREAD_FREE&&ss_threads[slot].generation==(id>>3)?(int)slot:-1;}
#if defined(SS_COMPAT_THREAD_CXX) || defined(SS_COMPAT_THREAD_ONCE) || defined(SS_COMPAT_THREAD_DL_INIT)
static int ss_thread_live(unsigned id){int i=ss_thread_index(id);return i>=0&&ss_threads[i].state!=SS_THREAD_EXITED;}
#endif
static void ss_thread_stack_check(unsigned slot){struct ss_thread *t=ss_threads+slot;if(t->stack&&(((u32 *)t->stack)[0]!=0x53535448||((u32 *)t->stack)[1]!=0x52454631))fail("cooperative stack guard");
#ifdef SS_COMPAT_THREAD_ATTR
 if(t->stack){u32 *top=(u32 *)((char *)t->stack+t->stack_bytes-8);if(top[0]!=0x53535448||top[1]!=0x52454631)fail("cooperative stack upper guard");}
#endif
}
static void ss_thread_release(unsigned slot){struct ss_thread *t=ss_threads+slot;if(slot==ss_current||t->state!=SS_THREAD_EXITED)fail("thread reclamation state");ss_thread_stack_check(slot);
#ifdef SS_COMPAT_ELF_TLS
 ss_elf_tls_release(slot);
#endif
 free(t->stack);t->stack=0;t->state=SS_THREAD_FREE;}
static void ss_thread_collect(void){unsigned i;for(i=1;i<SS_THREAD_LIMIT;i++)if(i!=ss_current&&ss_threads[i].state==SS_THREAD_EXITED&&ss_threads[i].detached)ss_thread_release(i);}
static int ss_thread_switch(void){unsigned i,next=SS_THREAD_LIMIT,previous=ss_current;ss_thread_stack_check(previous);
 for(i=1;i<SS_THREAD_LIMIT;i++){unsigned candidate=(previous+i)&7u;if(ss_threads[candidate].state==SS_THREAD_READY){next=candidate;break;}}
 if(next==SS_THREAD_LIMIT)return 0;
 if(ss_threads[previous].state==SS_THREAD_RUNNING)ss_threads[previous].state=SS_THREAD_READY;
 ss_threads[next].state=SS_THREAD_RUNNING;ss_current=next;
#ifdef SS_COMPAT_ELF_TLS
 ss_elf_tls_activate(next);
#endif
 ss_context_swap(&ss_threads[previous].context,&ss_threads[next].context);ss_thread_collect();return 1;
}
int sched_yield(void){ss_thread_setup();ss_thread_collect();ss_thread_switch();return 0;}
int pthread_create(unsigned *id,const void *attributes,void *(*function)(void *),void *argument){unsigned i,generation;struct ss_thread *t;void *stack;
 unsigned bytes=SS_THREAD_STACK_BYTES,detached=0;
 ss_thread_setup();ss_thread_collect();
#ifdef SS_COMPAT_THREAD_ATTR
 if(attributes){struct ss_thread_attr *a=ss_attr_find(attributes);if(!a)return 22;bytes=a->bytes;detached=a->detached;}
 if(!id||!ss_attr_address(id))return 14;
 if(!function)return 22;if(((u32)function&3)||!ss_user_access((u32)function,4,1))return 14;
#else
 if(attributes)return 48;if(!function)return 22;
#endif
 for(i=1;i<SS_THREAD_LIMIT;i++)if(ss_threads[i].state==SS_THREAD_FREE&&ss_threads[i].generation<(~0u>>3))break;
 if(i==SS_THREAD_LIMIT)return 11;stack=malloc(bytes);if(!stack)return 11;t=ss_threads+i;generation=t->generation+1;memset(t,0,sizeof(*t));t->generation=generation;t->state=SS_THREAD_READY;t->function=function;t->argument=argument;t->stack=stack;t->detached=detached;
#ifdef SS_COMPAT_ELF_TLS
 if(ss_elf_tls_prepare(i)){free(stack);t->stack=0;t->state=SS_THREAD_FREE;return 11;}
#endif
#ifdef SS_COMPAT_THREAD_ATTR
 t->stack_bytes=bytes;((u32 *)((char *)stack+bytes-8))[0]=0x53535448;((u32 *)((char *)stack+bytes-8))[1]=0x52454631;
#endif
 ((u32 *)stack)[0]=0x53535448;((u32 *)stack)[1]=0x52454631;t->context.sp=((u32)stack+bytes-8)&~7u;t->context.lr=(u32)ss_thread_start;__asm__ volatile("vmrs %0,fpscr":"=r"(t->context.fpscr));ss_keys_reset_context(i);if(id)*id=(generation<<3)|i;return 0;
}
int pthread_join(unsigned id,void **result){int index;unsigned cursor,n,self;struct ss_thread *t;
 ss_thread_setup();ss_thread_collect();self=pthread_self();index=ss_thread_index(id);if(index<0)return 3;if(id==self)return 45;t=ss_threads+index;if(t->detached)return 22;if(t->joiner&&t->joiner!=self)return 16;
 cursor=id;for(n=0;cursor&&n<SS_THREAD_LIMIT;n++){int found;if(cursor==self)return 45;found=ss_thread_index(cursor);if(found<0)break;cursor=ss_threads[found].waiting;}if(cursor&&n==SS_THREAD_LIMIT)return 45;
 t->joiner=self;ss_threads[ss_current].waiting=id;while(t->state!=SS_THREAD_EXITED){if(!ss_thread_switch()){t->joiner=0;ss_threads[ss_current].waiting=0;return 45;}}
 ss_threads[ss_current].waiting=0;if(result)*result=t->result;ss_thread_release((unsigned)index);return 0;
}
int pthread_detach(unsigned id){int index;ss_thread_setup();ss_thread_collect();index=ss_thread_index(id);if(index<0)return 3;if(ss_threads[index].detached)return 22;if(ss_threads[index].joiner)return 16;ss_threads[index].detached=1;ss_thread_collect();return 0;}
static void ss_thread_finish(void *result) __attribute__((noreturn));
static void ss_thread_finish(void *result){unsigned i;ss_threads[ss_current].result=result;ss_threads[ss_current].state=SS_THREAD_EXITED;
 if(ss_thread_switch())fail("exited context resumed");
 for(i=0;i<SS_THREAD_LIMIT;i++)if(ss_threads[i].state==SS_THREAD_READY||ss_threads[i].state==SS_THREAD_RUNNING)fail("thread scheduler state");exit(0);__builtin_unreachable();
}
static void ss_thread_start(void){struct ss_thread *t=ss_threads+ss_current;ss_thread_collect();pthread_exit(t->function(t->argument));}
