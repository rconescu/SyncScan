/* Called only after the reviewed free provider has been loaded/relocated. */
static uintptr_t ss_timezone_export(const char *name){uintptr_t p=module_symbol(name);if(!p)fail("reviewed free timezone provider absent");return p;}
static void ss_native_tzset(void){
 int (*initialize)(void)=(void *)ss_timezone_export("ss_free_timezone_initialize");
 long (*offset)(void)=(void *)ss_timezone_export("ss_free_timezone_offset");
 int (*daylight)(void)=(void *)ss_timezone_export("ss_free_timezone_daylight");
 const char *(*name)(unsigned)=(void *)ss_timezone_export("ss_free_timezone_name");
 const char *names[2];unsigned i,j;long actual_offset;int actual_daylight;
 if(!initialized||!environ||environ[0])fail("reference timezone requires empty guest environment");
 if(initialize())fail("free timezone initialization failed");
 actual_offset=offset();actual_daylight=daylight();
 for(i=0;i<2;i++){
  names[i]=name(i);if(!names[i])fail("free timezone name absent");
  for(j=0;j<32;j++){if(!ss_user_readable((u32)(names[i]+j),1))fail("free timezone name outside provider");if(!names[i][j])break;}
  if(j==32)fail("free timezone name bound");
 }
 /* Empty-environment reference policy, never a guessed APIM timezone. */
 if(actual_offset||actual_daylight||strcmp(names[0],"GMT")||strcmp(names[1],"GMT"))fail("free reference timezone mismatch");
 ss_native_timezone=actual_offset;ss_native_daylight=actual_daylight;ss_native_tzname[0]=names[0];ss_native_tzname[1]=names[1];
}
static struct ss_native_tm *ss_native_calendar(const u32 *input,struct ss_native_tm *output,int local){int fields[9];u32 seconds;struct ss_native_tm result;
 int (*convert)(long,int,int *)=(void *)ss_timezone_export("ss_free_calendar_convert");
 if(!input||((u32)input&3)||!ss_user_readable((u32)input,4)||!output||((u32)output&3)||!ss_user_writable((u32)output,sizeof(*output))){service_fail(14);return 0;}
 seconds=*input;if(seconds>2147483647u){service_fail(79);return 0;}
 ss_native_tzset();if(convert((long)seconds,local,fields)){service_fail(79);return 0;}
 if(fields[0]<0||fields[0]>60||fields[1]<0||fields[1]>59||fields[2]<0||fields[2]>23||fields[3]<1||fields[3]>31||fields[4]<0||fields[4]>11||fields[5]<70||fields[5]>138||fields[6]<0||fields[6]>6||fields[7]<0||fields[7]>365||fields[8]!=0)fail("free calendar conversion range");
 result.sec=fields[0];result.min=fields[1];result.hour=fields[2];result.mday=fields[3];result.mon=fields[4];result.year=fields[5];result.wday=fields[6];result.yday=fields[7];result.isdst=fields[8];result.gmtoff=0;result.zone=ss_native_tzname[0];*output=result;return output;
}
static struct ss_native_tm *ss_native_localtime_r(const u32 *input,struct ss_native_tm *output){return ss_native_calendar(input,output,1);}
static struct ss_native_tm *ss_native_gmtime_r(const u32 *input,struct ss_native_tm *output){return ss_native_calendar(input,output,0);}
static long ss_native_mktime(struct ss_native_tm *value){int fields[9];long seconds;struct ss_native_tm result;
 int (*convert)(int *,long *)=(void *)ss_timezone_export("ss_free_calendar_mktime");
 if(!value||((u32)value&3)||!ss_user_readable((u32)value,sizeof(*value))||!ss_user_writable((u32)value,sizeof(*value))){service_fail(14);return -1;}
 /* Bounded normalization subset, avoiding unqualified extreme-year arithmetic. */
 if(value->year<69||value->year>139||value->mon< -24||value->mon>24||value->mday< -31||value->mday>62||value->hour< -48||value->hour>48||value->min< -120||value->min>120||value->sec< -120||value->sec>120||value->isdst< -1||value->isdst>1){service_fail(79);return -1;}
 fields[0]=value->sec;fields[1]=value->min;fields[2]=value->hour;fields[3]=value->mday;fields[4]=value->mon;fields[5]=value->year;fields[6]=value->wday;fields[7]=value->yday;fields[8]=value->isdst;
 ss_native_tzset();if(convert(fields,&seconds)){service_fail(79);return -1;}
 result.sec=fields[0];result.min=fields[1];result.hour=fields[2];result.mday=fields[3];result.mon=fields[4];result.year=fields[5];result.wday=fields[6];result.yday=fields[7];result.isdst=fields[8];result.gmtoff=0;result.zone=ss_native_tzname[0];*value=result;return seconds;
}
