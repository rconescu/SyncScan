/* Independent resident-library dynamic lookup, ONE execution context.
 * Startup-required libraries remain pinned by the executable's DT_NEEDED graph.
 * No new file loading, search paths, host dlopen, ELF TLS or lazy relocation.
 * Mode2 is the private reference ABI's eager/local mode; QNX header numeric
 * compatibility is not established. Unsupported flags fail, never fake success.
 * Public behavioral references: QNX dlopen/dlsym/dlclose/dlerror library docs.
 */
static struct dl_reference {unsigned generation,references;} dl_references[MODULE_LIMIT];
static const char *dl_last_error;
static void *dl_failure(const char *message){dl_last_error=message;return 0;}
char *dlerror(void){const char *message=dl_last_error;dl_last_error=0;return (char *)message;}
static int dl_index(void *handle){u32 value=(u32)(uintptr_t)handle,slot=(value&15u);unsigned index;
 if((value&0xff000000u)!=0x5d000000u||!slot)return -1;index=slot-1;
 if(index>=module_count||!dl_references[index].references||dl_references[index].generation!=((value>>4)&0xfffffu)||!modules[index].initialized)return -1;return (int)index;
}
void *dlopen(const char *name,int mode){unsigned i=0,n;struct dl_reference *ref;
 if(mode!=2)return dl_failure("This library mode is unsupported");
 if(!modules_ready)return dl_failure("Library initialization is unavailable");
 if(name){
  for(n=0;n<64&&name[n];n++)if(name[n]=='/'||name[n]=='\\')return dl_failure("Only approved resident library names are supported");
  if(!n||n==64)return dl_failure("Invalid library name");
  for(i=1;i<module_count;i++)if(!strcmp(name,modules[i].name))break;
  if(i==module_count)return dl_failure("Library is not already loaded");
 }
 if(!modules[i].initialized)return dl_failure("Library is not initialized");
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
