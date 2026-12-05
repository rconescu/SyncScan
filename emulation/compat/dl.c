/* Independent resident-library dynamic lookup; optional cooperative error isolation.
 * Startup-required libraries remain pinned by the executable's DT_NEEDED graph.
 * No new file loading, search paths, host dlopen, ELF TLS or lazy relocation.
 * Mode2 is the private reference ABI's eager/local mode; QNX header numeric
 * compatibility is not established. Unsupported flags fail, never fake success.
 * Public behavioral references: QNX dlopen/dlsym/dlclose/dlerror library docs.
 */
static struct dl_reference {unsigned generation,references;} dl_references[MODULE_LIMIT];
#ifdef SS_COMPAT_THREAD_DL
/* Generation-tag the error slot so a recycled stack/context cannot inherit an
 * earlier caller's pending error. Resident lookup/reference changes do not
 * yield; on-demand constructor concurrency is deliberately compile-time gated. */
static struct {unsigned owner;const char *message;} dl_errors[SS_THREAD_LIMIT];
static const char **dl_error_slot(void){unsigned slot=ss_thread_slot(),id=pthread_self();
 if(dl_errors[slot].owner!=id){dl_errors[slot].owner=id;dl_errors[slot].message=0;}return &dl_errors[slot].message;
}
#define dl_last_error (*dl_error_slot())
#else
static const char *dl_last_error;
#endif
static void *dl_failure(const char *message){dl_last_error=message;return 0;}
#ifdef SS_COMPAT_DLOPEN_INIT
/* All approved images have already been parsed/relocated. Preflight the entire
 * new initialization closure before running a constructor; missing dependencies
 * and cycles never manufacture success or leave partially initialized groups. */
static int dl_plan(unsigned index,unsigned *state,unsigned *plan,unsigned *count){struct module *m=modules+index;unsigned i;
 if(m->initialized)return 1;
 if(m->initializing){dl_failure("Library initialization is already in progress");return 0;}
 if(state[index]==2)return 1;if(state[index]==1){dl_failure("Library dependency cycle is unsupported");return 0;}state[index]=1;
 for(i=0;i<m->needed_count;i++){const char *name=module_string(m,m->needed[i]);int dependency=module_index(name);
  if(dependency<0){if(strcmp(name,"libc.so.3")&&strcmp(name,"libscreen.so.1")
#ifdef SS_COMPAT_CXX
      &&strcmp(name,"libsyncscan-cxx.so.1")
#endif
     ){dl_failure("Library dependency is unavailable");return 0;}}
  else if(!dl_plan((unsigned)dependency,state,plan,count))return 0;
 }
 if(*count==MODULE_LIMIT-1){dl_failure("Library initialization limit reached");return 0;}plan[(*count)++]=index;state[index]=2;return 1;
}
#ifdef SS_COMPAT_THREAD_DL_INIT
/* Serialize publication of each dependency group's constructors while allowing
 * genuine cooperative progress. The same owner may re-enter lookup; dl_plan
 * still refuses an actual in-progress dependency cycle. */
