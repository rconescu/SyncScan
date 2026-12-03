#include "syncscan/application.h"
#include "syncscan/protocol.h"
#include "virtual_vehicle.h"
#include <stdlib.h>
#include <string.h>
#include <stdio.h>
#include <stdarg.h>
#include <math.h>
#include <limits.h>

typedef struct { uint64_t ms; unsigned source; int network; uint8_t bytes[4]; size_t size; } record;
struct ss_app {
    int mode, scenario, menu, error, blocked, tx, service_phase, service_result;
    size_t profile;
    unsigned tick, revision, backup_revision, pending_revision, pending_mask;
    uint64_t serial, token, expires;
    int config[SS_MAX_CONFIG], backup[SS_MAX_CONFIG], pending[SS_MAX_CONFIG];
    int backup_valid;
    double samples[SS_MAX_PIDS]; unsigned valid;
    ss_virtual_vehicle vehicle;
    ss_transport transport;
    ss_poll_budget budget;
    record records[SS_RECORDS]; size_t recorded;
    uint64_t last_receive_ms; int received;
    unsigned events;
};
static const char *const menus[] = {"Home","Configuration","Services","Diagnostics","Gauges"};
static const char *const scenarios[] = {"parked","driving","low-voltage","ignition-off","disconnect","timeout","malformed","interrupted-write","readback-mismatch"};
const char *ss_menu_name(int menu) { return menu>=0 && menu<SS_MENU_COUNT ? menus[menu] : NULL; }
const char *ss_scenario_name(int scenario) { return scenario>=0 && scenario<SS_SCENARIO_COUNT ? scenarios[scenario] : NULL; }
const char *ss_compatibility_name(int status) {
    static const char *const names[] = {"unsupported","untested","partially-supported","supported"};
    return status>=0 && status<4 ? names[status] : "untested";
}
int ss_compatibility_check(const ss_environment *e, unsigned required, ss_compatibility_result *r) {
    if (!e || !r || !e->os || !e->release || !e->architecture || required>127 || e->observed>127 || e->qualified>127 || (e->qualified & ~e->observed)) return SS_ERROR;
    r->missing=required & ~e->observed;
    r->unqualified=required & ~e->qualified;
    if (e->simulation == 1) r->status=r->missing ? SS_COMPAT_PARTIAL : SS_COMPAT_SUPPORTED;
    else if (strcmp(e->os,"unknown")==0) r->status=SS_COMPAT_UNTESTED;
    else if (strcmp(e->os,"QNX") != 0) r->status=SS_COMPAT_UNSUPPORTED;
    else r->status=r->missing ? SS_COMPAT_UNTESTED : r->unqualified ? SS_COMPAT_UNTESTED : SS_COMPAT_PARTIAL;
    /* Observations and version names never qualify a physical implementation. */
    return SS_COMPLETE;
}
static const ss_profile_def *profile(const ss_app *a) { return &ss_definitions.profiles[a->profile]; }
static int fail(ss_app *a, int code) { if (a) a->error=code; return SS_ERROR; }
static int connected(const ss_app *a) { return a->mode==SS_SIMULATED && a->scenario!=SS_DISCONNECT; }
static int ignition(const ss_app *a) { return a->scenario!=SS_IGNITION_OFF; }
static int stable(const ss_app *a) { return a->scenario!=SS_TIMEOUT && a->scenario!=SS_MALFORMED; }
static double voltage(const ss_app *a) { return a->scenario==SS_LOW_VOLTAGE ? 11.5 : 13.8; }
static int guard(ss_app *a, int op, int authorized, int backup) {
    int mode=a->mode==SS_SIMULATED && !connected(a) ? SS_DISCONNECTED : a->mode;
    int result=ss_safety_check(mode,op,authorized,1,1,voltage(a),a->scenario!=SS_DRIVING,ignition(a),backup,stable(a));
    if (result!=SS_OK) return fail(a,result);
    if (a->blocked && op!=SS_READ) return fail(a,SS_UNSTABLE);
    a->error=SS_OK; return SS_COMPLETE;
}
static int config_valid(const int *values, size_t count) {
    size_t i;
    if (!values || count!=ss_definitions.config_count) return 0;
    for (i=0;i<count;i++) if (values[i]<ss_definitions.config[i].minimum || values[i]>ss_definitions.config[i].maximum) return 0;
    return 1;
}
static void poll(ss_app *a) {
    size_t i; int result;
    a->valid=0;
    a->vehicle.tick=a->tick; a->vehicle.scenario=a->scenario;
    a->vehicle.modules=profile(a)->modules; a->vehicle.pids=profile(a)->pids;
    if (!connected(a) || !ignition(a)) return;
    for (i=0;i<ss_definitions.pids_count;i++) {
        if (!(profile(a)->pids & (1u<<i))) continue;
        if (ss_virtual_route(&a->vehicle,ss_definitions.pids[i].module,
                ss_definitions.modules[ss_definitions.pids[i].module].network_index)!=SS_COMPLETE) continue;
        result=ss_read_pid(&a->transport,&a->budget,(uint8_t)ss_definitions.pids[i].pid,
                          (uint64_t)a->tick*1000 + i*200, &a->samples[i]);
        if (result==SS_COMPLETE) a->valid|=1u<<i;
    }
}
ss_app *ss_app_create(int mode, const char *profile_id) {
    ss_app *a; size_t i;
    if (mode<SS_DISCONNECTED || mode>SS_LIVE_QUALIFIED || !ss_definitions.profiles_count || ss_definitions.modules_count>SS_MAX_MODULES || ss_definitions.pids_count>SS_MAX_PIDS || ss_definitions.config_count>SS_MAX_CONFIG) return NULL;
    a=(ss_app *)calloc(1,sizeof(*a));
    if (!a) return NULL;
    a->mode=mode; a->service_phase=-1;
    a->transport.mode=mode; a->transport.context=&a->vehicle;
    a->transport.exchange=mode==SS_SIMULATED ? ss_virtual_exchange : NULL;
    for (i=0;i<ss_definitions.config_count;i++) a->config[i]=ss_definitions.config[i].initial;
    if (profile_id && ss_app_select_profile(a,profile_id)!=SS_COMPLETE) { free(a); return NULL; }
    if (!profile_id) poll(a);
    return a;
}
void ss_app_destroy(ss_app *a) { if (a) { memset(a,0,sizeof(*a)); free(a); } }
size_t ss_app_size(void) { return sizeof(ss_app); }
int ss_app_select_profile(ss_app *a, const char *id) {
    size_t i,j;
    if (!a || !id) return SS_ERROR;
    if (a->blocked) return fail(a,SS_UNSTABLE);
    for (i=0;i<ss_definitions.profiles_count;i++) if (strcmp(id,ss_definitions.profiles[i].id)==0) break;
    if (i==ss_definitions.profiles_count) return fail(a,SS_APPLICABILITY);
    if (i!=a->profile) {
        a->profile=i; a->revision++; a->tick=0; a->token=0; a->backup_valid=0; a->tx=SS_TX_IDLE;
        a->scenario=SS_PARKED; a->service_phase=-1; a->service_result=0; a->recorded=0; a->received=0;
        for (j=0;j<ss_definitions.config_count;j++) a->config[j]=ss_definitions.config[j].initial;
    }
    ss_poll_reset(&a->budget); poll(a); a->events++; a->error=SS_OK; return SS_COMPLETE;
}
int ss_app_scenario(ss_app *a, int scenario) {
    if (!a || scenario<0 || scenario>=SS_SCENARIO_COUNT) return SS_ERROR;
    a->scenario=scenario; a->token=0; ss_poll_reset(&a->budget); poll(a); a->events++; return SS_COMPLETE;
}
int ss_app_step(ss_app *a, unsigned count) {
    unsigned i;
    if (!a || count<1 || count>120 || a->tick>1000000000u-count) return SS_ERROR;
    for (i=0;i<count;i++) {
        a->tick++; poll(a);
        if ((a->service_phase>=0 && a->service_phase<3)) {
            if (guard(a,SS_SERVICE,1,1)!=SS_COMPLETE || a->scenario==SS_INTERRUPTED_WRITE || a->scenario==SS_READBACK_MISMATCH) {
                a->service_result=-1; a->service_phase=3;
            } else {
                a->service_phase++;
                if (a->service_phase==3) a->service_result=1;
            }
        }
    }
    if ((uint64_t)a->tick>a->expires) a->token=0;
    a->events++; return SS_COMPLETE;
}
int ss_app_navigate(ss_app *a, int menu) {
    if (!a || !ss_menu_name(menu)) return SS_ERROR;
    a->menu=menu; a->events++; return SS_COMPLETE;
}
int ss_app_reset_timeline(ss_app *a) {
    if (!a || a->mode!=SS_SIMULATED) return SS_ERROR;
    a->tick=0; a->scenario=SS_PARKED; a->token=0; a->recorded=0; a->received=0;
    a->service_phase=-1; a->service_result=0; a->events=0;
    ss_poll_reset(&a->budget); poll(a); return SS_COMPLETE;
}
int ss_app_restore(ss_app *a, const int *values, size_t count, unsigned revision, int blocked) {
    if (!a || !config_valid(values,count) || (blocked!=0 && blocked!=1)) return SS_ERROR;
    memcpy(a->config,values,count*sizeof(int)); a->revision=revision; a->blocked=blocked;
    a->token=0; a->backup_valid=0; a->tx=blocked ? SS_TX_UNKNOWN : SS_TX_IDLE;
    return SS_COMPLETE;
}
int ss_app_backup(ss_app *a) {
    if (!a || guard(a,SS_READ,0,0)!=SS_COMPLETE) return SS_ERROR;
    if (!stable(a)) return fail(a,SS_UNSTABLE);
    memcpy(a->backup,a->config,sizeof(a->config)); a->backup_revision=a->revision; a->backup_valid=1;
    a->events++; return SS_COMPLETE;
}
uint64_t ss_app_prepare(ss_app *a, unsigned mask, const int *values, size_t count, int archived_backup_verified) {
    int backup;
    if (!a) return 0;
    a->token=0;
    if (!mask || (mask & ~profile(a)->config) || !config_valid(values,count)) { fail(a,SS_APPLICABILITY); return 0; }
    backup=archived_backup_verified==1 && a->backup_valid && a->backup_revision==a->revision && memcmp(a->backup,a->config,sizeof(a->config))==0;
    if (guard(a,SS_CONFIG,1,backup)!=SS_COMPLETE) return 0;
    a->pending_mask=mask; a->pending_revision=a->revision; a->expires=(uint64_t)a->tick+30;
    memcpy(a->pending,values,count*sizeof(int));
    a->serial++; if (a->serial==0) a->serial++;
    a->token=a->serial; a->tx=SS_TX_PREPARED; a->events++; return a->token;
}
int ss_app_commit(ss_app *a, uint64_t token, int authorized) {
    size_t i;
    if (!a || !token || token!=a->token || (uint64_t)a->tick>a->expires) return fail(a,SS_AUTHORIZATION);
    if (authorized!=1) return fail(a,SS_AUTHORIZATION);
    a->token=0;
    if (guard(a,SS_CONFIG,authorized,a->backup_valid)!=SS_COMPLETE || a->revision!=a->pending_revision || a->revision==UINT_MAX) return SS_ERROR;
    for (i=0;i<ss_definitions.config_count;i++) if (a->pending_mask & (1u<<i)) a->config[i]=a->pending[i];
    a->revision++; a->backup_valid=0; a->events++;
    a->tx=a->scenario==SS_INTERRUPTED_WRITE ? SS_TX_UNKNOWN : a->scenario==SS_READBACK_MISMATCH ? SS_TX_MISMATCH : SS_TX_VERIFIED;
    a->blocked=a->tx==SS_TX_UNKNOWN || a->tx==SS_TX_MISMATCH;
    if (a->tx==SS_TX_UNKNOWN) { a->scenario=SS_DISCONNECT; poll(a); }
    return SS_COMPLETE;
}
int ss_app_reconcile(ss_app *a) {
    if (!a || a->mode!=SS_SIMULATED || a->scenario!=SS_PARKED) return fail(a,SS_UNSTABLE);
    a->blocked=0; a->tx=SS_TX_IDLE; a->token=0; a->events++; return SS_COMPLETE;
}
int ss_app_start_service(ss_app *a, const char *procedure, int authorized) {
    if (!a || !procedure || strcmp(procedure,"virtual-indicator-check")!=0 || (a->service_phase>=0 && a->service_phase<3)) return fail(a,SS_UNSUPPORTED);
    if (guard(a,SS_SERVICE,authorized,1)!=SS_COMPLETE) return SS_ERROR;
    a->service_phase=0; a->service_result=0; a->events++; return SS_COMPLETE;
}
int ss_app_receive(ss_app *a, int network, unsigned source, const uint8_t *bytes, size_t count, uint64_t ms) {
    double value; record *r;
    if (!a || network<0 || network>4 || source>0x1fffffffu || ms>86400000u || (a->received && ms<a->last_receive_ms) || ss_pid_decode(bytes,count,&value)!=SS_COMPLETE) return SS_ERROR;
    r=&a->records[a->recorded%SS_RECORDS]; r->ms=ms; r->source=source; r->network=network; r->size=count;
    memcpy(r->bytes,bytes,count); a->recorded++; a->received=1; a->last_receive_ms=ms; a->events++;
    return SS_COMPLETE;
}
int ss_app_last_error(const ss_app *a) { return a ? a->error : SS_UNSUPPORTED; }

