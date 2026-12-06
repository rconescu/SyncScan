/* Bounded dependency loader for reviewed OWN ELF images. Uses the same parser
 * and relocator as the single-image path. No host dlopen, proprietary loader,
 * filesystem search, unresolved-success stubs or QNX execution claim.
 */
#ifdef SS_COMPAT_MODULE_TABLE
#ifndef SS_COMPAT_LARGE_LOADER
#error Owned module table requires disjoint large staging and process ranges
#endif
enum {MODULE_LIMIT=9};
#else
enum {MODULE_LIMIT=3};
#endif
struct module {
 struct segment segments[8];u32 count,strings,symbols,string_bytes,symbol_count,bias;
 u32 entry,type,phoff,phnum,rel,relsz,plt,pltsz,init,fini,init_array,init_bytes,fini_array,fini_bytes,needed[SS_NEEDED_LIMIT],needed_count,soname;
 const char *name;unsigned visited,initialized,initializing;
};
static struct module modules[MODULE_LIMIT];static unsigned module_count,order[MODULE_LIMIT],order_count,completed[MODULE_LIMIT],completed_count,modules_ready,modules_stopping;
static void module_save(unsigned i,const char *name){struct module *m=modules+i;memset(m,0,sizeof(*m));memcpy(m->segments,segments,sizeof(segments));m->count=segment_count;m->strings=strings;m->symbols=symbols;m->string_bytes=string_bytes;m->symbol_count=symbol_count;m->bias=load_bias;
 m->entry=image_entry;m->type=image_type;m->phoff=image_phoff;m->phnum=image_phnum;m->rel=rel_address;m->relsz=rel_bytes;m->plt=plt_address;m->pltsz=plt_bytes;m->init=dso_init;m->fini=dso_fini;m->init_array=dso_init_array;m->init_bytes=dso_init_bytes;m->fini_array=dso_fini_array;m->fini_bytes=dso_fini_bytes;m->needed_count=needed_count;memcpy(m->needed,needed,sizeof(needed));m->soname=soname;m->name=name;}
static void module_select(unsigned i){struct module *m=modules+i;
#ifdef SS_COMPAT_RELOCATION_CACHE
 relocation_cache_reset();
#endif
 memcpy(segments,m->segments,sizeof(segments));segment_count=m->count;strings=m->strings;symbols=m->symbols;string_bytes=m->string_bytes;symbol_count=m->symbol_count;load_bias=m->bias;image_entry=m->entry;image_type=m->type;image_phoff=m->phoff;image_phnum=m->phnum;rel_address=m->rel;rel_bytes=m->relsz;plt_address=m->plt;plt_bytes=m->pltsz;}
static int module_loaded(const struct module *m,u32 address,u32 bytes,unsigned flags){unsigned i;if(!process_address(address,bytes))return 0;for(i=0;i<m->count;i++)if((m->segments[i].flags&flags)==flags&&address>=m->segments[i].address&&bytes<=m->segments[i].size&&address-m->segments[i].address<=m->segments[i].size-bytes)return 1;return 0;}
#if defined(SS_COMPAT_THREAD_MUTEX) || defined(SS_COMPAT_THREAD_CXX) || defined(SS_COMPAT_THREAD_ONCE) || defined(SS_COMPAT_THREAD_ATTR) || defined(SS_COMPAT_LIBXML_LIBC) || defined(SS_COMPAT_IPC) || defined(SS_COMPAT_PIPES) || defined(SS_COMPAT_SCREEN_DISPLAY)
static int module_access(u32 address,u32 bytes,unsigned flags){unsigned i;for(i=0;i<module_count;i++)if(module_loaded(modules+i,address,bytes,flags))return 1;return 0;}
#endif
static const char *module_string(const struct module *m,u32 offset){u32 i;if(offset>=m->string_bytes)fail("module string offset");for(i=offset;i<m->string_bytes;i++)if(!((char *)m->strings)[i])return (const char *)m->strings+offset;fail("module string termination");return 0;}
static uintptr_t module_symbol(const char *name){unsigned i,j;uintptr_t weak=0;
 for(i=0;i<module_count;i++){struct module *m=modules+i;for(j=0;j<m->symbol_count;j++){const u32 *s=(const u32 *)(m->symbols+j*16);unsigned binding=(s[3]>>4)&15,visibility=(s[3]>>8)&3;
  if(!(s[3]>>16)||(binding!=1&&binding!=2)||visibility==1||visibility==2||strcmp(module_string(m,s[0]),name))continue;
  {u32 value=s[1]+m->bias;if(value<s[1]||!module_loaded(m,value&~1u,s[2]?s[2]:1,4))fail("module exported symbol bounds");if(binding==1)return value;if(!weak)weak=value;}
 }}return weak;}
