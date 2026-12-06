/* Narrow primitive-value time adapter to the actual free newlib timezone code.
 * Private environment is empty: POSIX/newlib's documented default is GMT.
 * No native/QNX tm structure or host timezone data crosses this boundary.
 */
#include <time.h>
#include <stdlib.h>
#include <string.h>
extern long _timezone;
extern int _daylight;
extern char *_tzname[2];
static unsigned initializations;
int ss_free_timezone_initialize(void){if(getenv("TZ"))return -1;tzset();initializations++;return 0;}
long ss_free_timezone_offset(void){return _timezone;}
int ss_free_timezone_daylight(void){return _daylight;}
const char *ss_free_timezone_name(unsigned index){return index<2?_tzname[index]:0;}
int ss_free_timezone_probe(void){unsigned before=initializations;_timezone=17;_daylight=1;_tzname[0]="OWN-INVALID";_tzname[1]="OWN-INVALID";
 if(ss_free_timezone_initialize()||initializations!=before+1||_timezone||_daylight||strcmp(_tzname[0],"GMT")||strcmp(_tzname[1],"GMT"))return 1;
 return 0;
}
int ss_free_calendar_convert(long seconds,int local,int *out){time_t t=(time_t)seconds;struct tm result,*p;
 if(!out||seconds<0||ss_free_timezone_initialize())return -1;
 p=local?localtime_r(&t,&result):gmtime_r(&t,&result);if(!p)return -1;
 out[0]=result.tm_sec;out[1]=result.tm_min;out[2]=result.tm_hour;out[3]=result.tm_mday;out[4]=result.tm_mon;out[5]=result.tm_year;out[6]=result.tm_wday;out[7]=result.tm_yday;out[8]=result.tm_isdst;return 0;
}
int ss_free_calendar_mktime(int *fields,long *seconds){struct tm value;time_t result;
 if(!fields||!seconds||ss_free_timezone_initialize())return -1;
 value=(struct tm){0};value.tm_sec=fields[0];value.tm_min=fields[1];value.tm_hour=fields[2];value.tm_mday=fields[3];value.tm_mon=fields[4];value.tm_year=fields[5];value.tm_wday=fields[6];value.tm_yday=fields[7];value.tm_isdst=fields[8];
 result=mktime(&value);if(result<0||result>2147483647)return -1;
 fields[0]=value.tm_sec;fields[1]=value.tm_min;fields[2]=value.tm_hour;fields[3]=value.tm_mday;fields[4]=value.tm_mon;fields[5]=value.tm_year;fields[6]=value.tm_wday;fields[7]=value.tm_yday;fields[8]=value.tm_isdst;*seconds=(long)result;return 0;
}
