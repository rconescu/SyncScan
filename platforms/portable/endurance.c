#define _POSIX_C_SOURCE 200809L
#define _DARWIN_C_SOURCE
#include "syncscan/runtime.h"
#include <stdio.h>
#include <string.h>
#include <time.h>
#include <sys/resource.h>
#include <stdint.h>
#ifdef __linux__
#include <dirent.h>
#endif
static double mono(void){struct timespec t;if(clock_gettime(CLOCK_MONOTONIC,&t))return -1;return (double)t.tv_sec+t.tv_nsec/1e9;}
static unsigned long rss(void){
#ifdef __linux__
 FILE *f=fopen("/proc/self/status","r");char line[128];unsigned long n=0;if(!f)return 0;
 while(fgets(line,sizeof(line),f))if(sscanf(line,"VmRSS: %lu",&n)==1)break;
 fclose(f);return n*1024;
#else
 struct rusage r;if(getrusage(RUSAGE_SELF,&r))return 0;return (unsigned long)r.ru_maxrss;
#endif
}
static int descriptors(void){
#ifdef __linux__
 DIR *d=opendir("/proc/self/fd");struct dirent *e;int n=0;if(!d)return -1;
 while((e=readdir(d)))if(strcmp(e->d_name,".")&&strcmp(e->d_name,".."))n++;
 closedir(d);return n-1;
#else
 return -1;
#endif
}
/* Only this process's task list/children metadata is inspected. No arguments,
 * environments or other processes' files are read. PID values are not exported. */
static void process_counts(int *threads,int *children){
 *threads=-1;*children=-1;
#ifdef __linux__
 {DIR *d=opendir("/proc/self/task");struct dirent *e;unsigned long pids[256];size_t used=0;int count=0,valid=1;
  if(!d)return;
  while((e=readdir(d))){size_t i,len;char path[96];FILE *f;unsigned long pid;int result;
   if(!strcmp(e->d_name,".")||!strcmp(e->d_name,".."))continue;
   len=strlen(e->d_name);if(!len||len>20){valid=0;break;}
   for(i=0;i<len;i++)if(e->d_name[i]<'0'||e->d_name[i]>'9')break;
   if(i!=len||count>=256){valid=0;break;}count++;
   result=snprintf(path,sizeof(path),"/proc/self/task/%s/children",e->d_name);
   if(result<0||(size_t)result>=sizeof(path)){valid=0;break;}
   f=fopen(path,"r");if(!f){valid=0;break;}
   while((result=fscanf(f,"%lu",&pid))==1){
    for(i=0;i<used;i++)if(pids[i]==pid)break;
    if(i==used){if(used==256){valid=0;break;}pids[used++]=pid;}
   }
   if(result!=EOF||ferror(f))valid=0;
   fclose(f);if(!valid)break;
  }
  closedir(d);if(valid&&count>0){*threads=count;*children=(int)used;}
 }
#endif
}
/* The source is our own bounded production snapshot, not arbitrary JSON. Require
 * one exact field, decimal digits, a JSON delimiter and checked arithmetic. */
