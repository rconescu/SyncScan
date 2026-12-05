#include "syncscan/application.h"
#include "syncscan/protocol.h"
#include "syncscan/security.h"
#include "virtual_vehicle.h"
#include <stdlib.h>
#include <string.h>
#include <stdio.h>
#include <stdarg.h>
#include <math.h>
#include <limits.h>

typedef struct { uint64_t ms; unsigned source; int network; uint8_t bytes[4]; size_t size; } record;
struct ss_app {
    int mode, apim_only, homebrew, scenario, menu, error, blocked, tx, service_phase, service_result, sealed, restore_used;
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
    ss_journal_sink journal; void *journal_context;
    ss_motion motion;
    ss_partition storage;
    ss_storage_budget storage_budget;
    ss_warnings warnings;
    ss_audio_caps audio;
    double audio_gain[16], audio_frequency[16], audio_q[16], audio_preamp;

};
static const char *const menus[] = {"Home","Configuration","Services","Diagnostics","Gauges","Radio Enhancements"};
static const char *const scenarios[] = {"parked","driving","low-voltage","ignition-off","disconnect","timeout","malformed","interrupted-write","readback-mismatch","reverse","unknown-gear","stale-gear","contradictory-gear","factory-call"};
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
int ss_app_read_view(const ss_app *a,ss_app_view *v) {
    size_t i;int available;
    if(!a || !v)return SS_ERROR;
    memset(v,0,sizeof(*v));
    v->simulated=a->mode==SS_SIMULATED;v->apim_only=a->apim_only;
    v->menu=a->menu;v->scenario=a->scenario;v->tick=a->tick;v->revision=a->revision;
    v->surface=ss_motion_surface(&a->motion);v->fresh_park=ss_motion_check(&a->motion,SS_LAYOUT_EDIT)==0;
    v->gear=a->motion.gear;v->factory_priority=a->motion.priority;
    v->blocked=a->blocked;v->transaction=a->tx;v->service_phase=a->service_phase;v->service_result=a->service_result;
    v->profile_id=v->simulated && !a->apim_only ? profile(a)->id:"unidentified";
    v->profile_name=v->simulated && !a->apim_only ? profile(a)->name:a->apim_only ? "Radio only":"Vehicle not connected";
    if(v->simulated)v->storage=a->storage;
    if(!v->simulated || a->apim_only)return SS_COMPLETE;
    v->config_count=ss_definitions.config_count;v->config_mask=profile(a)->config;
    memcpy(v->config_values,a->config,sizeof(v->config_values));
    v->pid_count=ss_definitions.pids_count;v->pid_mask=profile(a)->pids;
    available=connected(a) && ignition(a) && stable(a);
    v->valid_pids=available ? a->valid:0;
    memcpy(v->pid_values,a->samples,sizeof(v->pid_values));
    for(i=0;i<ss_definitions.modules_count;i++)if(profile(a)->modules & (1u<<i))v->module_count++;
    if(available)for(i=0;i<ss_definitions.dtcs_count;i++)if(profile(a)->modules & (1u<<ss_definitions.dtcs[i].module))v->dtc_count++;
    return SS_COMPLETE;
}
int ss_app_check_operation(ss_app *a, int activity) {
    if(a) a->sealed=1;
    uint64_t peak, remaining;
    if (!a || a->mode!=SS_SIMULATED) return fail(a,SS_UNQUALIFIED);
    if (a->apim_only && (activity==SS_CONFIGURATION_EDIT || activity==SS_ACTIVE_DIAGNOSTICS || activity==SS_ROUTINE)) return fail(a,SS_UNSUPPORTED);
    if (a->blocked && activity!=SS_PASSIVE_VIEW && activity!=SS_ACTIVE_DIAGNOSTICS) return fail(a,SS_UNSTABLE);
    if (ss_motion_check(&a->motion,activity)!=0) return fail(a,SS_MOTION_LOCKED);
    if ((activity==SS_INSTALL || activity==SS_STORAGE_EDIT || activity==SS_AUDIO_EDIT) && voltage(a)<12.0) return fail(a,SS_UNSTABLE);
    if (activity!=SS_PASSIVE_VIEW && !ss_storage_preflight(&a->storage,&a->storage_budget,&peak,&remaining)) return fail(a,SS_STORAGE_BLOCKED);
    a->error=SS_OK; return SS_COMPLETE;
}
static void motion_scenario(ss_app *a) {
    ss_motion *m=&a->motion;
    memset(m,0,sizeof(*m)); m->automatic=1; m->max_age_ms=1500;
    m->now_ms=(uint64_t)a->tick*1000; m->observed_ms=m->now_ms;
    m->integrity=connected(a) && stable(a); m->ignition=ignition(a); m->engine=ignition(a); m->parking_brake=1;
    m->gear=SS_GEAR_PARK;
    if (a->scenario==SS_DRIVING) {m->gear=SS_GEAR_DRIVE; m->speed=40; m->parking_brake=0;}
    if (a->scenario==SS_REVERSE) {m->gear=SS_GEAR_REVERSE; m->priority=SS_FACTORY_CAMERA;}
    if (a->scenario==SS_UNKNOWN_GEAR) m->gear=SS_GEAR_UNKNOWN;
    if (a->scenario==SS_STALE_GEAR) {m->observed_ms=0; m->now_ms=3000+(uint64_t)a->tick*1000;}
    if (a->scenario==SS_CONTRADICTORY_GEAR) m->speed=10;
    if (a->scenario==SS_FACTORY_CALL) m->priority=SS_FACTORY_PHONE;
    if (a->mode!=SS_SIMULATED) {m->integrity=0; m->gear=SS_GEAR_UNKNOWN;}
    if (ss_motion_surface(m)!=0) a->menu=SS_GAUGES;
}
int ss_app_motion(ss_app *a, const ss_motion *m) {
    if(!a || !m || a->mode!=SS_SIMULATED) return fail(a,SS_UNQUALIFIED);
    a->sealed=1; a->motion=*m; a->token=0;
    if(ss_motion_surface(m)!=0) a->menu=SS_GAUGES;
    return SS_COMPLETE;
}
int ss_app_storage_available(ss_app *a, uint64_t available) {
    if(!a || a->mode!=SS_SIMULATED || available>a->storage.total) return SS_ERROR;
    a->storage.available=available; return SS_COMPLETE;
}
int ss_app_storage_model(ss_app *a,uint64_t total,uint64_t available) {
    if(!a || a->mode!=SS_SIMULATED || !total || available>total) return SS_ERROR;
    a->storage.total=total;a->storage.available=available;
    return SS_COMPLETE;
}
int ss_app_warning(ss_app *a, unsigned id, unsigned priority, int active) {
    if(!a || a->mode!=SS_SIMULATED) return SS_ERROR;
    return ss_warning_observe(&a->warnings,id,priority,active,a->motion.integrity,a->motion.now_ms);
}
int ss_app_dismiss_warning(ss_app *a, unsigned id) {return a ? ss_warning_dismiss(&a->warnings,id):0;}
int ss_app_audio_hardware(ss_app *a, int bands) {
    size_t i;
    if(!a || ss_app_check_operation(a,SS_AUDIO_EDIT)!=SS_COMPLETE || (bands!=0 && bands!=3 && bands!=5)) return SS_ERROR;
    memset(&a->audio,0,sizeof(a->audio)); a->audio.bands=bands;
    a->audio.sources=4; a->audio.qualified=bands>0; a->audio.protection_preserved=1;
    a->audio.min_gain=-6; a->audio.max_gain=6; a->audio.min_frequency=20; a->audio.max_frequency=20000;
    a->audio.min_q=0.3; a->audio.max_q=4; a->audio_preamp=0;
    for(i=0;i<(size_t)bands;i++) {a->audio_frequency[i]=60.0*(1u<<(i*2)); a->audio_gain[i]=0; a->audio_q[i]=1;}
    return SS_COMPLETE;
}
static int centi(double v) {return (int)(v*100+(v>=0?.5:-.5));}
int ss_app_audio_apply(ss_app *a, int source, const double *f, const double *g, const double *q, size_t n, double preamp) {
    int before[49], after[49]; size_t i;
    if(!a || !ss_security_operation("audio-adjustment",a->mode) || ss_app_check_operation(a,SS_AUDIO_EDIT)!=SS_COMPLETE || !ss_audio_validate(&a->audio,source,f,g,q,n,preamp)) return fail(a,SS_APPLICABILITY);
    for(i=0;i<n;i++) {
        if(fabs(f[i]*100-centi(f[i]))>0.000001 || fabs(g[i]*100-centi(g[i]))>0.000001 || fabs(q[i]*100-centi(q[i]))>0.000001 || (a->audio.bands==3 && (f[i]!=a->audio_frequency[i] || q[i]!=1))) return fail(a,SS_APPLICABILITY);
    }
    if(fabs(preamp*100-centi(preamp))>0.000001) return fail(a,SS_APPLICABILITY);
    for(i=0;i<n;i++) {before[i*3]=centi(a->audio_frequency[i]); before[i*3+1]=centi(a->audio_gain[i]); before[i*3+2]=centi(a->audio_q[i]); after[i*3]=centi(f[i]); after[i*3+1]=centi(g[i]); after[i*3+2]=centi(q[i]);}
    before[n*3]=centi(a->audio_preamp); after[n*3]=centi(preamp);
    if(!a->journal || a->journal(a->journal_context,10,before,after,n*3+1,0,a->revision)!=1) return fail(a,SS_BACKUP);
    if(ss_app_check_operation(a,SS_AUDIO_EDIT)!=SS_COMPLETE) return SS_ERROR;
    memcpy(a->audio_frequency,f,n*sizeof(double)); memcpy(a->audio_gain,g,n*sizeof(double)); memcpy(a->audio_q,q,n*sizeof(double)); a->audio_preamp=preamp;
    if(a->journal(a->journal_context,12,before,after,n*3+1,0,a->revision)!=1) {a->blocked=1; return fail(a,SS_BACKUP);}
    a->events++; return SS_COMPLETE;
}
static int guard(ss_app *a, int op, int authorized, int backup) {
    if (ss_app_check_operation(a,op==SS_READ ? SS_ACTIVE_DIAGNOSTICS:SS_CONFIGURATION_EDIT)!=SS_COMPLETE) return SS_ERROR;
    int mode=a->mode==SS_SIMULATED && !connected(a) ? SS_DISCONNECTED : a->mode;
    int result=ss_safety_check(mode,op,authorized,1,1,voltage(a),a->motion.speed==0,ignition(a),backup,stable(a));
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
    if(a->apim_only)return;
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
static ss_app *create(int mode, const char *profile_id, int apim_only) {
    ss_app *a; size_t i;
    if (mode<SS_DISCONNECTED || mode>SS_LIVE_QUALIFIED || (!apim_only && !ss_definitions.profiles_count) || ss_definitions.modules_count>SS_MAX_MODULES || ss_definitions.pids_count>SS_MAX_PIDS || ss_definitions.config_count>SS_MAX_CONFIG) return NULL;
    a=(ss_app *)calloc(1,sizeof(*a));
    if (!a) return NULL;
    a->mode=mode; a->apim_only=apim_only; a->service_phase=-1;
    a->storage.total=128u*1024u*1024u; a->storage.available=64u*1024u*1024u;
    a->storage.minimum_free=8u*1024u*1024u; a->storage.recovery_reserve=8u*1024u*1024u;
    a->storage.writable=1; a->storage.policy_qualified=mode==SS_SIMULATED;
    a->storage_budget.installed=262144; a->storage_budget.journal=4194304; a->storage_budget.runtime=262144;
    if(mode!=SS_SIMULATED) memset(&a->storage,0,sizeof(a->storage));
    motion_scenario(a);
    a->transport.mode=mode; a->transport.context=&a->vehicle;
    a->transport.exchange=mode==SS_SIMULATED && !apim_only ? ss_virtual_exchange : NULL;
    for (i=0;i<ss_definitions.config_count;i++) a->config[i]=ss_definitions.config[i].initial;
    if (!apim_only && profile_id && ss_app_select_profile(a,profile_id)!=SS_COMPLETE) { free(a); return NULL; }
    if (!profile_id) poll(a);
    return a;
}
ss_app *ss_app_create(int mode,const char *profile_id) {return create(mode,profile_id,0);}
ss_app *ss_app_create_apim(int mode) {return create(mode,NULL,1);}
int ss_app_environment(ss_app *a,int homebrew) {
    if(!a || a->mode!=SS_SIMULATED || (homebrew!=0 && homebrew!=1))return SS_ERROR;
    a->homebrew=homebrew;return SS_COMPLETE;
}
int ss_app_homebrew_check(ss_app *a) {
    if(!a || !a->apim_only || a->homebrew!=1 || ss_app_check_operation(a,SS_INSTALL)!=SS_COMPLETE)return SS_ERROR;
    return SS_COMPLETE; /* Model permission only; no downloaded code execution. */
}
void ss_app_destroy(ss_app *a) { if (a) { memset(a,0,sizeof(*a)); free(a); } }
size_t ss_app_size(void) { return sizeof(ss_app); }
int ss_app_select_profile(ss_app *a, const char *id) {
    size_t i,j;
    if (!a || a->apim_only || !id) return SS_ERROR;
    if (a->blocked) return fail(a,SS_UNSTABLE);
    for (i=0;i<ss_definitions.profiles_count;i++) if (strcmp(id,ss_definitions.profiles[i].id)==0) break;
    if (i==ss_definitions.profiles_count) return fail(a,SS_APPLICABILITY);
    if (i!=a->profile) {
        a->profile=i; a->revision++; a->tick=0; a->token=0; a->backup_valid=0; a->tx=SS_TX_IDLE;
        a->scenario=SS_PARKED; a->service_phase=-1; a->service_result=0; a->recorded=0; a->received=0;
        for (j=0;j<ss_definitions.config_count;j++) a->config[j]=ss_definitions.config[j].initial;
    }
    motion_scenario(a); ss_poll_reset(&a->budget); poll(a); a->events++; a->error=SS_OK; return SS_COMPLETE;
}
int ss_app_scenario(ss_app *a, int scenario) {
    if (!a || a->mode!=SS_SIMULATED || scenario<0 || scenario>=SS_SCENARIO_COUNT) return SS_ERROR;
    a->sealed=1; a->scenario=scenario; motion_scenario(a); a->token=0; ss_poll_reset(&a->budget); poll(a); a->events++; return SS_COMPLETE;
}
int ss_app_step(ss_app *a, unsigned count) {
    unsigned i;
    if (a) a->sealed=1;
    if (!a || count<1 || count>120 || a->tick>1000000000u-count) return SS_ERROR;
    for (i=0;i<count;i++) {
        a->tick++; motion_scenario(a); poll(a);
        if ((a->service_phase>=0 && a->service_phase<3)) {
            if (guard(a,SS_SERVICE,1,1)!=SS_COMPLETE || a->scenario==SS_INTERRUPTED_WRITE || a->scenario==SS_READBACK_MISMATCH) {
                a->service_result=-1; a->service_phase=3;
            } else {
                a->service_phase++;
                if (a->service_phase==3) a->service_result=1;
            }
            if(a->service_phase==3) {
                int observed[2]={a->service_phase,a->service_result};
                if(!a->journal || a->journal(a->journal_context,a->service_result==1?22:23,observed,observed,2,0,a->revision)!=1 || a->service_result!=1) a->blocked=1;
            }
        }
    }
    if ((uint64_t)a->tick>a->expires) a->token=0;
    a->events++; return SS_COMPLETE;
}
int ss_app_navigate(ss_app *a, int menu) {
    if (!a || !ss_menu_name(menu)) return SS_ERROR;
    if (menu!=SS_GAUGES && menu!=SS_HOME && ss_motion_check(&a->motion,SS_LAYOUT_EDIT)!=0) return SS_ERROR;
    a->sealed=1; a->menu=ss_motion_surface(&a->motion)==0 ? menu:SS_GAUGES; a->events++; return SS_COMPLETE;
}
int ss_app_reset_timeline(ss_app *a) {
    if (!a || a->mode!=SS_SIMULATED) return SS_ERROR;
    a->tick=0; a->scenario=SS_PARKED; motion_scenario(a); a->token=0; a->recorded=0; a->received=0;
    a->service_phase=-1; a->service_result=0; a->events=1;
    a->vehicle.exchanges=0; memset(a->vehicle.network_exchanges,0,sizeof(a->vehicle.network_exchanges));
    ss_poll_reset(&a->budget); poll(a); return SS_COMPLETE;
}
int ss_app_restore(ss_app *a, const int *values, size_t count, unsigned revision, int blocked) {
    if (!a || a->mode!=SS_SIMULATED || a->sealed || a->restore_used || !config_valid(values,count) || (blocked!=0 && blocked!=1)) return SS_ERROR;
    a->restore_used=1; memcpy(a->config,values,count*sizeof(int)); a->revision=revision; a->blocked=blocked;
    a->token=0; a->backup_valid=0; a->tx=blocked ? SS_TX_UNKNOWN : SS_TX_IDLE;
    return SS_COMPLETE;
}
int ss_app_backup(ss_app *a) {
    if(a) a->sealed=1;
    if (!a || guard(a,SS_READ,0,0)!=SS_COMPLETE) return SS_ERROR;
    if (!stable(a)) return fail(a,SS_UNSTABLE);
    memcpy(a->backup,a->config,sizeof(a->config)); a->backup_revision=a->revision; a->backup_valid=1;
    a->events++; return SS_COMPLETE;
}
uint64_t ss_app_prepare(ss_app *a, unsigned mask, const int *values, size_t count, int archived_backup_verified) {
    int backup;
    if (!a || a->apim_only) return 0;
    a->token=0;
    if (!mask || (mask & ~profile(a)->config) || !config_valid(values,count)) { fail(a,SS_APPLICABILITY); return 0; }
    backup=archived_backup_verified==1 && a->backup_valid && a->backup_revision==a->revision && memcmp(a->backup,a->config,sizeof(a->config))==0;
    if (guard(a,SS_CONFIG,1,backup)!=SS_COMPLETE) return 0;
    {size_t field; for(field=0;field<ss_definitions.config_count;field++) if((mask & (1u<<field)) && !ss_security_feature(ss_definitions.config[field].id)) {fail(a,SS_UNSUPPORTED);return 0;}}
    a->pending_mask=mask; a->pending_revision=a->revision; a->expires=(uint64_t)a->tick+30;
    memcpy(a->pending,values,count*sizeof(int));
    a->serial++; if (a->serial==0) a->serial++;
    a->token=a->serial; a->tx=SS_TX_PREPARED; a->events++; return a->token;
}
void ss_app_journal(ss_app *a, ss_journal_sink sink, void *context) { if(a) {a->journal=sink; a->journal_context=context;} }
int ss_app_commit(ss_app *a, uint64_t token, int authorized) {
    size_t i;
    if (!a || !token || token!=a->token || (uint64_t)a->tick>a->expires) return fail(a,SS_AUTHORIZATION);
    if (authorized!=1 || !ss_security_operation("configuration",a->mode)) return fail(a,SS_AUTHORIZATION);
    a->token=0;
    if (guard(a,SS_CONFIG,authorized,a->backup_valid)!=SS_COMPLETE || a->revision!=a->pending_revision || a->revision==UINT_MAX) return SS_ERROR;
    if (!a->journal || a->journal(a->journal_context,0,a->config,a->pending,ss_definitions.config_count,a->pending_mask,a->revision)!=1) return fail(a,SS_BACKUP);
    /* Recheck immediately after durable pre-change storage, before dispatch. */
    if (guard(a,SS_CONFIG,authorized,a->backup_valid)!=SS_COMPLETE) return SS_ERROR;
    for (i=0;i<ss_definitions.config_count;i++) if (a->pending_mask & (1u<<i)) a->config[i]=a->pending[i];
    a->revision++; a->backup_valid=0; a->events++;
    a->tx=a->scenario==SS_INTERRUPTED_WRITE ? SS_TX_UNKNOWN : a->scenario==SS_READBACK_MISMATCH ? SS_TX_MISMATCH : SS_TX_VERIFIED;
    a->blocked=a->tx==SS_TX_UNKNOWN || a->tx==SS_TX_MISMATCH;
    if (a->journal(a->journal_context,a->tx,a->backup,a->config,ss_definitions.config_count,a->pending_mask,a->revision)!=1) { a->tx=SS_TX_UNKNOWN; a->blocked=1; return fail(a,SS_BACKUP); }
    if (a->tx==SS_TX_UNKNOWN) { a->scenario=SS_DISCONNECT; motion_scenario(a); poll(a); }
    return SS_COMPLETE;
}
int ss_app_reconcile(ss_app *a) {
    if (!a || a->mode!=SS_SIMULATED || a->scenario!=SS_PARKED || ss_motion_check(&a->motion,SS_LAYOUT_EDIT)!=0 || ss_app_check_operation(a,a->apim_only ? SS_PASSIVE_VIEW:SS_ACTIVE_DIAGNOSTICS)!=SS_COMPLETE) return fail(a,SS_UNSTABLE);
    a->blocked=0; a->tx=SS_TX_IDLE; a->token=0; a->events++; return SS_COMPLETE;
}
int ss_app_start_service(ss_app *a, const char *procedure, int authorized) {
    int before[2], after[2]={3,1};
    if (!a || a->apim_only || !ss_security_operation("synthetic-service",a->mode) || !procedure || strcmp(procedure,"virtual-indicator-check")!=0 || (a->service_phase>=0 && a->service_phase<3)) return fail(a,SS_UNSUPPORTED);
    if (guard(a,SS_SERVICE,authorized,1)!=SS_COMPLETE) return SS_ERROR;
    before[0]=a->service_phase; before[1]=a->service_result;
    if(!a->journal || a->journal(a->journal_context,20,before,after,2,0,a->revision)!=1) return fail(a,SS_BACKUP);
    a->service_phase=0; a->service_result=0; a->events++; return SS_COMPLETE;
}
int ss_app_receive(ss_app *a, int network, unsigned source, const uint8_t *bytes, size_t count, uint64_t ms) {
    double value; record *r;
    if (!a || a->apim_only || network<0 || network>4 || source>0x1fffffffu || ms>86400000u || (a->received && ms<a->last_receive_ms) || ss_pid_decode(bytes,count,&value)!=SS_COMPLETE) return SS_ERROR;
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
    writer w={out,capacity,0,0}; size_t i; int first, available; char storage_json[320], speed_json[40];
    if (!a || !out || capacity==0) return 0;
    if(a->mode==SS_SIMULATED && a->motion.integrity && isfinite(a->motion.speed)) (void)snprintf(speed_json,sizeof(speed_json),"%.2f",a->motion.speed);
    else (void)snprintf(speed_json,sizeof(speed_json),"null");
    if(a->mode==SS_SIMULATED) (void)snprintf(storage_json,sizeof(storage_json),"{\"total\":%llu,\"available\":%llu,\"minimum_free\":%llu,\"recovery_reserve\":%llu,\"fixture_only\":true}",(unsigned long long)a->storage.total,(unsigned long long)a->storage.available,(unsigned long long)a->storage.minimum_free,(unsigned long long)a->storage.recovery_reserve);
    else (void)snprintf(storage_json,sizeof(storage_json),"{\"total\":null,\"available\":null,\"minimum_free\":null,\"recovery_reserve\":null,\"status\":\"unmeasured; physical policy unqualified\",\"fixture_only\":false}");
    put(&w,"{\"application_abi\":2,\"engine\":\"shared-C99\",\"hardware_validated\":false,\"live_execution\":false,\"simulated\":%s,\"definition_revision\":",a->mode==SS_SIMULATED ? "true":"false");
    quoted(&w,ss_definitions.revision);
    put(&w,",\"profile_id\":"); quoted(&w,a->mode==SS_SIMULATED && !a->apim_only ? profile(a)->id : "unidentified");
    put(&w,",\"apim_only\":%s,\"environment\":\"%s\",\"external_ecus_simulated\":%s",a->apim_only?"true":"false",a->homebrew?"homebrew-enabled-model":"stock-restrictions-model",a->mode==SS_SIMULATED && !a->apim_only?"true":"false");
    put(&w,",\"tick\":%u,\"revision\":%u,\"scenario\":",a->tick,a->revision); quoted(&w,scenarios[a->scenario]);
    put(&w,",\"menu\":"); quoted(&w,menus[a->menu]); put(&w,",\"menus\":[");
    for (i=0;i<SS_MENU_COUNT;i++) { if(i) put(&w,","); quoted(&w,menus[i]); }
    put(&w,"],\"conditions\":{\"connected\":%s,\"voltage\":",connected(a)?"true":"false");
    if (a->mode==SS_SIMULATED) put(&w,"%.3f",voltage(a)); else put(&w,"null");
    put(&w,",\"stationary\":%s,\"ignition\":%s,\"stable\":%s},",a->mode==SS_SIMULATED && a->motion.integrity && a->motion.speed==0 ? "true":"false",a->mode==SS_SIMULATED && ignition(a)?"true":"false",a->mode==SS_SIMULATED && stable(a)?"true":"false");
    available=!a->apim_only && connected(a) && ignition(a) && stable(a);
    put(&w,"\"sensors\":{\"available\":%s,\"reason\":",available ? "true":"false");
    quoted(&w,a->apim_only ? "APIM-only mode; no external vehicle telemetry" : a->mode!=SS_SIMULATED ? "Physical transport unqualified" : a->scenario==SS_DISCONNECT ? "Disconnected" : a->scenario==SS_IGNITION_OFF ? "Ignition off" : a->scenario==SS_TIMEOUT ? "Response timeout" : a->scenario==SS_MALFORMED ? "Malformed response rejected" : "");
    for (i=0;i<ss_definitions.pids_count;i++) {
        put(&w,","); quoted(&w,ss_definitions.pids[i].id); put(&w,":");
        if (a->valid & (1u<<i)) put(&w,"%.6f",a->samples[i]); else put(&w,"null");
    }
    put(&w,"},\"modules\":["); first=1;
    if (a->mode==SS_SIMULATED && !a->apim_only) for (i=0;i<ss_definitions.modules_count;i++) if (profile(a)->modules & (1u<<i)) {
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
    if (a->mode==SS_SIMULATED && !a->apim_only) for (i=0;i<ss_definitions.config_count;i++) { if(i) put(&w,","); put(&w,"%d",a->config[i]); }
    put(&w,"],\"vehicle_state\":{\"gear\":%d,\"speed\":%s,\"fresh_park\":%s,\"surface\":%d,\"factory_priority\":%d},\"storage_policy\":%s,\"audio\":{\"bands\":%d,\"sources\":%d,\"qualified_fixture\":%s,\"preamp\":%.2f,\"gains\":[", a->motion.gear,speed_json,ss_motion_check(&a->motion,SS_LAYOUT_EDIT)==0?"true":"false",ss_motion_surface(&a->motion),a->motion.priority,storage_json,a->audio.bands,a->audio.sources,a->audio.qualified?"true":"false",a->audio_preamp);
    for(i=0;i<(size_t)a->audio.bands;i++) {if(i)put(&w,",");put(&w,"%.2f",a->audio_gain[i]);}
    put(&w,"],\"frequencies\":[");
    for(i=0;i<(size_t)a->audio.bands;i++) {if(i)put(&w,",");put(&w,"%.2f",a->audio_frequency[i]);}
    put(&w,"],\"q\":[");
    for(i=0;i<(size_t)a->audio.bands;i++) {if(i)put(&w,",");put(&w,"%.2f",a->audio_q[i]);}
    put(&w,"]},\"warnings\":["); first=1;
    for(i=0;i<SS_WARNING_SLOTS;i++) if(a->warnings.items[i].id) {
        const ss_warning *v=&a->warnings.items[i]; if(!first)put(&w,","); first=0;
        put(&w,"{\"id\":%u,\"priority\":%u,\"active\":%s,\"dismissed\":%s,\"notified\":%s,\"time_ms\":%llu}",v->id,v->priority,v->active?"true":"false",v->dismissed?"true":"false",v->notified?"true":"false",(unsigned long long)v->time_ms);
    }
    put(&w,"],\"virtual_bus_exchanges\":[%u,%u,%u,%u],\"configuration_mask\":%u,\"pid_mask\":%u,\"transaction_state\":%d,\"blocked\":%s,\"service\":{\"id\":\"virtual-indicator-check\",\"phase\":%d,\"completed\":%d,\"total\":3,\"result\":%d,\"simulated\":true},\"recorded_samples\":%lu,\"retained_samples\":%lu,\"provider_exchanges\":%u,\"events\":%u}",a->vehicle.network_exchanges[0],a->vehicle.network_exchanges[1],a->vehicle.network_exchanges[2],a->vehicle.network_exchanges[3],a->mode==SS_SIMULATED && !a->apim_only ? profile(a)->config:0,a->mode==SS_SIMULATED && !a->apim_only ? profile(a)->pids:0,a->tx,a->blocked?"true":"false",a->service_phase,a->service_phase<0 ? 0:a->service_phase,a->service_result,(unsigned long)a->recorded,(unsigned long)(a->recorded>SS_RECORDS ? SS_RECORDS:a->recorded),a->vehicle.exchanges,a->events);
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

int ss_app_surface(const ss_app *a) { return a ? ss_motion_surface(&a->motion) : 2; }
