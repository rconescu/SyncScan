/* Owned caller of explicitly reviewed original open-source QtCore APIs.
 * Original module constructors remain disabled. Console class/event APIs are
 * explicit profiles; no GUI or Ford HMI claim.
 * Public5.6.3 QElapsedTimer storage: two qint64 fields; no vendor SDK used. */
#ifdef SS_COMPAT_QTCORE_STRINGS
/* Matching open-source Qt5.6.3 storage view, independently declared. */
struct ss_qt_string {void *data;};
struct ss_qt_array {int references,size;unsigned allocation;int offset;};
static unsigned ss_qt_live_bytes(void){Block *b;unsigned total=0;for(b=blocks;b;b=b->next)if(!b->free)total+=b->size;return total;}
static void ss_qt_strings(void){
 void (*products)(void *)=(void *)exported("_ZN12QLibraryInfo16licensedProductsEv");
 void (*decode)(void *,const char *,int)=(void *)exported("_ZN7QString15fromUtf8_helperEPKci");
 void (*encode)(void *,const void *)=(void *)exported("_ZN7QString13toUtf8_helperERKS_");
 const unsigned short *(*unicode)(const void *)=(void *)exported("_ZNK7QString5utf16Ev");
 void (*deallocate)(void *,unsigned,unsigned)=(void *)exported("_ZN10QArrayData10deallocateEPS_jj");
 const char input[]={0x41,(char)0xc3,(char)0xa9,(char)0xf0,(char)0x9d,(char)0x84,(char)0x9e,0};
 const unsigned short expected[]={0x41,0xe9,0xd834,0xdd1e,0};struct ss_qt_string product={0};unsigned baseline=ss_qt_live_bytes(),i;
 products(&product);if(!product.data)fail("Qt actual license product allocation");allocation(product.data);
 if(((struct ss_qt_array *)product.data)->size!=10)fail("Qt actual license product length");
 {const unsigned short *p=unicode(&product);const char *name="OpenSource";for(i=0;i<10;i++)if(p[i]!=(unsigned char)name[i])fail("Qt actual license product");if(p[10])fail("Qt actual license product terminator");}
 deallocate(product.data,2,4);text("SS_ORIGINAL_QT_LICENSED_PRODUCTS:OpenSource\n");
 for(i=0;i<32;i++){struct ss_qt_string string={0},bytes={0};struct ss_qt_array *header;const unsigned short *p;
  decode(&string,input,7);if(!string.data)fail("Qt actual UTF8 decode");allocation(string.data);header=string.data;
  if(header->size!=4)fail("Qt actual UTF16 surrogate length");p=unicode(&string);if(memcmp(p,expected,sizeof(expected)))fail("Qt actual UTF16 surrogate content");
  encode(&bytes,&string);if(!bytes.data)fail("Qt actual UTF8 encode");allocation(bytes.data);header=bytes.data;
  if(header->size!=7||header->offset<16||header->offset>128||memcmp((char *)bytes.data+header->offset,input,8))fail("Qt actual UTF8 round trip");
  deallocate(bytes.data,1,4);deallocate(string.data,2,4);
 }
 printf("SS_ORIGINAL_QT_STRING_LIVE_BYTES_BEFORE:%u AFTER:%u\n",baseline,ss_qt_live_bytes());if(ss_qt_live_bytes()!=baseline)fail("Qt actual string reclamation");
 text("SS_ORIGINAL_QT_STRING_ALLOCATION_UTF8_UTF16_SURROGATE_ROUNDTRIP_RECLAIM_PASS\n");
}
#endif
#ifdef SS_COMPAT_QTCORE_APPLICATION
static void ss_qt_application(void){
 void (*construct)(void *,int *,char **,int)=(void *)exported("_ZN16QCoreApplicationC1ERiPPci");
 void (*destroy)(void *)=(void *)exported("_ZN16QCoreApplicationD1Ev");
 void **self=(void *)exported("_ZN16QCoreApplication4selfE");
 void *application=calloc(1,1024);char name[]="SyncScan-native-Qt-lab";char *argv[]={name,0};int argc=1;char empty[]="",c_locale[]="C",unsupported_locale[]="unsupported.UTF-8";
 if(!environ||environ[0]||getenv("HOME")||getenv("LANG")||getenv("PATH")||getenv("")||getenv("a=b"))fail("explicit empty guest environment");
 {char cwd[2]={7,7};char *allocated=ss_process_getcwd(0,0);if(!allocated||strcmp(allocated,"/"))fail("private cwd allocation");free(allocated);
 if(ss_process_getcwd(cwd,1)||cwd[0]!=7||ss_process_getcwd(cwd,0)||ss_process_getcwd((void *)0x60000000,2)||ss_process_getcwd(cwd,2)!=cwd||strcmp(cwd,"/"))fail("private cwd range/refusal");}
 {unsigned untouched=0x1234;char missing[]="",path[]="/";if(ss_process_stat64(missing,&untouched)!=-1||*__get_errno_ptr()!=2||untouched!=0x1234||ss_process_stat64(path,&untouched)!=-1||*__get_errno_ptr()!=89||untouched!=0x1234)fail("stat64 explicit refusal");}
 {int pair[2];char byte=0;if(pipe(pair)||ss_native_pipe_fcntl(pair[0],3)!=0||ss_native_pipe_fcntl(pair[1],3)!=1||ss_native_pipe_fcntl(pair[0],2,1)||ss_pipe_fcntl(pair[0],SS_F_GETFD,0)!=1||ss_native_pipe_fcntl(pair[0],4,128)||ss_native_pipe_fcntl(pair[0],3)!=128)fail("native pipe command translation");
 if(read(pair[0],&byte,1)!=-1||*__get_errno_ptr()!=11||ss_native_pipe_fcntl(pair[0],4,8)!=-1||ss_native_pipe_fcntl(pair[0],3)!=128||ss_native_pipe_fcntl(pair[0],999)!=-1)fail("native pipe flags refusal/readiness");
 if(close(pair[0])||close(pair[1])||ss_native_pipe_fcntl(pair[0],3)!=-1||*__get_errno_ptr()!=9)fail("native pipe descriptor lifetime");}
 text("SS_OBSERVED_NATIVE_PIPE_FCNTL_TRANSLATION_REAL_NONBLOCK_CLOEXEC_PASS\n");
 if(ss_process_sysconf(91)!=1||ss_process_sysconf(-1)!=-1||*__get_errno_ptr()!=22)fail("reference CPU count and invalid sysconf");
 if(getuid()!=1||geteuid()!=1||getgid()!=1||getegid()!=1)fail("immutable guest identity");
 if(strcmp(ss_c_setlocale(63,0),"C")||strcmp(ss_c_setlocale(63,empty),"C")||strcmp(ss_c_setlocale(63,c_locale),"C"))fail("actual C locale selection");
 if(ss_c_setlocale(63,unsupported_locale)||ss_c_setlocale(-1,c_locale)||ss_c_setlocale(63,(void *)0x60000000)||strcmp(ss_c_setlocale(63,0),"C"))fail("C locale refusal/state preservation");
 {char path[]="/a/b/a";if(ss_component_strrchr(path,'a')!=path+5||ss_component_strrchr(path,0)!=path+6||ss_component_strrchr(path,'z')||ss_component_strrchr(path,'a'+256)!=path+5)fail("last character search");}
 {int error=0;char utf8[]="uTf_8",mime[]="MIME",iana[]="IANA",unknown[]="unimplemented";
 if(strcmp(ss_charset_standard_name(utf8,mime,&error),"UTF-8")||error||strcmp(ss_charset_standard_name(utf8,iana,&error),"UTF-8"))fail("actual UTF8 alias lookup");
 if(ss_charset_standard_name(unknown,mime,&error)||error!=16)fail("charset unsupported name");
 if(ss_charset_standard_name(utf8,mime,&error)||error!=16)fail("charset incoming error preserved");error=0;
 if(ss_charset_standard_name(utf8,unknown,&error)||error!=16)fail("charset unsupported standard");}
 text("SS_IMMUTABLE_GUEST_IDENTITY_C_LOCALE_SELECTION_REFUSAL_PASS\n");
 if(!application||*self)fail("Qt application initial state");text("SS_ORIGINAL_QTCORE_APPLICATION_CONSTRUCTOR_ENTER\n");
 construct(application,&argc,argv,0x050603);
 if(*self!=application)fail("Qt application actual instance");
#ifdef SS_COMPAT_QTCORE_EVENTS
 {void (*event_construct)(void *,int)=(void *)exported("_ZN6QEventC1ENS_4TypeE");
 void (*post)(void *,void *,int)=(void *)exported("_ZN16QCoreApplication9postEventEP7QObjectP6QEventi");
 void (*process)(unsigned)=(void *)exported("_ZN16QCoreApplication13processEventsE6QFlagsIN10QEventLoop17ProcessEventsFlagEE");
 Block *b;unsigned cycle,steady=0;for(cycle=0;cycle<16;cycle++){void *event=malloc(256);int live=0;unsigned i;if(!event)fail("owned Qt event allocation");memset(event,0x5a,256);event_construct(event,1000+(int)cycle);
 for(i=128;i<256;i++)if(((unsigned char *)event)[i]!=0x5a)fail("Qt event storage bound");
 text("SS_ORIGINAL_QT_POST_EVENT_ENTER\n");post(application,event,0);
 for(b=blocks;b;b=b->next)if((void *)(b+1)==event&&!b->free)live=1;if(!live)fail("Qt posted event ownership before dispatch");
 process(0);live=0;for(b=blocks;b;b=b->next)if((void *)(b+1)==event&&!b->free)live=1;
 if(live)fail("Qt actual posted-event dispatch did not consume event");
 if(!cycle)steady=ss_qt_live_bytes();else if(ss_qt_live_bytes()!=steady)fail("Qt repeated event allocation growth");}
 printf("SS_ORIGINAL_QT_EVENT_CYCLES:16 STEADY_LIVE_BYTES:%u\n",steady);
 text("SS_ORIGINAL_QT_POSTED_EVENT_REAL_DISPATCH_RECLAMATION_PASS\n");}
#endif
#ifdef SS_COMPAT_QTCORE_TIMER
 {void (*single_shot)(int,const void *,const char *)=(void *)exported("_ZN6QTimer10singleShotEiPK7QObjectPKc");
 int (*execute_loop)(void)=(void *)exported("_ZN16QCoreApplication4execEv");char quit_slot[]="1quit()";uint64_t start=clock_nanoseconds(),elapsed;
 text("SS_ORIGINAL_QT_TIMER_EVENTLOOP_ENTER\n");single_shot(7,application,quit_slot);if(execute_loop())fail("Qt event loop result");elapsed=clock_nanoseconds()-start;
 if(elapsed<7000000||elapsed>1000000000)fail("Qt actual timer deadline");
 printf("SS_ORIGINAL_QT_TIMER_ACTUAL_NANOSECONDS:%llu\n",(unsigned long long)elapsed);
 text("SS_ORIGINAL_QT_TIMER_EVENTLOOP_METAOBJECT_QUIT_PASS\n");}
#endif
 destroy(application);if(*self)fail("Qt application instance teardown");free(application);
 text("SS_ORIGINAL_QTCORE_APPLICATION_CONSTRUCT_DESTROY_PASS\n");
}
#endif
#ifdef SS_COMPAT_QTGUI_API
#include "qtgui_api.c"
#endif
#ifdef SS_COMPAT_QTGL_API
#include "qtgl_api.c"
#endif
#ifdef SS_COMPAT_QML_API
#include "qtqml_api.c"
#endif
static void ss_qtcore_apis(void){const char *(*version)(void)=(void *)exported("qVersion");
 unsigned short (*checksum)(const char *,unsigned)=(void *)exported("_Z9qChecksumPKcj");
 void (*start_timer)(void *)=(void *)exported("_ZN13QElapsedTimer5startEv");
 int64_t (*nanoseconds)(const void *)=(void *)exported("_ZNK13QElapsedTimer12nsecsElapsedEv");
 int64_t (*milliseconds)(const void *)=(void *)exported("_ZNK13QElapsedTimer7elapsedEv");
 int (*monotonic)(void)=(void *)exported("_ZN13QElapsedTimer11isMonotonicEv");
 int64_t timer[2] __attribute__((aligned(8)))={0,0};int64_t ns,ms;char *argv[]={"reviewed-QtCore-API",0},*env[]={0};u32 aux[]={0,0};
 _init_libc(1,argv,env,aux,0);text("SS_ORIGINAL_QTCORE_API_ENTER\n");
 if(strcmp(version(),"5.6.3"))fail("original Qt version");
 if(checksum("123456789",9)!=0x906e||checksum("",0)!=0)fail("original Qt CRC16");
 if(!monotonic())fail("original Qt monotonic clock");start_timer(timer);if(delay(7))fail("Qt timing workload");ns=nanoseconds(timer);ms=milliseconds(timer);
 if(ns<7000000||ns>1000000000||ms<7||ms>1000)fail("original Qt native timer");
 printf("SS_ORIGINAL_QT_VERSION:%s CRC16:%04X NANOSECONDS:%lld MILLISECONDS:%lld\n",version(),(unsigned)checksum("123456789",9),(long long)ns,(long long)ms);
 text("SS_ORIGINAL_QTCORE_VERSION_CHECKSUM_NATIVE_TIMER_APIS_PASS\n");
#ifdef SS_COMPAT_QTCORE_STRINGS
 ss_qt_strings();
#endif
#if defined(SS_COMPAT_QTCORE_APPLICATION) && !defined(SS_COMPAT_QTGUI_APPLICATION) && !defined(SS_COMPAT_QML_API)
 ss_qt_application();
#endif
#ifdef SS_COMPAT_QTQUICK_API
 ss_qtgl_apis();
#elif defined(SS_COMPAT_QML_API)
 ss_qtqml_apis();
#elif defined(SS_COMPAT_QTGL_API)
 ss_qtgl_apis();
#elif defined(SS_COMPAT_QTGUI_API)
 ss_qtgui_apis();
#endif
 exit(0);
}
