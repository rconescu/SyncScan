#include "syncscan/runtime.h"
#include <string.h>
static uint32_t checksum(const uint8_t *p,size_t n){uint32_t h=2166136261u;size_t i;for(i=0;i<n;i++)h=(h^p[i])*16777619u;return h;}
static void put32(uint8_t *p,uint32_t n){unsigned i;for(i=0;i<4;i++)p[i]=(uint8_t)(n>>(i*8));}
static uint32_t get32(const uint8_t *p){return (uint32_t)p[0]|((uint32_t)p[1]<<8)|((uint32_t)p[2]<<16)|((uint32_t)p[3]<<24);}
int ss_runtime_internet_enabled(void){return SYNCSCAN_RADIO_INTERNET;}
int ss_runtime_boot(ss_runtime *r,ss_app *a,ss_platform p,ss_runtime_hooks h,unsigned w,unsigned height,unsigned profile){
 if(!r||!a||!p.render||!p.release_display||w<480||w>1920||height<272||height>1200)return SS_ERROR;
 memset(r,0,sizeof(*r));r->app=a;r->platform=p;r->hooks=h;r->width=w;r->height=height;r->profile_tag=profile;
 if(h.startup&&h.startup(h.context)!=SS_COMPLETE){r->faulted=1;return SS_ERROR;}r->started=1;
 if(h.registration){if(h.registration(h.context)!=SS_COMPLETE){r->faulted=1;(void)ss_runtime_stop(r);return SS_ERROR;}r->registered=1;}
 return SS_COMPLETE;
}
int ss_runtime_render(ss_runtime *r){
 int result;if(!r||!r->started||r->stopped||r->faulted)return SS_ERROR;
 if(ss_app_surface(r->app)==2){r->releases++;return r->platform.release_display(r->platform.context);}
 result=r->platform.render(r->platform.context,r->app);r->renders++;
 if(result!=SS_COMPLETE){r->faulted=1;r->releases++;(void)r->platform.release_display(r->platform.context);}
 return result;
}
int ss_runtime_menu(ss_runtime *r,unsigned menu){
 if(!r||!r->started||r->stopped||r->faulted||menu>=SS_MENU_COUNT||ss_app_surface(r->app)==2)return SS_ERROR;
 if(ss_app_navigate(r->app,(int)menu)!=SS_COMPLETE)return SS_ERROR;
 r->menu=menu;return SS_COMPLETE;
}
int ss_runtime_touch(ss_runtime *r,unsigned x,unsigned y){
 if(!r||x>=r->width||y>=r->height||y<r->height-64)return SS_ERROR;
 return ss_runtime_menu(r,(unsigned)((uint64_t)x*SS_MENU_COUNT/r->width));
}
int ss_runtime_notify(ss_runtime *r,const char *message,uint64_t now){
 size_t n=0;if(!r||!r->started||r->stopped||r->faulted||!message||!r->hooks.notification||ss_app_surface(r->app)==2)return SS_ERROR;
 while(n<=SS_RUNTIME_NOTICE&&message[n]){if((unsigned char)message[n]<32)return SS_ERROR;n++;}
 if(!n||n>SS_RUNTIME_NOTICE||(r->noticed&&(now<r->last_notice||now-r->last_notice<1000)))return SS_ERROR;
 if(r->hooks.notification(r->hooks.context,message)!=SS_COMPLETE)return SS_ERROR;
 r->noticed=1;r->last_notice=now;r->notifications++;return SS_COMPLETE;
}
int ss_runtime_save(ss_runtime *r){
 uint8_t state[SS_RUNTIME_STATE]={0};
 if(!r||!r->started||r->stopped||r->faulted||!r->hooks.save||r->dashboard>7||r->night>1||ss_app_check_operation(r->app,SS_STORAGE_EDIT)!=SS_COMPLETE)return SS_ERROR;
 memcpy(state,"SSSTATE",7);state[7]=1;put32(state+8,r->profile_tag);state[12]=(uint8_t)r->menu;state[13]=(uint8_t)r->dashboard;state[14]=(uint8_t)r->night;put32(state+20,checksum(state,20));
 return r->hooks.save(r->hooks.context,state,sizeof(state));
}
int ss_runtime_preferences(ss_runtime *r,unsigned dashboard,unsigned night){
 if(!r||!r->started||r->stopped||r->faulted||dashboard>7||night>1||ss_app_check_operation(r->app,SS_LAYOUT_EDIT)!=SS_COMPLETE)return SS_ERROR;
 r->dashboard=dashboard;r->night=night;return SS_COMPLETE;
}
int ss_runtime_restore(ss_runtime *r,const uint8_t *p,size_t n){
 if(!r||!r->started||r->stopped||r->faulted||!p||n!=SS_RUNTIME_STATE||memcmp(p,"SSSTATE",7)||p[7]!=1||get32(p+8)!=r->profile_tag||p[12]>=SS_MENU_COUNT||p[13]>7||p[14]>1||p[15]||get32(p+16)||get32(p+20)!=checksum(p,20))return SS_ERROR;
 /* Preferences only; no authorization, motion, transaction or queued operation is restored. */
 if(ss_runtime_menu(r,p[12])!=SS_COMPLETE)return SS_ERROR;
 r->dashboard=p[13];r->night=p[14];return SS_COMPLETE;
}
int ss_runtime_stop(ss_runtime *r){
 int result=SS_COMPLETE;if(!r||!r->started)return SS_ERROR;if(r->stopped)return SS_COMPLETE;
 r->releases++;if(r->platform.release_display(r->platform.context)!=SS_COMPLETE)result=SS_ERROR;
 if(r->hooks.shutdown&&r->hooks.shutdown(r->hooks.context)!=SS_COMPLETE)result=SS_ERROR;
 r->stopped=1;return result;
}
