/* Real minimum-duration contract; no assumption about physical APIM latency. */
#include "services.h"
typedef __UINT64_TYPE__ uint64_t;int printf(const char *,...);
int main(void){struct ss_timespec a,b;uint64_t shortest=~(uint64_t)0,duration;
 for(unsigned i=0;i<32;i++){if(clock_gettime(2,&a)||delay(1)||clock_gettime(2,&b))return 1;duration=((uint64_t)b.tv_sec-a.tv_sec)*1000000000u+b.tv_nsec-a.tv_nsec;if(duration<shortest)shortest=duration;}
 printf("SS_ARM_DELAY_OBSERVED_MIN_NS:%llu\n",(unsigned long long)shortest);
 if(shortest<1000000)return 42;
 printf("SS_ARM_DEFAULT_DELAY_REAL_COUNTER_MINIMUM_32_CALLS_PASS\n");return 0;
}
