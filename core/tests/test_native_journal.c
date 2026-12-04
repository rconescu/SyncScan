#if defined(__APPLE__)
#define _DARWIN_C_SOURCE 1
#endif
#define _POSIX_C_SOURCE 200809L
#include "journal.h"
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <unistd.h>
#include <sys/stat.h>
#include <sys/wait.h>
#include <fcntl.h>
#define CHECK(x) do{if(!(x)){fprintf(stderr,"%s:%d: %s\n",__FILE__,__LINE__,#x);return 1;}}while(0)
static int change(ss_native_journal *j,ss_app *a){ss_app_view v;uint64_t token;if(!ss_native_backup(j,a)||ss_app_read_view(a,&v)!=SS_COMPLETE)return 0;v.config_values[0]=!v.config_values[0];token=ss_app_prepare(a,1,v.config_values,v.config_count,1);return token&&ss_app_commit(a,token,1)==SS_COMPLETE;}
int main(void){
 char parent[256],path[512],other[512],file[600],target[600];ss_native_journal j,k;ss_app *a,*b;ss_app_view v;unsigned i;int fd,status;pid_t child;
 /* Canonical temp parent avoids macOS /tmp and /var aliases. */
 snprintf(parent,sizeof(parent),"/private/tmp/syncscan-journal-XXXXXX");
 if(access("/private/tmp",F_OK))snprintf(parent,sizeof(parent),"/tmp/syncscan-journal-XXXXXX");
 CHECK(mkdtemp(parent));snprintf(path,sizeof(path),"%s/vehicle",parent);
 a=ss_app_create(SS_SIMULATED,"sim-f150-2016");CHECK(a);CHECK(ss_native_journal_open(&j,path,a));
 CHECK(ss_app_read_view(a,&v)==SS_COMPLETE&&v.simulated&&v.config_count==3&&v.fresh_park);
 CHECK(!ss_native_journal_sink(&j,20,v.config_values,v.config_values,3,1,0));
 child=fork();CHECK(child>=0);if(child==0){ss_app *c=ss_app_create(SS_SIMULATED,"sim-f150-2016");_exit(ss_native_journal_open(&k,path,c)?1:0);}CHECK(waitpid(child,&status,0)==child&&WIFEXITED(status)&&WEXITSTATUS(status)==0);
 CHECK(change(&j,a));CHECK(j.records==2&&j.has_last&&!j.pending);
 CHECK(ss_native_undo(&j,a));CHECK(!ss_native_undo(&j,a));CHECK(j.records==4);
 CHECK(change(&j,a));CHECK(ss_app_scenario(a,SS_DRIVING)==SS_COMPLETE);CHECK(!ss_native_undo(&j,a));CHECK(!change(&j,a));
 CHECK(ss_app_scenario(a,SS_PARKED)==SS_COMPLETE);ss_native_journal_close(&j);ss_app_destroy(a);
 a=ss_app_create(SS_SIMULATED,"sim-f150-2016");CHECK(ss_native_journal_open(&j,path,a));CHECK(ss_app_read_view(a,&v)==SS_COMPLETE&&v.revision==3&&j.has_last);CHECK(ss_native_undo(&j,a));
 CHECK(ss_app_scenario(a,SS_INTERRUPTED_WRITE)==SS_COMPLETE);CHECK(change(&j,a));CHECK(j.pending);CHECK(!change(&j,a));
 ss_native_journal_close(&j);ss_app_destroy(a);a=ss_app_create(SS_SIMULATED,"sim-f150-2016");CHECK(ss_native_journal_open(&j,path,a));CHECK(j.pending);CHECK(ss_app_read_view(a,&v)==SS_COMPLETE&&v.blocked);CHECK(!ss_native_undo(&j,a));
 CHECK(ss_app_scenario(a,SS_LOW_VOLTAGE)==SS_COMPLETE);CHECK(!ss_native_reconcile(&j,a));CHECK(j.pending);
 CHECK(ss_app_scenario(a,SS_PARKED)==SS_COMPLETE);CHECK(ss_native_reconcile(&j,a));CHECK(!j.pending);CHECK(!ss_native_reconcile(&j,a));
 while(j.records+3<=SS_NATIVE_RECORD_LIMIT)CHECK(change(&j,a));
 i=j.records;CHECK(!change(&j,a));CHECK(j.records==i);ss_native_journal_close(&j);ss_app_destroy(a);
 b=ss_app_create(SS_LIVE_READ_ONLY,"sim-f150-2016");CHECK(b);CHECK(!ss_native_journal_open(&j,path,b));CHECK(ss_app_read_view(b,&v)==SS_COMPLETE&&!v.simulated&&!v.pid_mask&&!v.config_count&&!v.storage.total);ss_app_destroy(b);
 b=ss_app_create(SS_SIMULATED,"sim-explorer-2017");CHECK(!ss_native_journal_open(&j,path,b));ss_app_destroy(b);
 snprintf(other,sizeof(other),"%s/linked",parent);CHECK(symlink(path,other)==0);a=ss_app_create(SS_SIMULATED,"sim-f150-2016");CHECK(!ss_native_journal_open(&j,other,a));ss_app_destroy(a);CHECK(unlink(other)==0);
 /* A crash must not grow one new staging file on each restart or silently
  * discard the previous unfinished record. */
 snprintf(other,sizeof(other),"%s/staging",parent);CHECK(mkdir(other,0700)==0);
 snprintf(file,sizeof(file),"%s/.native-record.tmp",other);fd=open(file,O_CREAT|O_WRONLY,0600);CHECK(fd>=0&&write(fd,"x",1)==1);close(fd);
 for(i=0;i<3;i++){
  a=ss_app_create(SS_SIMULATED,"sim-f150-2016");CHECK(!ss_native_journal_open(&j,other,a));CHECK(!change(&j,a));ss_app_destroy(a);
  fd=open(file,O_RDONLY);CHECK(fd>=0);{char value;CHECK(read(fd,&value,1)==1&&value=='x'&&read(fd,&value,1)==0);}close(fd);
 }
 CHECK(unlink(file)==0);snprintf(file,sizeof(file),"%s/journal.lock",other);CHECK(unlink(file)==0);CHECK(rmdir(other)==0);
 snprintf(file,sizeof(file),"%s/history.bin",path);fd=open(file,O_WRONLY|O_APPEND);CHECK(fd>=0&&write(fd,"x",1)==1);close(fd);a=ss_app_create(SS_SIMULATED,"sim-f150-2016");CHECK(!ss_native_journal_open(&j,path,a));ss_app_destroy(a);CHECK(unlink(file)==0);
 snprintf(target,sizeof(target),"%s/secret",parent);fd=open(target,O_CREAT|O_WRONLY,0600);CHECK(fd>=0);close(fd);CHECK(symlink(target,file)==0);a=ss_app_create(SS_SIMULATED,"sim-f150-2016");CHECK(!ss_native_journal_open(&j,path,a));ss_app_destroy(a);CHECK(unlink(file)==0);
 snprintf(file,sizeof(file),"%s/state.bin",path);CHECK(unlink(file)==0);snprintf(file,sizeof(file),"%s/backup.bin",path);CHECK(unlink(file)==0);snprintf(file,sizeof(file),"%s/journal.lock",path);CHECK(unlink(file)==0);CHECK(rmdir(path)==0);CHECK(unlink(target)==0);CHECK(rmdir(parent)==0);
 puts("Native durable journal: restart, scoped Undo, interrupted read-back, limits, locks, path and physical-mode protection passed");return 0;
}
