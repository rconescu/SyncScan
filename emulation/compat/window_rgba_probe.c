#include "services.h"
extern int puts(const char *);
int main(void){screen_context_t c;screen_window_t under,over;screen_buffer_t a,b;unsigned *pixels;int size[2]={1,1},format=8,mode=1,opacity;unsigned expected;
 if(screen_create_context(&c,0)||screen_create_window(&under,c)||screen_create_window(&over,c))return 1;
 if(screen_set_window_property_iv(over,SCREEN_PROPERTY_FORMAT,&format)){puts("SS_RGBA_FORMAT_NOT_SUPPORTED");return 42;}
 if(screen_set_window_property_iv(under,SCREEN_PROPERTY_SIZE,size)||screen_set_window_property_iv(over,SCREEN_PROPERTY_SIZE,size)||screen_set_window_property_iv(over,SCREEN_PROPERTY_ALPHA_MODE,&mode)||screen_create_window_buffers(under,1)||screen_create_window_buffers(over,1)||screen_get_window_property_pv(under,SCREEN_PROPERTY_RENDER_BUFFERS,&a)||screen_get_window_property_pv(over,SCREEN_PROPERTY_RENDER_BUFFERS,&b))return 2;
 if(screen_get_buffer_property_pv(a,SCREEN_PROPERTY_POINTER,(void **)&pixels))return 3;*pixels=0xff0000ff;
 if(screen_get_buffer_property_pv(b,SCREEN_PROPERTY_POINTER,(void **)&pixels))return 4;*pixels=0x80800000;
 if(screen_post_window(under,a,0,0,0)||screen_post_window(over,b,0,0,0)||*(volatile unsigned *)0x83000000!=0xff80007f)return 5;
 mode=0;*pixels=0x80ff0000;if(screen_set_window_property_iv(over,SCREEN_PROPERTY_ALPHA_MODE,&mode)||screen_post_window(over,b,0,0,0)||*(volatile unsigned *)0x83000000!=0xff80007f)return 6;
 opacity=128;if(screen_set_window_property_iv(over,SCREEN_PROPERTY_GLOBAL_ALPHA,&opacity))return 7;expected=0xff4000bf;if(*(volatile unsigned *)0x83000000!=expected)return 8;
 *pixels=0x00000000;if(screen_post_window(over,b,0,0,0)||*(volatile unsigned *)0x83000000!=0xff0000ff)return 9;
 format=99;if(screen_set_window_property_iv(over,SCREEN_PROPERTY_FORMAT,&format)!=-1||*__get_errno_ptr()!=16)return 10;
 if(screen_destroy_window(under)||screen_destroy_window(over)||screen_destroy_context(c))return 11;
 puts("SS_ARM_RGBA_STRAIGHT_PREMULTIPLIED_ALPHA_GLOBAL_OPACITY_ACTUAL_PIXELS_PASS");return 0;
}
