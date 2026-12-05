#include "services.h"
extern int puts(const char *);
int main(void){screen_context_t c;screen_window_t under,over;screen_buffer_t a,b;unsigned *pixels;int size[2]={1,1},format=8,mode=0,trans=3;
 if(screen_create_context(&c,0)||screen_create_window(&under,c)||screen_create_window(&over,c)||screen_set_window_property_iv(over,SCREEN_PROPERTY_FORMAT,&format)||screen_set_window_property_iv(over,SCREEN_PROPERTY_ALPHA_MODE,&mode))return 1;
 if(screen_set_window_property_iv(over,SCREEN_PROPERTY_TRANSPARENCY,&trans)){puts("SS_TRANSPARENCY_NOT_SUPPORTED");return 42;}
 if(screen_set_window_property_iv(under,SCREEN_PROPERTY_SIZE,size)||screen_set_window_property_iv(over,SCREEN_PROPERTY_SIZE,size)||screen_create_window_buffers(under,1)||screen_create_window_buffers(over,1)||screen_get_window_property_pv(under,SCREEN_PROPERTY_RENDER_BUFFERS,&a)||screen_get_window_property_pv(over,SCREEN_PROPERTY_RENDER_BUFFERS,&b))return 2;
 if(screen_get_buffer_property_pv(a,SCREEN_PROPERTY_POINTER,(void **)&pixels))return 3;*pixels=0xff0000ff;if(screen_get_buffer_property_pv(b,SCREEN_PROPERTY_POINTER,(void **)&pixels))return 4;*pixels=0x80ff0000;
 if(screen_post_window(under,a,0,0,0)||screen_post_window(over,b,0,0,0)||*(volatile unsigned *)0x83000000!=0xff80007f)return 5;
 trans=4;if(screen_set_window_property_iv(over,SCREEN_PROPERTY_TRANSPARENCY,&trans)||*(volatile unsigned *)0x83000000!=0xffff0000)return 6;
 trans=5;if(screen_set_window_property_iv(over,SCREEN_PROPERTY_TRANSPARENCY,&trans)||*(volatile unsigned *)0x83000000!=0xff0000ff)return 7;
 trans=0;if(screen_set_window_property_iv(over,SCREEN_PROPERTY_TRANSPARENCY,&trans)||*(volatile unsigned *)0x83000000!=0x80ff0000)return 8;
 trans=2;if(screen_set_window_property_iv(over,SCREEN_PROPERTY_TRANSPARENCY,&trans)!=-1||*__get_errno_ptr()!=48)return 9;
 if(screen_destroy_window(under)||screen_destroy_window(over)||screen_destroy_context(c))return 10;
 puts("SS_ARM_REAL_SOURCE_OVER_SOURCE_REPLACE_OPAQUE_DISCARD_PIXEL_MODES_PASS");return 0;
}