static int module_index(const char *name){unsigned i;for(i=
#ifdef SS_COMPAT_QTGUI_API
 0
#else
 1
#endif
;i<module_count;i++)if(!strcmp(name,modules[i].name))return (int)i;return -1;}
static void module_visit(unsigned i){struct module *m=modules+i;unsigned j;if(m->visited==2)return;if(m->visited==1)fail("dependency cycle unsupported");m->visited=1;
 for(j=0;j<m->needed_count;j++){const char *name=module_string(m,m->needed[j]);int n=module_index(name);
  if(n<0){
#ifdef SS_COMPAT_QTGUI_API
   /* Explicitly omitted dependencies, not loaded libraries or successful OS
    * providers. Function imports trap and data imports guard on use. Only the
    * reviewed union is admitted; unknown dependency names still fail closed. */
   static const char *omitted[]={"libEGL.so.1","libGLESv2.so.1","libc.so.3","libcpp.so.4","libicudata.so.49","libicui18n.so.49","libicuuc.so.49","libm.so.2","libpps.so.1","libz.so.2"
#ifdef SS_COMPAT_QT_QNX_PLUGIN
,"libscreen.so.1","libQt5DBus.so.5"
#endif
#ifdef SS_COMPAT_QML_API
,"libsocket.so.3" /* Observed dependency name only; no socket service is supplied. */
#ifdef SS_COMPAT_GNU_STREAMS
,"libsyncscan-stream-api.so.1"
#endif
#endif
};unsigned k;
   for(k=0;k<sizeof(omitted)/sizeof(omitted[0]);k++)if(!strcmp(name,omitted[k]))break;
   if(k==sizeof(omitted)/sizeof(omitted[0])){text(name);fail("unreviewed component dependency");}
#ifdef SS_COMPAT_GNU_STREAMS
   if(!strcmp(name,"libcpp.so.4")){int provider=module_index("libsyncscan-cxx-streams.so.1");if(provider<0)fail("reviewed free stream provider absent");module_visit((unsigned)provider);}
#endif
   text("SS_COMPONENT_DEPENDENCY_NOT_LOADED:");text(name);text("\n");
#else
   /* These names describe independently implemented export bindings,
            * not an assertion that the original libraries were loaded. */
   if(strcmp(name,"libc.so.3")&&strcmp(name,"libscreen.so.1")
#ifdef SS_COMPAT_CXX
      /* Exact independently implemented binding namespace. Not libcpp.so.4,
       * an exception unwinder or a claim of a loaded proprietary C++ library. */
      &&strcmp(name,"libsyncscan-cxx.so.1")
#ifdef SS_COMPAT_GNU_STREAMS
      &&strcmp(name,"libsyncscan-stream-api.so.1")
#endif
#endif
#ifdef SS_COMPAT_THREADS
      &&strcmp(name,"libsyncscan-lab.so.1")
#endif
     ) {text(name);fail("missing module dependency");}
#endif
  }else module_visit((unsigned)n);
 }
 m->visited=2;
#ifdef SS_COMPAT_QT_MODULE_INIT
 order[order_count++]=i; /* Both reviewed objects are DSOs, including primary. */
#else
 if(i)order[order_count++]=i;
#endif
}
static void modules_load(void){unsigned i,j,k,count=2;const char *names[MODULE_LIMIT-1]={"libssmiddle.so.1","libssleaf.so.1"};
#ifdef SS_COMPAT_MODULE_TABLE
 /* Private exact-owned-image input. No filesystem search or device result can
  * supply execution authority. Every source has a fixed disjoint staging slot;
  * names and biases are checked before any image is read. */
 struct owned_module {u32 source,size,bias,reserved;char name[64];};
 const u32 *header=(const u32 *)0x81fff200;
 const struct owned_module *rows=(const struct owned_module *)(header+4);
 u32 addresses[MODULE_LIMIT-1],biases[MODULE_LIMIT-1],sizes[MODULE_LIMIT-1],limit=SS_IMAGE_LIMIT;
 if(header[0]!=0x31504d53||header[1]!=1)fail("module table header");
 count=header[2];if(!count||count>=MODULE_LIMIT||header[3]!=16+count*80)fail("module table count");
 for(i=0;i<count;i++){unsigned n;const struct owned_module *row=rows+i;
  if(row->reserved||row->source!=0x88000000+i*0x800000||row->size<52||row->size>limit)fail("module table source");
  if((row->bias&0xffff)||row->bias<0x100000||row->bias>=SS_PROCESS_END)fail("module table bias");
  for(n=0;n<64&&row->name[n];n++){unsigned char c=row->name[n];if(!((c>='a'&&c<='z')||(c>='A'&&c<='Z')||(c>='0'&&c<='9')||c=='_'||c=='-'||c=='.'))fail("module table name");}
  if(!n||n==64||!strcmp(row->name,".")||!strcmp(row->name,".."))fail("module table name");
  for(j=0;j<i;j++)if(!strcmp(names[j],row->name))fail("duplicate module name");
  names[i]=row->name;addresses[i]=row->source;biases[i]=row->bias;sizes[i]=row->size;
 }
#else
#ifdef SS_COMPAT_LARGE_LOADER
 u32 addresses[2]={0x88000000,0x88800000},biases[2]={0x400000,0x1800000},limit=SS_IMAGE_LIMIT;
#else
 u32 addresses[2]={0x82400000,0x82600000},biases[2]={0x200000,0x280000},limit=131072;
#endif
 u32 sizes[2]={*(volatile u32 *)0x81fff100,*(volatile u32 *)0x81fff104};
#endif
#ifdef SS_COMPAT_QTGUI_API
 module_save(0,"libQt5Core.so.5");
 if(!soname||strcmp(module_string(modules,soname),"libQt5Core.so.5"))fail("primary reviewed QtCore soname");
#else
 module_save(0,"SyncScan");
#endif
 module_count=1;
 for(i=0;i<count;i++){if(!sizes[i])continue;if(sizes[i]>limit)fail("module image limit");parse_image((const unsigned char *)addresses[i],sizes[i],biases[i]);if(image_type!=3)fail("dependency must be shared object");module_save(module_count,names[i]);module_count++;}
 for(i=1;i<module_count;i++){struct module *m=modules+i;
#ifdef SS_COMPAT_QT_QNX_PLUGIN
 /* ELF SONAME is optional. Exact reviewed resident plugin only; no wildcard
  * module/path admission and no proprietary DLL loading authority. */
 if(!m->soname&&!strcmp(m->name,"libqqnx.so"))continue;
#endif
 if(!m->soname||strcmp(module_string(m,m->soname),m->name))fail("dependency soname mismatch");}
 for(i=0;i<module_count;i++)for(j=i+1;j<module_count;j++)for(k=0;k<modules[i].count;k++){unsigned n;for(n=0;n<modules[j].count;n++)if(modules[i].segments[k].address<modules[j].segments[n].address+modules[j].segments[n].size&&modules[j].segments[n].address<modules[i].segments[k].address+modules[i].segments[k].size)fail("module segment overlap");}
#ifdef SS_COMPAT_QTGUI_API
 for(i=0;i<module_count;i++)module_visit(i);
#else
 module_visit(0);
#endif
 for(i=0;i<module_count;i++){module_select(i);
#ifdef SS_COMPAT_QTQUICK_API
 text("SS_QUICK_LINK_MODULE_ENTER:");text(modules[i].name);text("\n");
#endif
 link_image();
#ifdef SS_COMPAT_QTQUICK_API
 text("SS_QUICK_LINK_MODULE_RETURN:");text(modules[i].name);text("\n");
#endif
 }
 module_select(0);text("SS_COMPAT_MODULES_LINKED\n");
#ifdef SS_COMPAT_RELOCATION_CACHE
 text("SS_RELOCATION_CACHE_HITS:");hex32(relocation_cache_hits);text(" MISSES:");hex32(relocation_cache_misses);text("\n");
#endif
}
static void module_call(unsigned index,u32 fn){if(!fn)return;if(!module_loaded(modules+index,fn&~1u,1,1))fail("module lifecycle address");((void(*)(void))fn)();}
static void module_array(unsigned index,u32 address,u32 bytes,int reverse){struct module *m=modules+index;u32 i;if(!bytes)return;if(bytes%4||bytes>512||!module_loaded(m,address,bytes,4))fail("module lifecycle array");for(i=0;i<bytes/4;i++){u32 n=reverse?bytes/4-i-1:i;module_call(index,((u32 *)address)[n]);}}
static void module_complete(unsigned i){struct module *m=modules+i;if(m->initialized||completed_count==MODULE_LIMIT-1)fail("module completion state");m->initializing=0;m->initialized=1;completed[completed_count++]=i;}
static void module_initializers(void){unsigned j;if(modules_ready)fail("module initialization repeated");modules_ready=1;for(j=0;j<order_count;j++){unsigned i=order[j];struct module *m=modules+i;if(m->initialized)continue;m->initializing=1;
#ifdef SS_COMPAT_QT_MODULE_INIT
 text("SS_ORIGINAL_QT_MODULE_INIT_ENTER:");text(m->name);text("\n");
#endif
 module_call(i,m->init);module_array(i,m->init_array,m->init_bytes,0);module_complete(i);
#ifdef SS_COMPAT_QT_MODULE_INIT
 text("SS_ORIGINAL_QT_MODULE_INIT_RETURN:");text(m->name);text("\n");
#endif
}modules[0].initialized=1;module_select(0);}
static void module_finalizers(void){unsigned j;if(!modules_ready)fail("module finalization before initialization");modules_stopping=1;for(j=completed_count;j;j--){unsigned i=completed[j-1];struct module *m=modules+i;
#ifdef SS_COMPAT_QT_MODULE_INIT
 text("SS_ORIGINAL_QT_MODULE_FINI_ENTER:");text(m->name);text("\n");
#endif
 module_array(i,m->fini_array,m->fini_bytes,1);module_call(i,m->fini);m->initialized=0;
#ifdef SS_COMPAT_QT_MODULE_INIT
 text("SS_ORIGINAL_QT_MODULE_FINI_RETURN:");text(m->name);text("\n");
#endif
}modules[0].initialized=0;modules_ready=0;}
#ifdef SS_COMPAT_DLOPEN
#include "dl.c"
#endif
