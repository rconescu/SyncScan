/* Independently authored caller of documented timing APIs. ARM32 layout is
 * checked against the retained Qt QElapsedTimer call, not a copied SDK header.
 * This is a single-thread compatibility test, never QNX/Qt execution evidence. */
#include <stdint.h>
extern __PTRDIFF_TYPE__ write(int,const void *,__SIZE_TYPE__);
struct own_timespec {uint32_t tv_sec;int32_t tv_nsec;};
int clock_gettime(int,struct own_timespec *);
int clock_getres(int,struct own_timespec *);
int nanosleep(const struct own_timespec *,struct own_timespec *);
int *__get_errno_ptr(void);
#define REQUIRE(x,n) do{if(!(x))return n;}while(0)
static uint64_t ns(struct own_timespec t){return (uint64_t)t.tv_sec*1000000000u+(uint32_t)t.tv_nsec;}
int main(void){
 struct {uint32_t before;struct own_timespec time;uint32_t after;} guarded={0x1234,{0,0},0x5678};
 struct own_timespec resolution,start,end,request={0,20000000},remaining={11,22};uint64_t elapsed;unsigned i;
 REQUIRE(sizeof(struct own_timespec)==8,10);
 REQUIRE(clock_gettime(2,&guarded.time)==0&&guarded.time.tv_nsec>=0&&guarded.time.tv_nsec<1000000000,11);
 REQUIRE(guarded.before==0x1234&&guarded.after==0x5678,12);
 REQUIRE(clock_getres(2,&resolution)==0&&resolution.tv_sec==0&&resolution.tv_nsec>0&&resolution.tv_nsec<=1000000,13);
 REQUIRE(clock_gettime(2,&start)==0&&nanosleep(&request,&remaining)==0&&clock_gettime(2,&end)==0,14);
 elapsed=ns(end)-ns(start);REQUIRE(elapsed>=20000000&&elapsed<1000000000,15);REQUIRE(remaining.tv_sec==0&&remaining.tv_nsec==0,16);
 for(i=0;i<100;i++){start=end;REQUIRE(clock_gettime(2,&end)==0&&ns(end)>=ns(start),17);}
 guarded.time=(struct own_timespec){123,456};
 REQUIRE(clock_gettime(99,&guarded.time)==-1&&*__get_errno_ptr()==22,18);
 REQUIRE(guarded.time.tv_sec==123&&guarded.time.tv_nsec==456,19);
 REQUIRE(clock_gettime(0,&guarded.time)==-1&&*__get_errno_ptr()==48,20); /* No invented wall clock. */
 REQUIRE(clock_gettime(2,0)==-1&&*__get_errno_ptr()==14,21);
 request=(struct own_timespec){0,-1};REQUIRE(nanosleep(&request,0)==-1&&*__get_errno_ptr()==22,22);
 request=(struct own_timespec){0,1000000000};REQUIRE(nanosleep(&request,0)==-1&&*__get_errno_ptr()==22,23);
 request=(struct own_timespec){2,0};REQUIRE(nanosleep(&request,0)==-1&&*__get_errno_ptr()==48,24);
 REQUIRE(clock_getres(99,&resolution)==-1&&*__get_errno_ptr()==22,25);
 request=(struct own_timespec){0,0};REQUIRE(nanosleep(&request,&request)==0&&request.tv_sec==0&&request.tv_nsec==0,26);
 #define MESSAGE "SS_COMPAT_REAL_MONOTONIC_TIME_AND_BOUNDED_SLEEP_PASS\n"
 REQUIRE(write(1,MESSAGE,sizeof(MESSAGE)-1)==sizeof(MESSAGE)-1,27);
 return 0;
}
