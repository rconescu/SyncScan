/* Own multi-context event client: real USB input must go to its visible target.
 * Colour buffers are internal hardware tests, never factory UI. */
#include "services.h"
#include <stdint.h>
#include <unistd.h>
#define SAY(s) write(1,s,sizeof(s)-1)
static int buffer(screen_window_t w,screen_buffer_t *b,uint32_t **p){void *buffers[2];if(screen_create_window_buffers(w,1)||screen_get_window_property_pv(w,SCREEN_PROPERTY_RENDER_BUFFERS,buffers)||screen_get_buffer_property_pv(buffers[0],SCREEN_PROPERTY_POINTER,(void **)p))return -1;*b=buffers[0];return 0;}
int main(void){screen_context_t a,b;screen_window_t back,front;screen_buffer_t ba,bb;screen_event_t ea,eb;uint32_t *pa,*pb;int size[2]={120,80},position[2]={350,200};unsigned x,y,i,pressed=0;
 if(screen_create_context(&a,0)||screen_create_context(&b,0)||screen_create_window(&back,a)||screen_create_window(&front,b)||screen_set_window_property_iv(front,SCREEN_PROPERTY_SIZE,size)||screen_set_window_property_iv(front,SCREEN_PROPERTY_POSITION,position)||buffer(back,&ba,&pa)||buffer(front,&bb,&pb))return 10;
 for(y=0;y<480;y++)for(x=0;x<800;x++)pa[y*800+x]=x<267?0x00ff0000:x<534?0x0000ff00:0x000000ff;
 pa[479*800+799]=1;for(i=0;i<120*80;i++)pb[i]=0x00778899;
 if(screen_post_window(back,ba,0,0,0)||screen_post_window(front,bb,0,0,0)||screen_create_event(&ea)||screen_create_event(&eb))return 11;
 SAY("SS_SCREEN_CONTEXT_ROUTE_READY\n");
 for(i=0;i<12000;i++){int type,p[2],buttons;
  if(screen_get_event(a,ea,0)||screen_get_event_property_iv(ea,SCREEN_PROPERTY_TYPE,&type))return 12;
  if(type==SCREEN_EVENT_POINTER){if(screen_get_event_property_iv(ea,SCREEN_PROPERTY_POSITION,p))return 13;if(p[0]>=398&&p[0]<=402&&p[1]>=238&&p[1]<=242){SAY("SS_SCREEN_CROSS_CONTEXT_INPUT_LEAK\n");return 31;}}
  if(screen_get_event(b,eb,0)||screen_get_event_property_iv(eb,SCREEN_PROPERTY_TYPE,&type))return 14;
  if(type==SCREEN_EVENT_POINTER){if(screen_get_event_property_iv(eb,SCREEN_PROPERTY_POSITION,p)||screen_get_event_property_iv(eb,SCREEN_PROPERTY_BUTTONS,&buttons))return 15;
   if(p[0]>=398&&p[0]<=402&&p[1]>=238&&p[1]<=242){if(buttons&1)pressed=1;else if(pressed){pa[479*800+799]=0x77;if(screen_post_window(back,ba,0,0,0))return 16;SAY("SS_SCREEN_ROUTED_USB_PRESS_RELEASE\n");return 0;}}
  }delay(1);
 }SAY("SS_SCREEN_ROUTING_TIMEOUT\n");return 17;
}
