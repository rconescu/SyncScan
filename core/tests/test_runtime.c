#ifdef NDEBUG
#undef NDEBUG
#endif
#include "syncscan/runtime.h"
#include <assert.h>
#include <string.h>
static unsigned render_count,release_count,notice_count,stop_count;static uint8_t saved[SS_RUNTIME_STATE];
static int render(void *c,const ss_app *a){char json[16384];(void)c;render_count++;return ss_app_snapshot(a,json,sizeof(json))?SS_COMPLETE:SS_ERROR;}
static int release(void *c){(void)c;release_count++;return SS_COMPLETE;}
static int notice(void *c,const char *s){(void)c;assert(!strcmp(s,"Discovery complete"));notice_count++;return SS_COMPLETE;}
static int save(void *c,const uint8_t *s,size_t n){(void)c;assert(n==sizeof(saved));memcpy(saved,s,n);return SS_COMPLETE;}
static int stop(void *c){(void)c;stop_count++;return SS_COMPLETE;}
static int failed(void *c){(void)c;return SS_ERROR;}
int main(void){
 ss_app *a=ss_app_create(SS_SIMULATED,ss_definitions.profiles[0].id);ss_runtime r;
 ss_platform p;ss_runtime_hooks h={0};unsigned m;
 assert(a);memset(&p,0,sizeof(p));p.render=render;p.release_display=release;h.notification=notice;h.save=save;h.shutdown=stop;
 assert(ss_runtime_internet_enabled()==0);
 assert(ss_runtime_boot(&r,a,p,h,100,480,3)==SS_ERROR);
 assert(ss_runtime_boot(&r,a,p,h,800,480,3)==SS_COMPLETE);
 assert(!r.registered);
 for(m=0;m<SS_MENU_COUNT;m++)assert(ss_runtime_touch(&r,m*800/6+10,470)==SS_COMPLETE);
 assert(ss_runtime_touch(&r,800,479)==SS_ERROR);assert(ss_runtime_touch(&r,0,10)==SS_ERROR);
 assert(ss_runtime_menu(&r,SS_GAUGES)==SS_COMPLETE);assert(ss_runtime_render(&r)==SS_COMPLETE);
 assert(ss_runtime_notify(&r,"Discovery complete",0)==SS_COMPLETE);assert(ss_runtime_notify(&r,"Discovery complete",900)==SS_ERROR);
 assert(ss_runtime_notify(&r,"Discovery complete",1000)==SS_COMPLETE);assert(notice_count==2);
 assert(ss_runtime_preferences(&r,3,1)==SS_COMPLETE);assert(ss_runtime_preferences(&r,8,1)==SS_ERROR);assert(ss_runtime_preferences(&r,0,2)==SS_ERROR);assert(ss_runtime_save(&r)==SS_COMPLETE);r.dashboard=0;r.night=0;assert(ss_runtime_restore(&r,saved,sizeof(saved))==SS_COMPLETE);assert(r.dashboard==3&&r.night==1);
 saved[8]^=1;assert(ss_runtime_restore(&r,saved,sizeof(saved))==SS_ERROR);saved[8]^=1;saved[14]^=1;assert(ss_runtime_restore(&r,saved,sizeof(saved))==SS_ERROR);
 assert(ss_app_scenario(a,SS_DRIVING)==SS_COMPLETE);assert(ss_runtime_menu(&r,SS_CONFIGURATION)==SS_ERROR);assert(ss_runtime_save(&r)==SS_ERROR);assert(ss_runtime_menu(&r,SS_GAUGES)==SS_COMPLETE);
 assert(ss_runtime_preferences(&r,0,0)==SS_ERROR);assert(r.dashboard==3&&r.night==1);
 assert(ss_app_scenario(a,SS_REVERSE)==SS_COMPLETE);m=render_count;assert(ss_runtime_render(&r)==SS_COMPLETE);assert(render_count==m&&release_count==1);assert(ss_runtime_touch(&r,0,479)==SS_ERROR);assert(ss_runtime_notify(&r,"Discovery complete",3000)==SS_ERROR);
 assert(ss_runtime_stop(&r)==SS_COMPLETE);assert(ss_runtime_stop(&r)==SS_COMPLETE);assert(stop_count==1);assert(ss_runtime_render(&r)==SS_ERROR);
 assert(ss_app_scenario(a,SS_PARKED)==SS_COMPLETE);h.registration=failed;assert(ss_runtime_boot(&r,a,p,h,800,480,3)==SS_ERROR);assert(r.faulted&&r.stopped);
 ss_app_destroy(a);return 0;
}
