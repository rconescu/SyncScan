#include "syncscan/assurance.h"
#include <math.h>
#include <string.h>
#include <limits.h>
int ss_motion_check(const ss_motion *s, int activity) {
    if (!s || activity<SS_PASSIVE_VIEW || activity>SS_DEVELOPER) return 1;
    if (activity==SS_PASSIVE_VIEW) return 0;
    if (s->automatic!=1 || s->integrity!=1 || s->max_age_ms==0 || s->max_age_ms>2000 ||
        s->now_ms<s->observed_ms || s->now_ms-s->observed_ms>s->max_age_ms) return 2;
    if (s->gear!=SS_GEAR_PARK || !isfinite(s->speed) || s->speed!=0.0) return 3;
    if (s->ignition!=1 || s->priority!=SS_FACTORY_NONE) return 4;
    return 0;
}
int ss_motion_surface(const ss_motion *s) {
    if (!s) return 2;
    if (s->priority!=SS_FACTORY_NONE || s->gear==SS_GEAR_REVERSE) return 2;
    if (s->gear==SS_GEAR_DRIVE) return 1;
    return ss_motion_check(s,SS_LAYOUT_EDIT)==0 ? 0:1;
}
static int add(uint64_t *value, uint64_t extra) {
    if (UINT64_MAX-*value<extra) return 0;
    *value+=extra; return 1;
}
int ss_storage_preflight(const ss_partition *p, const ss_storage_budget *b, uint64_t *peak, uint64_t *remaining) {
    uint64_t required=0, reserve=0;
    if (!p || !b || !peak || !remaining) return 0;
    *peak=0; *remaining=0;
    if (p->policy_qualified!=1 || p->writable!=1 || p->available>p->total || b->existing>p->total-p->available || (b->external_staging!=0 && b->external_staging!=1)) return 0;
    if (!add(&required,b->installed) || !add(&required,b->extraction) || !add(&required,b->rollback) ||
        !add(&required,b->journal) || !add(&required,b->overhead) || !add(&required,b->runtime) ||
        (!b->external_staging && !add(&required,b->compressed)) ||
        !add(&reserve,p->minimum_free) || !add(&reserve,p->recovery_reserve) || !add(&required,reserve)) return 0;
    *peak=required;
    if (p->available<required) return 0;
    *remaining=p->available-required; return 1;
}
int ss_cleanup_eligible(int owned, int qualified, int regular, int symlink, int active, int unresolved, int hash) {
    return owned==1 && qualified==1 && regular==1 && symlink==0 && active==0 && unresolved==0 && hash==1;
}
int ss_change_transition(int from, int to, int durable, int authorized, int storage, int motion, int health) {
    if (from<0 || from>SS_CHANGE_RECONCILED || to<0 || to>SS_CHANGE_RECONCILED || from==to) return 0;
    if (to==SS_CHANGE_EXECUTING || to==SS_CHANGE_RECOVERING) {
        if (durable!=1 || authorized!=1 || storage!=1 || motion!=1) return 0;
    }
    if ((to==SS_CHANGE_COMPLETED || to==SS_CHANGE_RESTORED) && health!=1) return 0;
    switch(from) {
    case SS_CHANGE_PREPARING: return to==SS_CHANGE_VALIDATED || to==SS_CHANGE_FAILED;
    case SS_CHANGE_VALIDATED: return to==SS_CHANGE_AUTHORIZED || to==SS_CHANGE_FAILED;
    case SS_CHANGE_AUTHORIZED: return to==SS_CHANGE_EXECUTING || to==SS_CHANGE_FAILED;
    case SS_CHANGE_EXECUTING: return to==SS_CHANGE_VERIFYING || to==SS_CHANGE_INDETERMINATE;
    case SS_CHANGE_VERIFYING: return to==SS_CHANGE_COMPLETED || to==SS_CHANGE_FAILED || to==SS_CHANGE_INDETERMINATE;
    case SS_CHANGE_COMPLETED: case SS_CHANGE_FAILED:
        return to==SS_CHANGE_RECOVERING;
    case SS_CHANGE_INDETERMINATE: return to==SS_CHANGE_RECOVERING || (to==SS_CHANGE_RECONCILED && health==1);
    case SS_CHANGE_RECOVERING: return to==SS_CHANGE_RESTORED || to==SS_CHANGE_INDETERMINATE;
    default: return 0;
    }
}
int ss_undo_eligible(int reversible, int identity, int firmware, int values, int dependencies, int undone, int unresolved) {
    return reversible==1 && identity==1 && firmware==1 && values==1 && dependencies==1 && undone==0 && unresolved==0;
}
int ss_audio_validate(const ss_audio_caps *c, int source, const double *f, const double *g, const double *q, size_t n, double preamp) {
    size_t i; double maximum=0;
    if (!c || !f || !g || !q || c->qualified!=1 || c->protection_preserved!=1 || c->bands<1 || c->bands>16 ||
        n!=(size_t)c->bands || source<1 || source>31 || (source & (source-1)) || (c->sources & source)!=source ||
        !isfinite(preamp) || preamp>0 || preamp< -24 || !isfinite(c->min_gain) || !isfinite(c->max_gain) ||
        c->min_gain>c->max_gain || !isfinite(c->min_frequency) || !isfinite(c->max_frequency) || !isfinite(c->min_q) || !isfinite(c->max_q) || c->min_frequency<20 || c->max_frequency>20000 || c->min_frequency>=c->max_frequency ||
        c->min_q<=0 || c->max_q<c->min_q) return 0;
    for(i=0;i<n;i++) {
        if(!isfinite(f[i]) || !isfinite(g[i]) || !isfinite(q[i]) || f[i]<c->min_frequency || f[i]>c->max_frequency ||
            (i && f[i]<=f[i-1]) || g[i]<c->min_gain || g[i]>c->max_gain || q[i]<c->min_q || q[i]>c->max_q) return 0;
        if(g[i]>0) maximum+=g[i];
    }
    return preamp+maximum<=0; /* Conservative headroom, not measured acoustic safety. */
}
int ss_warning_observe(ss_warnings *w, unsigned id, unsigned priority, int active, int trusted, uint64_t now) {
    size_t i; ss_warning *item=NULL;
    if(!w || id==0 || id>64 || priority<1 || priority>3 || (active!=0 && active!=1) || trusted!=1 || (w->noticed && now<w->last_notice)) return 0;
    for(i=0;i<SS_WARNING_SLOTS;i++) if(w->items[i].id==id) {item=&w->items[i];break;}
    if(item && item->active==active) return 0;
    if(!item) {item=&w->items[w->cursor%SS_WARNING_SLOTS]; w->cursor=(w->cursor+1)%SS_WARNING_SLOTS; memset(item,0,sizeof(*item));}
    item->id=id; item->priority=priority; item->active=active; item->time_ms=now; item->dismissed=0; item->notified=0;
    if(!active || (w->noticed && now-w->last_notice<30000 && priority<=w->last_priority)) return 0;
    w->last_notice=now; w->noticed=1; w->last_priority=priority; item->notified=1; return 1;
}
int ss_warning_dismiss(ss_warnings *w, unsigned id) {
    size_t i; if(!w) return 0;
    for(i=0;i<SS_WARNING_SLOTS;i++) if(w->items[i].id==id) {w->items[i].dismissed=1; return 1;}
    return 0;
}
