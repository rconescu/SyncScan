/* Own real FIFO/readiness caller; no QNX pipe manager or native fd ABI claim. */
#include "pipes_api.h"
extern int puts(const char *),read(int,void *,unsigned),write(int,const void *,unsigned),close(int),fcntl(int,int,...),*__get_errno_ptr(void),sched_yield(void);
extern int pthread_create(unsigned *,const void *,void *(*)(void *),void *),pthread_join(unsigned,void **);
extern int clock_gettime(int,void *);
static int descriptors[2],started;static const int readonly_pair[2]={0};
static void sets(unsigned *set,int fd){unsigned i;for(i=0;i<32;i++)set[i]=0;set[(unsigned)fd>>5]|=1u<<((unsigned)fd&31);}
static void *consumer(void *arg){unsigned total=0,i,set[32];unsigned char bytes[73];int n;(void)arg;
 while(total<4096){struct ss_timeval timeout={0,100000};sets(set,descriptors[0]);
  if(select(descriptors[0]+1,set,0,0,&timeout)!=1||!(set[(unsigned)descriptors[0]>>5]&(1u<<((unsigned)descriptors[0]&31))))return (void *)1;
  n=read(descriptors[0],bytes,sizeof(bytes));if(n<=0)return (void *)2;for(i=0;i<(unsigned)n;i++)if(bytes[i]!=(unsigned char)(total+i))return (void *)3;total+=(unsigned)n;
 }{unsigned char last;int n=read(descriptors[0],&last,1);if(n!=0)return (void *)4;}return 0;
}
static void *old_reader(void *arg){unsigned char byte;int r;started=1;r=read((int)arg,&byte,1);return r==-1&&*__get_errno_ptr()==9?0:(void *)1;}
static void *old_selector(void *arg){unsigned set[32];struct ss_timeval timeout={0,500000};int r;sets(set,(int)arg);started=1;r=select((int)arg+1,set,0,0,&timeout);return r==-1&&*__get_errno_ptr()==9?0:(void *)1;}
int main(void){unsigned thread,i,total,set[32];unsigned char data[1024],out[1024];void *result;int pair[2],old;struct ss_timeval poll={0,0};
 for(i=0;i<1024;i++)data[i]=(unsigned char)i;
 if(pipe(descriptors)||descriptors[0]!=3||descriptors[1]!=4||fcntl(descriptors[0],SS_F_GETFL)!=0||fcntl(descriptors[1],SS_F_GETFL)!=1)return 1;
 if(fcntl(descriptors[0],SS_F_SETFL,SS_O_NONBLOCK)||read(descriptors[0],out,1)!=-1||*__get_errno_ptr()!=11||fcntl(descriptors[0],SS_F_SETFL,0))return 2;
 sets(set,descriptors[0]);if(select(descriptors[0]+1,set,0,0,&poll)||set[0])return 3;
 if(fcntl(descriptors[0],SS_F_GETFD)||fcntl(descriptors[0],SS_F_SETFD,1)||fcntl(descriptors[0],SS_F_GETFD)!=1)return 4;
 if(pthread_create(&thread,0,consumer,0))return 5;
 for(total=0;total<4096;){unsigned n=4096-total;if(n>257)n=257;for(i=0;i<n;i++)data[i]=(unsigned char)(total+i);old=write(descriptors[1],data,n);if(old<=0)return 6;total+=(unsigned)old;}
 if(close(descriptors[1])||pthread_join(thread,&result)||result)return 7;
 sets(set,descriptors[0]);if(select(descriptors[0]+1,set,0,0,&poll)!=1||close(descriptors[0]))return 8;
 if(pipe(pair)||fcntl(pair[1],SS_F_SETFL,SS_O_NONBLOCK)||write(pair[1],data,1000)!=1000||write(pair[1],data,32)!=-1||*__get_errno_ptr()!=11||read(pair[0],out,1024)!=1000)return 9;
 if(close(pair[0])||write(pair[1],data,1)!=-1||*__get_errno_ptr()!=32||close(pair[1]))return 10;
 if(pipe((void *)readonly_pair)!=-1||*__get_errno_ptr()!=14)return 11;
 for(i=0;i<2;i++){if(pipe(pair))return 12;old=pair[0];started=0;if(pthread_create(&thread,0,i?old_selector:old_reader,(void *)old))return 13;while(!started)sched_yield();
  if(close(pair[0])||close(pair[1])||pipe(pair)||pair[0]!=old||write(pair[1],data,1)!=1||pthread_join(thread,&result)||result||close(pair[0])||close(pair[1]))return 14;}
 {int pairs[9][2];for(i=0;i<8;i++)if(pipe(pairs[i]))return 15;if(pipe(pairs[8])!=-1||*__get_errno_ptr()!=23)return 16;for(i=0;i<8;i++)if(close(pairs[i][0])||close(pairs[i][1]))return 17;}
 {struct {unsigned sec;int ns;} before,after;struct ss_timeval timeout={0,5000};unsigned elapsed;if(clock_gettime(2,&before)||select(0,0,0,0,&timeout)||clock_gettime(2,&after))return 18;elapsed=(after.sec-before.sec)*1000000000u+(unsigned)after.ns-(unsigned)before.ns;if(elapsed<5000000u)return 19;}
 sets(set,31);if(select(32,set,0,0,&poll)!=-1||*__get_errno_ptr()!=9||select(1025,0,0,0,&poll)!=-1||*__get_errno_ptr()!=22)return 20;
 puts("SS_ARM_REAL_PIPE_FIFO_BLOCKING_SELECT_EOF_ATOMICITY_GENERATION_TIMEOUT_PASS");return 0;
}
