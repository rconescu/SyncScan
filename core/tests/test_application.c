#include "syncscan/application.h"
#include <stdio.h>
#include <string.h>
#include "virtual_vehicle.h"
#define CHECK(x) do { if (!(x)) { fprintf(stderr,"%s:%d: %s\n",__FILE__,__LINE__,#x); return 1; } } while(0)
static int durable_fixture(void *c, int stage, const int *before, const int *after, size_t n, unsigned mask, unsigned revision) {
    (void)c;(void)stage;(void)before;(void)after;(void)n;(void)mask;(void)revision;
    return 1; /* Unit fixture only; production host adapter fsyncs an integrity journal. */
}
int main(void) {
    ss_app *a, *physical; char snapshot[16384], tiny[2]; uint64_t token;
    int values[3]={0,0,20}, scenario;
    uint8_t response[]={0x41,0x0c,0x1a,0xf8}, bad[]={0x2e,0,0};
    ss_environment env={"QNX","unknown","unknown","unqualified",0,0,0};
    ss_compatibility_result compatibility;
    ss_virtual_vehicle route={0};
    uint8_t request[2]={1,66}, answer[8]; size_t answered=0;
    route.modules=7; route.pids=15;
    CHECK(ss_virtual_route(&route,1,0)==SS_ERROR);
    CHECK(ss_virtual_route(&route,1,3)==SS_COMPLETE);
    CHECK(ss_virtual_exchange(&route,request,2,answer,sizeof(answer),&answered)==SS_COMPLETE);
    CHECK(answered==4 && answer[1]==66 && route.network_exchanges[3]==1);
    request[1]=12;
    CHECK(ss_virtual_exchange(&route,request,2,answer,sizeof(answer),&answered)==SS_ERROR);
    a=ss_app_create(SS_SIMULATED,"sim-f150-2016"); CHECK(a); ss_app_journal(a,durable_fixture,NULL);
    CHECK(ss_app_size()<32768);
    CHECK(ss_app_snapshot(a,snapshot,sizeof(snapshot))>0);
    CHECK(strstr(snapshot,"\"rpm\":780.000000"));
    CHECK(strstr(snapshot,"SIM-MS-CAN")); CHECK(strstr(snapshot,"P0128"));
    for(scenario=0;scenario<SS_MENU_COUNT;scenario++) CHECK(ss_app_navigate(a,scenario)==SS_COMPLETE);
    CHECK(ss_app_navigate(a,SS_MENU_COUNT)==SS_ERROR);
    CHECK(ss_app_snapshot(a,tiny,sizeof(tiny))==0 && tiny[0]=='\0');
    CHECK(ss_app_prepare(a,1,values,3,1)==0);
    CHECK(ss_app_last_error(a)==SS_BACKUP);
    CHECK(ss_app_backup(a)==SS_COMPLETE);
    token=ss_app_prepare(a,1,values,3,1); CHECK(token);
    CHECK(ss_app_commit(a,token,0)==SS_ERROR);
    CHECK(ss_app_commit(a,token,1)==SS_COMPLETE);
    CHECK(ss_app_commit(a,token,1)==SS_ERROR);
    CHECK(ss_app_prepare(a,1,values,3,1)==0);
    CHECK(ss_app_backup(a)==SS_COMPLETE);
    token=ss_app_prepare(a,1,values,3,1); CHECK(token);
    CHECK(ss_app_step(a,31)==SS_COMPLETE);
    CHECK(ss_app_commit(a,token,1)==SS_ERROR);
    CHECK(ss_app_step(a,0)==SS_ERROR); CHECK(ss_app_step(a,121)==SS_ERROR);
    for(scenario=SS_DRIVING;scenario<=SS_MALFORMED;scenario++) {
        CHECK(ss_app_scenario(a,scenario)==SS_COMPLETE);
        CHECK(ss_app_prepare(a,1,values,3,1)==0);
    }
    CHECK(ss_app_scenario(a,SS_INTERRUPTED_WRITE)==SS_COMPLETE);
    CHECK(ss_app_backup(a)==SS_COMPLETE); token=ss_app_prepare(a,1,values,3,1); CHECK(token);
    CHECK(ss_app_commit(a,token,1)==SS_COMPLETE);
    CHECK(ss_app_select_profile(a,"sim-explorer-2017")==SS_ERROR);
    CHECK(ss_app_scenario(a,SS_PARKED)==SS_COMPLETE); CHECK(ss_app_reconcile(a)==SS_COMPLETE);
    CHECK(ss_app_select_profile(a,"sim-lincoln-generic")==SS_COMPLETE);
    CHECK(ss_app_snapshot(a,snapshot,sizeof(snapshot))>0); CHECK(strstr(snapshot,"\"coolant\":null")); CHECK(!strstr(snapshot,"SIM-APIM"));
    CHECK(ss_app_backup(a)==SS_COMPLETE); CHECK(ss_app_prepare(a,2,values,3,1)==0);
    CHECK(ss_app_start_service(a,"battery-monitoring",1)==SS_ERROR);
    CHECK(ss_app_start_service(a,"virtual-indicator-check",0)==SS_ERROR);
    CHECK(ss_app_start_service(a,"virtual-indicator-check",1)==SS_COMPLETE);
    CHECK(ss_app_step(a,3)==SS_COMPLETE); CHECK(ss_app_snapshot(a,snapshot,sizeof(snapshot))>0);
    CHECK(strstr(snapshot,"\"result\":1"));
    CHECK(ss_app_start_service(a,"virtual-indicator-check",1)==SS_COMPLETE);
    CHECK(ss_app_scenario(a,SS_LOW_VOLTAGE)==SS_COMPLETE); CHECK(ss_app_step(a,1)==SS_COMPLETE);
    CHECK(ss_app_snapshot(a,snapshot,sizeof(snapshot))>0); CHECK(strstr(snapshot,"\"result\":-1"));
    for(scenario=0;scenario<100;scenario++) CHECK(ss_app_receive(a,0,0x7e8,response,sizeof(response),(uint64_t)scenario)==SS_COMPLETE);
    CHECK(ss_app_snapshot(a,snapshot,sizeof(snapshot))>0); CHECK(strstr(snapshot,"\"retained_samples\":64"));
    CHECK(ss_app_receive(a,0,0x7e8,response,sizeof(response),0)==SS_ERROR);
    CHECK(ss_app_receive(a,0,0x7e8,bad,sizeof(bad),100)==SS_ERROR);
    CHECK(ss_app_receive(a,5,0x7e8,response,sizeof(response),100)==SS_ERROR);
    CHECK(ss_compatibility_check(&env,SS_CAP_GRAPHICS,&compatibility)==SS_COMPLETE && compatibility.status==SS_COMPAT_UNTESTED);
    env.observed=SS_CAP_GRAPHICS; env.qualified=SS_CAP_GRAPHICS;
    CHECK(ss_compatibility_check(&env,SS_CAP_GRAPHICS,&compatibility)==SS_COMPLETE && compatibility.status!=SS_COMPAT_SUPPORTED);
    env.simulation=1;
    CHECK(ss_compatibility_check(&env,SS_CAP_GRAPHICS,&compatibility)==SS_COMPLETE && compatibility.status==SS_COMPAT_SUPPORTED);
    CHECK(ss_asbuilt_block_valid("726-01-01","001122"));
    CHECK(!ss_asbuilt_block_valid("726-01-01","XX"));
    CHECK(ss_asbuilt_block_compare("0011","0011")==0); CHECK(ss_asbuilt_block_compare("0011","0012")==1);
    physical=ss_app_create(SS_LIVE_READ_ONLY,"sim-f150-2016"); CHECK(physical);
    CHECK(ss_app_snapshot(physical,snapshot,sizeof(snapshot))>0);
    {char before[16384];memcpy(before,snapshot,sizeof(before));
     for(scenario=0;scenario<SS_SCENARIO_COUNT;scenario++)CHECK(ss_app_scenario(physical,scenario)==SS_ERROR);
     CHECK(ss_app_snapshot(physical,snapshot,sizeof(snapshot))>0);CHECK(!strcmp(before,snapshot));}
    CHECK(ss_app_start_service(physical,"virtual-indicator-check",1)==SS_ERROR);
    CHECK(ss_app_prepare(physical,1,values,3,1)==0);
    CHECK(ss_app_step(physical,10)==SS_COMPLETE); CHECK(ss_app_snapshot(physical,snapshot,sizeof(snapshot))>0);
    CHECK(strstr(snapshot,"\"provider_exchanges\":0")); CHECK(strstr(snapshot,"\"modules\":[]"));
    CHECK(strstr(snapshot,"\"profile_id\":\"unidentified\""));
    CHECK(ss_app_storage_model(physical,25ull*1024*1024*1024,3ull*1024*1024*1024)==SS_ERROR);
    ss_app *capacity=ss_app_create(SS_SIMULATED,"sim-f150-2016"); CHECK(capacity);
    CHECK(ss_app_storage_model(capacity,25ull*1024*1024*1024,3ull*1024*1024*1024)==SS_COMPLETE);
    CHECK(ss_app_storage_model(capacity,1024,1025)==SS_ERROR);
    CHECK(ss_app_scenario(capacity,SS_PARKED)==SS_COMPLETE); CHECK(ss_app_step(capacity,1)==SS_COMPLETE);
    CHECK(ss_app_check_operation(capacity,SS_INSTALL)==SS_COMPLETE);
    CHECK(ss_app_storage_available(capacity,0)==SS_COMPLETE);
    CHECK(ss_app_check_operation(capacity,SS_INSTALL)==SS_ERROR);
    ss_app_destroy(capacity);
    ss_app_destroy(physical); ss_app_destroy(a);
    puts("Shared production application tests passed"); return 0;
}
