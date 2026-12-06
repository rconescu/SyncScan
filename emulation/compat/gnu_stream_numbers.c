/* Owned boundary vectors for unchanged free compiler-rt numeric helpers. */
#include <stdint.h>
extern double __floatdidf(int64_t);
extern int64_t __fixdfdi(double);
extern int64_t __moddi3(int64_t,int64_t);
int ss_stream_number_probe(void){
 static const struct {int64_t value;uint64_t bits;} to_double[]={
 {0,0},{1,UINT64_C(0x3ff0000000000000)},{-1,UINT64_C(0xbff0000000000000)},
 {INT64_MAX,UINT64_C(0x43e0000000000000)},{INT64_MIN,UINT64_C(0xc3e0000000000000)},
 {INT64_C(9007199254740993),UINT64_C(0x4340000000000000)},
 {INT64_C(9007199254740995),UINT64_C(0x4340000000000002)},
 {INT64_C(4294967297),UINT64_C(0x41f0000000100000)}};
 static const struct {double value;int64_t expected;} to_integer[]={
 {0.0,0},{1.9,1},{-1.9,-1},{2147483648.25,INT64_C(2147483648)},
 {-1099511627775.25,-INT64_C(1099511627775)},
 {0x1p-1074,0},{-0x1p-1074,0},{-0x1p63,INT64_MIN}};
 static const struct {int64_t a,b,r;} remainder[]={
 {7,3,1},{-7,3,-1},{7,-3,1},{-7,-3,-1},{INT64_MIN,3,-2},
 {INT64_MAX,3,1},{INT64_C(5000000000),3,2},{-INT64_C(5000000000),3,-2}};
 unsigned i;
 for(i=0;i<sizeof(to_double)/sizeof(*to_double);i++){volatile int64_t x=to_double[i].value;union{double value;uint64_t bits;} result;result.value=__floatdidf(x);if(result.bits!=to_double[i].bits)return 1;}
 for(i=0;i<sizeof(to_integer)/sizeof(*to_integer);i++){volatile double x=to_integer[i].value;if(__fixdfdi(x)!=to_integer[i].expected)return 2;}
 for(i=0;i<sizeof(remainder)/sizeof(*remainder);i++){volatile int64_t a=remainder[i].a,b=remainder[i].b;if(__moddi3(a,b)!=remainder[i].r)return 3;}
 return 0;
}
#ifdef SS_FREE_NUMERIC_API
#include <stdlib.h>
#include <errno.h>
/* Same documented C value/pointer ABI; private errno crosses explicitly. */
double ss_free_strtod(const char *source,char **end,int *error){double result;errno=0;result=strtod(source,end);*error=errno;return result;}
#endif
#ifdef SS_FREE_MATH_API
#include <math.h>
#include <errno.h>
double ss_free_floor(double value,int *error){double result;errno=0;result=floor(value);*error=errno;return result;}
#endif
#ifdef SS_FREE_MATH_API
double ss_free_fmod(double left,double right,int *error){double result;errno=0;result=fmod(left,right);*error=errno;return result;}
#endif
#ifdef SS_FREE_MATH_API
double ss_free_fabs(double value,int *error){double result;errno=0;result=fabs(value);*error=errno;return result;}
float ss_free_sinf(float value,int *error){float result;errno=0;result=sinf(value);*error=errno;return result;}
float ss_free_cosf(float value,int *error){float result;errno=0;result=cosf(value);*error=errno;return result;}
#endif
