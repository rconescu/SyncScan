/* Owned public-ABI caller of reviewed original QtQml, not a Ford program.
 * No vendor SDK headers or network request, file import or external script. */
#ifdef SS_COMPAT_QML_JAVASCRIPT
#include "qtqml_javascript.c"
#endif
static void ss_qtqml_apis(void){
#ifdef SS_COMPAT_IEEE_NAN
 {volatile double value=ss_native_nan.binary64;uint64_t bits;memcpy(&bits,(const void *)&ss_native_nan.binary64,8);
 if(value==value||((bits>>52)&0x7ff)!=0x7ff||!(bits&((uint64_t)1<<51))||!(bits&(((uint64_t)1<<52)-1)))fail("Actual native quiet NaN value");
 text("SS_NATIVE_IEEE_BINARY64_QUIET_NAN_PASS\n");}
#endif
#ifdef SS_COMPAT_NATIVE_TIMEZONE
 ss_native_timezone=17;ss_native_daylight=1;ss_native_tzset();
 if(ss_native_timezone||ss_native_daylight||strcmp(ss_native_tzname[0],"GMT")||strcmp(ss_native_tzname[1],"GMT"))fail("Actual native timezone initialization");
 text("SS_ACTUAL_FREE_NATIVE_TIMEZONE_INITIALIZATION_PASS\n");
 {static const struct {u32 time;int sec,min,hour,mday,mon,year,wday,yday;} vectors[]={
  {0,0,0,0,1,0,70,4,0},{951782400,0,0,0,29,1,100,2,59},{2147483647,7,14,3,19,0,138,2,18}};
  struct {u32 before;struct ss_native_tm value;u32 after;} guarded;unsigned k;
  for(k=0;k<3;k++){u32 t=vectors[k].time;guarded.before=0x746d3031;guarded.after=0x746d3032;
   if(ss_native_localtime_r(&t,&guarded.value)!=&guarded.value||guarded.before!=0x746d3031||guarded.after!=0x746d3032)fail("Native calendar guarded storage");
   if(guarded.value.sec!=vectors[k].sec||guarded.value.min!=vectors[k].min||guarded.value.hour!=vectors[k].hour||guarded.value.mday!=vectors[k].mday||guarded.value.mon!=vectors[k].mon||guarded.value.year!=vectors[k].year||guarded.value.wday!=vectors[k].wday||guarded.value.yday!=vectors[k].yday||guarded.value.isdst||guarded.value.gmtoff||strcmp(guarded.value.zone,"GMT"))fail("Actual native calendar vector");
   if(ss_native_gmtime_r(&t,&guarded.value)!=&guarded.value)fail("Actual native GMT conversion");
   if(ss_native_mktime(&guarded.value)!=(long)t||guarded.before!=0x746d3031||guarded.after!=0x746d3032)fail("Actual native calendar roundtrip");
  }
  {u32 t=0xffffffffu;memset(&guarded.value,0x6a,sizeof(guarded.value));if(ss_native_localtime_r(&t,&guarded.value)||*__get_errno_ptr()!=79||guarded.value.sec!=0x6a6a6a6a)fail("Native calendar range refusal");}
  if(ss_native_localtime_r((void *)0x60000000,&guarded.value)||*__get_errno_ptr()!=14)fail("Native calendar invalid source refusal");
  guarded.value=(struct ss_native_tm){0};guarded.value.year=70;guarded.value.mday=32;guarded.value.isdst=-1;
  if(ss_native_mktime(&guarded.value)!=2678400||guarded.value.mon!=1||guarded.value.mday!=1||guarded.value.yday!=31||guarded.value.wday!=0)fail("Native calendar normalization");
  guarded.value.year=2147483647;if(ss_native_mktime(&guarded.value)!=-1||*__get_errno_ptr()!=79||guarded.value.year!=2147483647)fail("Native calendar extreme-year refusal");
  text("SS_ACTUAL_FREE_NATIVE_CALENDAR_GUARDED_VECTORS_PASS\n");}

 {u32 guarded[3]={0x73656331,0,0x73656332};long t=ss_reference_time(&guarded[1]),again=ss_reference_time(0);
  if(t<946684800||t!=guarded[1]||again<t||again-t>2||guarded[0]!=0x73656331||guarded[2]!=0x73656332)fail("Actual native reference time storage/value");
  if(ss_reference_time((void *)0x60000000)!=-1||*__get_errno_ptr()!=14)fail("Native time invalid storage refusal");
  text("SS_ACTUAL_NATIVE_REFERENCE_TIME_VALUE_STORAGE_PASS\n");}

#endif
 void (*app_construct)(void *,int *,char **,int)=(void *)exported("_ZN16QCoreApplicationC1ERiPPci");
 void (*app_destroy)(void *)=(void *)exported("_ZN16QCoreApplicationD1Ev");
 void (*engine_construct)(void *,void *)=(void *)exported("_ZN10QQmlEngineC1EP7QObject");
 void (*engine_destroy)(void *)=(void *)exported("_ZN10QQmlEngineD1Ev");
 void *app=calloc(1,2048),*engine=calloc(1,4096);char name[]="SyncScan-original-QML-engine-lab";char *argv[]={name,0};int argc=1;unsigned i;
 if(!app||!engine)fail("Original QML caller storage");memset((char *)engine+2048,0x6d,2048);
#ifdef SS_COMPAT_ANON_MAPS
 unsigned maps_before=ss_map_live;
#endif
 text("SS_ORIGINAL_QML_CORE_APPLICATION_ENTER\n");app_construct(app,&argc,argv,0x050603);
 text("SS_ORIGINAL_QQMLENGINE_CONSTRUCTOR_ENTER\n");engine_construct(engine,0);text("SS_ORIGINAL_QQMLENGINE_CONSTRUCTOR_RETURN\n");
 for(i=2048;i<4096;i++)if(((unsigned char *)engine)[i]!=0x6d)fail("Original QML engine opaque bound");
#ifdef SS_COMPAT_QML_JAVASCRIPT
 ss_qtqml_javascript(engine);
#endif
 engine_destroy(engine);free(engine);app_destroy(app);free(app);
#ifdef SS_COMPAT_ANON_MAPS
 if(ss_map_live!=maps_before)fail("Original QML mapping reclamation");
 printf("SS_ORIGINAL_QML_MAPPED_PAGES_BEFORE:%u AFTER:%u PEAK:%u\n",maps_before,ss_map_live,ss_map_peak);
#endif
 text("SS_ORIGINAL_QQMLENGINE_CONSTRUCT_DESTROY_PASS\n");
}
