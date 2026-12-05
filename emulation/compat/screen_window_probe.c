/* Owned API integration test; no Ford artwork, factory response or mock UI. */
#include "services.h"
#include <stddef.h>
extern ptrdiff_t write(int,const void *,size_t);
int main(int argc,char **argv){
 screen_context_t ctx;screen_window_t window;screen_buffer_t buffers[2];
 unsigned *pixels;unsigned x,y;int size[2]={800,480},format=SCREEN_FORMAT_RGBX8888,stride;
 int rectangle[4]={0,0,800,480},bad[4]={799,0,2,1},unsupported=6;
 volatile unsigned *boots=(volatile unsigned *)0x80e80000;
 (void)argv;if(argc!=1)return 64;
 if(screen_create_context(&ctx,0)||screen_create_window(&window,ctx))return 1;
 if(screen_destroy_context(ctx)!=-1)return 2;
 if(screen_set_window_property_iv(window,SCREEN_PROPERTY_FORMAT,&unsupported)!=-1)return 3;
 if(screen_set_window_property_iv(window,SCREEN_PROPERTY_BUFFER_SIZE,size)||screen_set_window_property_iv(window,SCREEN_PROPERTY_FORMAT,&format)||screen_create_window_buffers(window,2))return 4;
 if(screen_get_window_property_pv(window,SCREEN_PROPERTY_RENDER_BUFFERS,(void **)buffers)||buffers[0]==buffers[1])return 5;
 if(screen_get_buffer_property_pv(buffers[0],SCREEN_PROPERTY_POINTER,(void **)&pixels)||screen_get_buffer_property_iv(buffers[0],SCREEN_PROPERTY_STRIDE,&stride)||stride!=3200)return 6;
 ++*boots;
 for(y=0;y<480;y++)for(x=0;x<800;x++)pixels[y*800+x]=x<267?0x00ff0000:x<534?0x0000ff00:0x000000ff;
 pixels[479*800+799]=*boots;
 if(screen_post_window(window,buffers[0],1,bad,0)!=-1)return 7;
 if(screen_post_window(window,buffers[0],1,rectangle,0)||screen_flush_context(ctx,0))return 8;
 {screen_buffer_t next[2];if(screen_get_window_property_pv(window,SCREEN_PROPERTY_RENDER_BUFFERS,(void **)next)||next[0]!=buffers[1])return 9;}
 (void)write(1,"SS_SCREEN_REAL_BUFFER_POSTED\n",28);
#ifdef SS_COMPAT_USB_CLIENT
 {screen_event_t event;unsigned i,down=0;if(screen_create_event(&event))return 10;
  for(i=0;i<12000;i++){int type,position[2],buttons;
   if(screen_get_event(ctx,event,0)||screen_get_event_property_iv(event,SCREEN_PROPERTY_TYPE,&type))return 11;
   if(type==SCREEN_EVENT_POINTER){
    if(screen_get_event_property_iv(event,SCREEN_PROPERTY_POSITION,position)||screen_get_event_property_iv(event,SCREEN_PROPERTY_BUTTONS,&buttons))return 12;
    if(position[0]>=398&&position[0]<=402&&position[1]>=238&&position[1]<=242){if(buttons&1)down=1;else if(down){
     pixels[479*800+799]=0x77;if(screen_post_window(window,buffers[0],1,rectangle,0))return 13;
     {const char s[]="SS_SCREEN_ACTUAL_USB_PRESS_RELEASE_CONSUMED\n";write(1,s,sizeof(s)-1);}break;}}
   }delay(1);
  }if(i==12000)return 14;
 }
#endif
 /* Host reset exercises real process re-entry, not a guessed boot state. */
 while(1){__asm__ volatile("yield");}
}
