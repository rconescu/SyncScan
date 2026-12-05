/* Owned executable using public opaque-handle interface, never factory code. */
#include "services.h"
#include <stddef.h>
extern ptrdiff_t write(int,const void *,size_t);
#define EMIT(s) (void)write(1,s,sizeof(s)-1)
int main(int argc,char **argv){
 screen_context_t handles[5],stale;screen_event_t events[5],old;int type;unsigned i;(void)argv;
 if(argc!=1)return 64;
 for(i=0;i<4;i++)if(screen_create_context(handles+i,0)||!handles[i])return 1;
 if(screen_create_context(handles+4,0)!=-1||handles[4])return 2;
 stale=handles[0];
 if(screen_destroy_context(stale)||screen_destroy_context(stale)!=-1)return 3;
 if(screen_create_context(handles,0)||handles[0]==stale)return 4;
 if(screen_destroy_context(stale)!=-1)return 5;
 for(i=0;i<4;i++)if(screen_destroy_context(handles[i]))return 6;
 if(screen_create_context(handles,1)!=-1||handles[0])return 7;
 if(screen_create_context(handles,0))return 8;
 for(i=0;i<4;i++)if(screen_create_event(events+i)||!events[i])return 9;
 if(screen_create_event(events+4)!=-1||events[4])return 10;
 if(screen_get_event(handles[0],events[0],1)!=-1)return 11;
 if(screen_get_event(handles[0],events[0],0)||screen_get_event_property_iv(events[0],SCREEN_PROPERTY_TYPE,&type)||type!=SCREEN_EVENT_NONE)return 12;
 old=events[0];if(screen_destroy_event(old)||screen_create_event(events)||events[0]==old||screen_destroy_event(old)!=-1)return 13;
 for(i=0;i<4;i++)if(screen_destroy_event(events[i]))return 14;
 if(screen_destroy_context(handles[0]))return 15;
 EMIT("SS_SCREEN_CONTEXT_LIFETIME_PASS\n");
 return 0;
}