static int provider_count(const char *snapshot,size_t size,uint64_t *out){
 const char marker[]="\"provider_exchanges\":";const char *p,*end;uint64_t value=0;unsigned digits=0;
 if(!snapshot||!out||!size||size>=16384)return 0;
 p=strstr(snapshot,marker);if(!p)return 0;p+=sizeof(marker)-1;end=snapshot+size;
 if(strstr(p,marker))return 0;
 while(p<end&&*p>='0'&&*p<='9'){unsigned digit=(unsigned)(*p-'0');if(value>(UINT64_MAX-digit)/10)return 0;value=value*10+digit;p++;digits++;}
 if(!digits||p>=end||(*p!=','&&*p!='}'))return 0;
 *out=value;return 1;
}
int ss_endurance_run(ss_app *app,unsigned seconds){
 struct timespec pause={0,10000000};struct rusage before,after;
 double start,now,elapsed,cpu,cpu_limit,decoder_start,decoder_ns;volatile double decoder_checksum=0;
 unsigned ticks=0,errors=0,menu_cycles=0,i;unsigned long initial,final,peak;
 int fd_before,fd_after,threads_before,threads_after,threads_peak,children_before,children_after,children_peak;
 char state[16384];size_t bytes;uint64_t exchanges_before=0,exchanges_after=0,exchanges=0;
 const uint8_t rpm[]={0x41,0x0c,0x1a,0xf8};double decoded=0;
 if(!app||seconds<1||seconds>3600||ss_runtime_internet_enabled())return 64;
 (void)ss_app_scenario(app,SS_PARKED);if(ss_app_step(app,1)!=SS_COMPLETE)return 65;
 decoder_start=mono();if(decoder_start<0)return 65;
 for(i=0;i<100000;i++){if(ss_pid_decode(rpm,sizeof(rpm),&decoded)!=SS_COMPLETE)return 65;decoder_checksum+=decoded;}
 now=mono();if(now<decoder_start||decoder_checksum!=172600000.0)return 65;
 decoder_ns=(now-decoder_start)*1e9/100000.0;
 bytes=ss_app_snapshot(app,state,sizeof(state));if(!provider_count(state,bytes,&exchanges_before))return 65;
 initial=rss();peak=initial;fd_before=descriptors();process_counts(&threads_before,&children_before);threads_peak=threads_before;children_peak=children_before;
 if(getrusage(RUSAGE_SELF,&before))return 65;
 start=mono();if(start<0)return 65;
 do{
  if(ss_app_step(app,1)!=SS_COMPLETE)errors++;
  ticks++;
  if(ticks%100==0){unsigned m;unsigned long current=rss();int thread_count,child_count;if(current>peak)peak=current;
   process_counts(&thread_count,&child_count);if(thread_count>threads_peak)threads_peak=thread_count;if(child_count>children_peak)children_peak=child_count;
#ifdef __linux__
   if(thread_count<0||child_count<0)errors++;
#endif
   (void)ss_app_scenario(app,SS_PARKED);
   for(m=0;m<SS_MENU_COUNT;m++)if(ss_app_navigate(app,(int)m)!=SS_COMPLETE)errors++;
   menu_cycles++;(void)ss_app_navigate(app,SS_GAUGES);
   if(!ss_app_snapshot(app,state,sizeof(state)))errors++;
  }
  nanosleep(&pause,NULL);now=mono();if(now<start)return 65;
 }while(now-start<seconds);
 elapsed=now-start;final=rss();if(final>peak)peak=final;fd_after=descriptors();process_counts(&threads_after,&children_after);
 if(threads_after>threads_peak)threads_peak=threads_after;
 if(children_after>children_peak)children_peak=children_after;
 if(getrusage(RUSAGE_SELF,&after))return 65;
 cpu=after.ru_utime.tv_sec+after.ru_utime.tv_usec/1e6+after.ru_stime.tv_sec+after.ru_stime.tv_usec/1e6-before.ru_utime.tv_sec-before.ru_utime.tv_usec/1e6-before.ru_stime.tv_sec-before.ru_stime.tv_usec/1e6;
 cpu_limit=elapsed*0.5+1.0;
 bytes=ss_app_snapshot(app,state,sizeof(state));
 if(!provider_count(state,bytes,&exchanges_after)||exchanges_after<exchanges_before)errors++;else exchanges=exchanges_after-exchanges_before;
 if(errors||ticks<seconds*20u||!bytes||(initial&&final>initial+4*1024*1024UL)||peak>32*1024*1024UL||(fd_before>=0&&fd_after!=fd_before)||cpu<0||cpu>cpu_limit||(threads_before>=0&&threads_after!=threads_before)||(children_before>=0&&children_after!=children_before))errors++;
#ifdef __linux__
 if(!initial||!final||fd_before<0||fd_after<0||threads_before<0||threads_after<0||children_before<0||children_after<0)errors++;
#endif
 printf("{\"kind\":\"production-offline-endurance\",\"seconds\":%.6f,\"ticks\":%u,\"six_menu_cycles\":%u,\"cpu_seconds\":%.6f,\"cpu_reference_limit_seconds\":%.6f,\"cpu_reference_max_fraction\":0.5,\"cpu_reference_slack_seconds\":1,\"rss_initial_bytes\":%lu,\"rss_final_bytes\":%lu,\"rss_sampled_peak_bytes\":%lu,\"fd_before\":%d,\"fd_after\":%d,\"threads_before\":%d,\"threads_after\":%d,\"threads_sampled_peak\":%d,\"child_processes_before\":%d,\"child_processes_after\":%d,\"child_processes_sampled_peak\":%d,\"diagnostic_provider_exchanges_before\":%llu,\"diagnostic_provider_exchanges\":%llu,\"diagnostic_provider_exchanges_during_workload\":%llu,\"virtual_diagnostic_exchanges_per_second\":%.6f,\"standard_pid_decoder_lookups\":100000,\"standard_pid_decoder_mean_nanoseconds\":%.6f,\"database_lookup_measured\":false,\"application_state_bytes\":%lu,\"final_snapshot_bytes\":%lu,\"unbounded_logging\":false,\"radio_internet\":false,\"errors\":%u,\"physical_hardware\":false}\n",elapsed,ticks,menu_cycles,cpu,cpu_limit,initial,final,peak,fd_before,fd_after,threads_before,threads_after,threads_peak,children_before,children_after,children_peak,(unsigned long long)exchanges_before,(unsigned long long)exchanges_after,(unsigned long long)exchanges,elapsed>0?exchanges/elapsed:0.0,decoder_ns,(unsigned long)ss_app_size(),(unsigned long)bytes,errors);
 return errors?1:0;
}