static unsigned dl_initializer_owner,dl_initializer_depth;
static void dl_initializer_enter(void){unsigned self=pthread_self(),turns=0;
 while(dl_initializer_owner&&dl_initializer_owner!=self){if(!ss_thread_live(dl_initializer_owner))fail("unfinished loader initializer context");if(++turns>65536)fail("loader initializer wait budget");sched_yield();}
 if(dl_initializer_depth==64)fail("loader initializer reentry budget");dl_initializer_owner=self;dl_initializer_depth++;
}
static void dl_initializer_leave(void){if(dl_initializer_owner!=pthread_self()||!dl_initializer_depth)fail("loader initializer ownership");if(!--dl_initializer_depth)dl_initializer_owner=0;}
#endif
static int dl_initialize(unsigned index){unsigned state[MODULE_LIMIT]={0},plan[MODULE_LIMIT],count=0,i;
 if(!dl_plan(index,state,plan,&count))return 0;
 if(count>MODULE_LIMIT-1-completed_count){dl_failure("Library initialization limit reached");return 0;}
 for(i=0;i<count;i++){unsigned current=plan[i];struct module *m=modules+current;
  if(m->initialized)continue;
  if(completed_count==MODULE_LIMIT-1){dl_failure("Library initialization limit reached");return 0;}
  m->initializing=1;module_call(current,m->init);module_array(current,m->init_array,m->init_bytes,0);module_complete(current);
 }
 return 1;
}
#endif
char *dlerror(void){const char *message=dl_last_error;dl_last_error=0;return (char *)message;}
static int dl_index(void *handle){u32 value=(u32)(uintptr_t)handle,slot=(value&15u);unsigned index;
 if((value&0xff000000u)!=0x5d000000u||!slot)return -1;index=slot-1;
 if(index>=module_count||!dl_references[index].references||dl_references[index].generation!=((value>>4)&0xfffffu)||!modules[index].initialized)return -1;return (int)index;
}
void *dlopen(const char *name,int mode){unsigned i=0,n;struct dl_reference *ref;
 if(mode!=2)return dl_failure("This library mode is unsupported");
 if(!modules_ready)return dl_failure("Library initialization is unavailable");
 if(modules_stopping)return dl_failure("Library shutdown has begun");
 if(name){
  for(n=0;n<64&&name[n];n++)if(name[n]=='/'||name[n]=='\\')return dl_failure("Only approved resident library names are supported");
  if(!n||n==64)return dl_failure("Invalid library name");
  for(i=1;i<module_count;i++)if(!strcmp(name,modules[i].name))break;
  if(i==module_count)return dl_failure("Library is not already loaded");
 }
 if(!modules[i].initialized){
#ifdef SS_COMPAT_DLOPEN_INIT
  {int ready;
#ifdef SS_COMPAT_THREAD_DL_INIT
   dl_initializer_enter();
#endif
   ready=dl_initialize(i);
#ifdef SS_COMPAT_THREAD_DL_INIT
   dl_initializer_leave();
#endif
   if(!ready)return 0;}

#else
  return dl_failure("Library is not initialized");
#endif
 }
 ref=dl_references+i;if(ref->references==256)return dl_failure("Library reference limit reached");
 if(!ref->references){if(ref->generation==0xfffffu)return dl_failure("Library handle generations exhausted");ref->generation++;}
 ref->references++;return (void *)(uintptr_t)(0x5d000000u|(ref->generation<<4)|(i+1));
}
static uintptr_t dl_own_symbol(unsigned index,const char *name){struct module *m=modules+index;unsigned i;uintptr_t weak=0;
 for(i=0;i<m->symbol_count;i++){const u32 *s=(const u32 *)(m->symbols+i*16);unsigned binding=(s[3]>>4)&15,visibility=(s[3]>>8)&3,kind=s[3]&15;u32 value;
  if(!(s[3]>>16)||(binding!=1&&binding!=2)||visibility==1||visibility==2||strcmp(module_string(m,s[0]),name))continue;
  if(kind!=0&&kind!=1&&kind!=2)return 0; /* No manufactured ELF TLS address. */
  value=s[1]+m->bias;if(value<s[1]||!module_loaded(m,kind==2?value&~1u:value,s[2]?s[2]:1,4))return 0;
  if(binding==1)return value;if(!weak)weak=value;
 }return weak;
}
void *dlsym(void *handle,const char *name){int index=dl_index(handle);unsigned n,head=0,tail=0,seen=0,queue[MODULE_LIMIT];uintptr_t value;
 if(index<0)return dl_failure("Invalid or closed library handle");
 if(!name)return dl_failure("Invalid symbol name");
 for(n=0;n<4096&&name[n];n++){}if(!n||n==4096)return dl_failure("Invalid symbol name");
 if(!index){for(n=0;n<module_count;n++)if(modules[n].initialized){value=dl_own_symbol(n,name);if(value)return (void *)value;}
  /* These are actual compiled bindings, never addresses from a host runtime. */
  value=symbol(name,1,1);if(value)return (void *)value;
 }else{
  queue[tail++]=(unsigned)index;seen|=1u<<index;
  while(head<tail){unsigned current=queue[head++],j;struct module *m=modules+current;value=dl_own_symbol(current,name);if(value)return (void *)value;
   for(j=0;j<m->needed_count;j++){int dependency=module_index(module_string(m,m->needed[j]));
    if(dependency<0){value=symbol(name,1,1);if(value)return (void *)value;}
    else if(!(seen&(1u<<dependency))&&modules[dependency].initialized){if(tail==MODULE_LIMIT)return dl_failure("Library scope limit reached");seen|=1u<<dependency;queue[tail++]=(unsigned)dependency;}
   }
  }
 }
 return dl_failure("Symbol is unavailable in this library scope");
}
int dlclose(void *handle){int index=dl_index(handle);if(index<0){dl_failure("Invalid or closed library handle");return -1;}dl_references[index].references--;return 0;}
