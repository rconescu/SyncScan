#include "syncscan/application.h"
#include <stdio.h>
#include <math.h>
#include <string.h>
#include <stdint.h>
#define CHECK(x) do {if(!(x)){fprintf(stderr,"%s:%d: %s\n",__FILE__,__LINE__,#x);return 1;}}while(0)
static int reject(void *c,int stage,const int *b,const int *n,size_t count,unsigned mask,unsigned revision) {
    (void)c;(void)stage;(void)b;(void)n;(void)count;(void)mask;(void)revision;return 0;
}
int main(void) {
    ss_motion m={1,SS_GEAR_PARK,1,1,1,1,SS_FACTORY_NONE,0,1000,1000,1500};
    ss_partition p={128000,64000,8000,8000,1,1};
    ss_storage_budget b={1000,10000,5000,5000,10000,1000,1000,1000,0};
    uint64_t peak,left; int activity,gear;ss_app *a;int values[3]={0,0,20};uint64_t token;
    ss_warnings w={0};ss_audio_caps audio={3,4,1,1,-6,6,20,20000,.3,4};
    double f[]={80,1000,12000},g[]={2,0,-1},q[]={1,1,1};
    for(activity=SS_CONFIGURATION_EDIT;activity<=SS_DEVELOPER;activity++) {
        CHECK(ss_motion_check(&m,activity)==0);
        for(gear=SS_GEAR_UNKNOWN;gear<=SS_GEAR_NEUTRAL;gear++) if(gear!=SS_GEAR_PARK) {m.gear=gear;CHECK(ss_motion_check(&m,activity)!=0);}
        m.gear=SS_GEAR_PARK;m.speed=0.1;CHECK(ss_motion_check(&m,activity)!=0);m.speed=0;
        m.now_ms=3000;CHECK(ss_motion_check(&m,activity)!=0);m.now_ms=1000;
        m.integrity=0;CHECK(ss_motion_check(&m,activity)!=0);m.integrity=1;
        m.automatic=0;CHECK(ss_motion_check(&m,activity)!=0);m.automatic=1;
    }
    m.gear=SS_GEAR_REVERSE;CHECK(ss_motion_surface(&m)==2);
    m.gear=SS_GEAR_DRIVE;CHECK(ss_motion_surface(&m)==1);
    m.priority=SS_FACTORY_PHONE;CHECK(ss_motion_surface(&m)==2);
    CHECK(ss_storage_preflight(&p,&b,&peak,&left));CHECK(peak==45000 && left==19000);
    p.available=44000;CHECK(!ss_storage_preflight(&p,&b,&peak,&left));p.available=64000;
    b.installed=UINT64_MAX;CHECK(!ss_storage_preflight(&p,&b,&peak,&left));b.installed=10000;
    p.policy_qualified=0;CHECK(!ss_storage_preflight(&p,&b,&peak,&left));p.policy_qualified=1;
    CHECK(ss_cleanup_eligible(1,1,1,0,0,0,1));CHECK(!ss_cleanup_eligible(1,1,1,1,0,0,1));
    CHECK(!ss_cleanup_eligible(1,1,1,0,1,0,1));CHECK(!ss_cleanup_eligible(1,1,1,0,0,1,1));
    CHECK(!ss_change_transition(SS_CHANGE_AUTHORIZED,SS_CHANGE_EXECUTING,0,1,1,1,0));
    CHECK(!ss_change_transition(SS_CHANGE_AUTHORIZED,SS_CHANGE_EXECUTING,1,1,1,0,0));
    CHECK(ss_change_transition(SS_CHANGE_AUTHORIZED,SS_CHANGE_EXECUTING,1,1,1,1,0));
    CHECK(!ss_change_transition(SS_CHANGE_VERIFYING,SS_CHANGE_COMPLETED,1,1,1,1,0));
    CHECK(ss_undo_eligible(1,1,1,1,1,0,0));CHECK(!ss_undo_eligible(1,1,0,1,1,0,0));
    CHECK(ss_audio_validate(&audio,4,f,g,q,3,-2));CHECK(!ss_audio_validate(&audio,4,f,g,q,3,0));
    CHECK(!ss_audio_validate(&audio,1,f,g,q,3,-2));CHECK(!ss_audio_validate(&audio,4,f,g,q,2,-2));
    g[0]=7;CHECK(!ss_audio_validate(&audio,4,f,g,q,3,-7));g[0]=2;
    audio.min_q=NAN;CHECK(!ss_audio_validate(&audio,4,f,g,q,3,-2));
    CHECK(ss_warning_observe(&w,1,1,1,1,0));CHECK(!ss_warning_observe(&w,1,1,1,1,31000));
    CHECK(ss_warning_dismiss(&w,1));CHECK(w.items[0].dismissed);
    CHECK(!ss_warning_observe(&w,2,1,1,0,40000));CHECK(!ss_warning_observe(&w,2,1,1,1,1000));
    a=ss_app_create(SS_SIMULATED,NULL);CHECK(a);CHECK(ss_app_backup(a)==SS_COMPLETE);
    token=ss_app_prepare(a,1,values,3,1);CHECK(token);CHECK(ss_app_commit(a,token,1)==SS_ERROR);
    ss_app_journal(a,reject,NULL);token=ss_app_prepare(a,1,values,3,1);CHECK(token);CHECK(ss_app_commit(a,token,1)==SS_ERROR);
    CHECK(ss_app_storage_available(a,0)==SS_COMPLETE);CHECK(ss_app_prepare(a,1,values,3,1)==0);
    CHECK(ss_app_storage_available(a,64000000)==SS_COMPLETE);
    CHECK(ss_app_scenario(a,SS_UNKNOWN_GEAR)==SS_COMPLETE);CHECK(ss_app_check_operation(a,SS_LAYOUT_EDIT)==SS_ERROR);
    CHECK(ss_app_scenario(a,SS_STALE_GEAR)==SS_COMPLETE);CHECK(ss_app_check_operation(a,SS_UNDO)==SS_ERROR);
    CHECK(ss_app_scenario(a,SS_PARKED)==SS_COMPLETE);CHECK(ss_app_backup(a)==SS_COMPLETE);
    token=ss_app_prepare(a,1,values,3,1);CHECK(token);CHECK(ss_app_scenario(a,SS_DRIVING)==SS_COMPLETE);CHECK(ss_app_commit(a,token,1)==SS_ERROR);
    ss_app_destroy(a);puts("Shared storage, recovery, audio, warning and driving policies passed");return 0;
}
