#include "services.h"
extern int gettimeofday(void *,void *),puts(const char *);
int main(void){unsigned value[4]={0x55aa55aa,0,0,0x55aa55aa},later[2];__UINT64_TYPE__ first,second;struct ss_timespec pause={0,3000000};
 if(gettimeofday(value+1,0)){if(*__get_errno_ptr()!=89)return 41;puts("SS_REFERENCE_RTC_UNAVAILABLE_REFUSED");return 42;}
 if(value[0]!=0x55aa55aa||value[3]!=0x55aa55aa||value[1]<946684800||value[2]>=1000000)return 1;
 first=(__UINT64_TYPE__)value[1]*1000000+value[2];if(nanosleep(&pause,0)||gettimeofday(later,0))return 2;second=(__UINT64_TYPE__)later[0]*1000000+later[1];
 if(second<first+3000)return 3;
 if(gettimeofday((void *)0x60000000,0)!=-1||*__get_errno_ptr()!=14||gettimeofday((void *)((char *)value+1),0)!=-1||*__get_errno_ptr()!=14||gettimeofday(value+1,value)!=-1||*__get_errno_ptr()!=48)return 4;
 puts("SS_ARM_REFERENCE_UTC_CLOCK_REAL_SEED_COUNTER_ADVANCE_BOUNDS_REFUSALS_PASS");return 0;
}