/* Bounded JSON presentation contract; catalog strings are independently escaped. */
typedef struct { char *out; size_t capacity, used; int failed; } writer;
static void put(writer *w, const char *format, ...) {
    int n; va_list args;
    if (w->failed || w->used>=w->capacity) { w->failed=1; return; }
    va_start(args,format); n=vsnprintf(w->out+w->used,w->capacity-w->used,format,args); va_end(args);
    if (n<0 || (size_t)n>=w->capacity-w->used) { w->failed=1; return; }
    w->used+=(size_t)n;
}
static void quoted(writer *w, const char *s) {
    const unsigned char *p=(const unsigned char *)s;
    put(w,"\"");
    for (;*p;p++) {
        if (*p=='"' || *p=='\\') put(w,"\\%c",*p);
        else if (*p<32) put(w,"\\u%04x",*p);
        else put(w,"%c",*p);
    }
    put(w,"\"");
}
size_t ss_app_snapshot(const ss_app *a, char *out, size_t capacity) {
    writer w={out,capacity,0,0}; size_t i; int first, available;
    if (!a || !out || capacity==0) return 0;
    put(&w,"{\"application_abi\":1,\"engine\":\"shared-C99\",\"hardware_validated\":false,\"live_execution\":false,\"simulated\":%s,\"definition_revision\":",a->mode==SS_SIMULATED ? "true":"false");
    quoted(&w,ss_definitions.revision);
    put(&w,",\"profile_id\":"); quoted(&w,a->mode==SS_SIMULATED ? profile(a)->id : "unidentified");
    put(&w,",\"tick\":%u,\"revision\":%u,\"scenario\":",a->tick,a->revision); quoted(&w,scenarios[a->scenario]);
    put(&w,",\"menu\":"); quoted(&w,menus[a->menu]); put(&w,",\"menus\":[");
    for (i=0;i<SS_MENU_COUNT;i++) { if(i) put(&w,","); quoted(&w,menus[i]); }
    put(&w,"],\"conditions\":{\"connected\":%s,\"voltage\":",connected(a)?"true":"false");
    if (a->mode==SS_SIMULATED) put(&w,"%.3f",voltage(a)); else put(&w,"null");
    put(&w,",\"stationary\":%s,\"ignition\":%s,\"stable\":%s},",a->scenario!=SS_DRIVING ? "true":"false",a->mode==SS_SIMULATED && ignition(a)?"true":"false",a->mode==SS_SIMULATED && stable(a)?"true":"false");
    available=connected(a) && ignition(a) && stable(a);
    put(&w,"\"sensors\":{\"available\":%s,\"reason\":",available ? "true":"false");
    quoted(&w,a->mode!=SS_SIMULATED ? "Physical transport unqualified" : a->scenario==SS_DISCONNECT ? "Disconnected" : a->scenario==SS_IGNITION_OFF ? "Ignition off" : a->scenario==SS_TIMEOUT ? "Response timeout" : a->scenario==SS_MALFORMED ? "Malformed response rejected" : "");
    for (i=0;i<ss_definitions.pids_count;i++) {
        put(&w,","); quoted(&w,ss_definitions.pids[i].id); put(&w,":");
        if (a->valid & (1u<<i)) put(&w,"%.6f",a->samples[i]); else put(&w,"null");
    }
    put(&w,"},\"modules\":["); first=1;
    if (a->mode==SS_SIMULATED) for (i=0;i<ss_definitions.modules_count;i++) if (profile(a)->modules & (1u<<i)) {
        if(!first) put(&w,",");
        first=0;
        put(&w,"{\"id\":"); quoted(&w,ss_definitions.modules[i].id); put(&w,",\"name\":"); quoted(&w,ss_definitions.modules[i].name);
        put(&w,",\"network\":"); quoted(&w,ss_definitions.modules[i].network);
        put(&w,",\"available\":%s,\"validation\":\"virtual ECU; authored fixture\"}",available?"true":"false");
    }
    put(&w,"],\"dtcs\":[");
    first=1;
    if (available) for (i=0;i<ss_definitions.dtcs_count;i++) if(profile(a)->modules & (1u<<ss_definitions.dtcs[i].module)) {
        char dtc[6];
        (void)ss_dtc_format(ss_definitions.dtcs[i].high,ss_definitions.dtcs[i].low,dtc,sizeof(dtc));
        if (!first) put(&w,",");
        first=0;
        put(&w,"{\"code\":"); quoted(&w,dtc); put(&w,",\"module\":"); quoted(&w,ss_definitions.modules[ss_definitions.dtcs[i].module].id);
        put(&w,",\"status\":\"synthetic current\",\"description\":"); quoted(&w,ss_definitions.dtcs[i].description); put(&w,",\"cause\":\"Not determined\"}");
    }
    put(&w,"],\"config_values\":[");
    if (a->mode==SS_SIMULATED) for (i=0;i<ss_definitions.config_count;i++) { if(i) put(&w,","); put(&w,"%d",a->config[i]); }
    put(&w,"],\"virtual_bus_exchanges\":[%u,%u,%u,%u],\"configuration_mask\":%u,\"pid_mask\":%u,\"transaction_state\":%d,\"blocked\":%s,\"service\":{\"id\":\"virtual-indicator-check\",\"phase\":%d,\"completed\":%d,\"total\":3,\"result\":%d,\"simulated\":true},\"recorded_samples\":%lu,\"retained_samples\":%lu,\"provider_exchanges\":%u,\"events\":%u}",a->vehicle.network_exchanges[0],a->vehicle.network_exchanges[1],a->vehicle.network_exchanges[2],a->vehicle.network_exchanges[3],a->mode==SS_SIMULATED ? profile(a)->config:0,a->mode==SS_SIMULATED ? profile(a)->pids:0,a->tx,a->blocked?"true":"false",a->service_phase,a->service_phase<0 ? 0:a->service_phase,a->service_result,(unsigned long)a->recorded,(unsigned long)(a->recorded>SS_RECORDS ? SS_RECORDS:a->recorded),a->vehicle.exchanges,a->events);
    if (w.failed) { out[0]='\0'; return 0; }
    return w.used;
}
static int ishex(char c) { return (c>='0' && c<='9') || (c>='A' && c<='F'); }
static int block(const char *s) {
    size_t n,i;
    if (!s) return 0;
    n=strlen(s); if(n<4 || n>12 || n%2) return 0;
    for(i=0;i<n;i++) if(!ishex(s[i])) return 0;
    return 1;
}
int ss_asbuilt_block_valid(const char *label, const char *hex) {
    size_t i;
    if (!label || strlen(label)!=9 || !block(hex)) return 0;
    for(i=0;i<9;i++) if(i==3 || i==6 ? label[i]!='-' : !ishex(label[i])) return 0;
    return 1;
}
int ss_asbuilt_block_compare(const char *left, const char *right) {
    if(!block(left) || !block(right)) return SS_ERROR;
    return strcmp(left,right)!=0;
}
