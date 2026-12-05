/* Own installation/bootstrap client. No factory UI or physical access.
 * Real package reads interleave with actual USB input; reset then runs the
 * authenticated production ELF, not this colour test client. */
#include "services.h"
#include <stdint.h>
#include <unistd.h>
int ss_compat_install(void);
int ss_compat_stage_installed_boot(void);
int ss_usb_storage_present(void);
unsigned ss_fs_programmed_sectors(void);
#define SAY(s) write(1,s,sizeof(s)-1)
int main(void){screen_context_t context;screen_window_t window;screen_buffer_t b;screen_event_t event;void *buffers[2];uint32_t *pixels;unsigned x,y,i,down=0;
 if(screen_create_context(&context,0)||screen_create_window(&window,context)||screen_create_window_buffers(window,1)||screen_get_window_property_pv(window,SCREEN_PROPERTY_RENDER_BUFFERS,buffers))return 10;b=buffers[0];if(screen_get_buffer_property_pv(b,SCREEN_PROPERTY_POINTER,(void **)&pixels)||screen_create_event(&event))return 11;
 for(y=0;y<480;y++)for(x=0;x<800;x++)pixels[y*800+x]=x<267?0x00ff0000:x<534?0x0000ff00:0x000000ff;
 pixels[479*800+799]=1;if(screen_post_window(window,b,0,0,0))return 12;
 SAY("SS_HUB_INSTALL_BOOTSTRAP_STARTED\n");if(ss_compat_install()){if(ss_fs_programmed_sectors())return 40;SAY("SS_HUB_REJECT_NO_FILESYSTEM_WRITES\n");SAY("SS_HUB_INSTALL_INPUT_FAILED\n");return 39;}
 for(i=0;i<5000;i++){int type,position[2],buttons;
  if(screen_get_event(context,event,0)||screen_get_event_property_iv(event,SCREEN_PROPERTY_TYPE,&type))return 13;
  if(type==SCREEN_EVENT_POINTER){if(screen_get_event_property_iv(event,SCREEN_PROPERTY_POSITION,position)||screen_get_event_property_iv(event,SCREEN_PROPERTY_BUTTONS,&buttons))return 14;
   if(position[0]>=398&&position[0]<=402&&position[1]>=238&&position[1]<=242){if(buttons&1)down=1;else if(down)break;}}
  delay(1);
 }
 if(!down||i==5000)return 15;pixels[479*800+799]=0x77;if(screen_post_window(window,b,0,0,0))return 16;SAY("SS_USB_CONCURRENT_INSTALL_AND_INPUT_PASS\n");
 for(i=0;i<5000&&ss_usb_storage_present();i++){int ignored;if(screen_get_event(context,event,0)||screen_get_event_property_iv(event,SCREEN_PROPERTY_TYPE,&ignored))return 17;delay(1);}
 if(ss_usb_storage_present())return 18;
 if(ss_compat_stage_installed_boot()||screen_destroy_event(event)||screen_destroy_window(window)||screen_destroy_context(context))return 19;
 SAY("SS_HUB_INSTALL_CLEAN_EXIT_READY_FOR_RESET\n");return 0;
}
