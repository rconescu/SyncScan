#include "services.h"
extern int puts(const char *);
static __UINT64_TYPE__ now(void){struct ss_timespec t;if(clock_gettime(2,&t))return 0;return (__UINT64_TYPE__)t.tv_sec*1000000000u+t.tv_nsec;}
int main(void){screen_context_t c,other;screen_window_t a,b;screen_buffer_t ab,bb;screen_display_t display,foreign;unsigned *pixels;int size[2]={2,2},value=1,got;__UINT64_TYPE__ start,end;unsigned i;
 if(screen_create_context(&c,0)||screen_create_context(&other,0)||screen_create_window(&a,c)||screen_create_window(&b,c))return 1;
 if(screen_set_window_property_iv(b,SCREEN_PROPERTY_ALPHA_MODE,&value)){puts("SS_WINDOW_PRESENT_PROPERTY_NOT_SUPPORTED");return 42;}
 if(screen_get_window_property_iv(b,SCREEN_PROPERTY_ALPHA_MODE,&got)||got!=1||screen_set_window_property_iv(a,SCREEN_PROPERTY_SIZE,size)||screen_set_window_property_iv(b,SCREEN_PROPERTY_SIZE,size)||screen_create_window_buffers(a,1)||screen_create_window_buffers(b,1)||screen_get_window_property_pv(a,SCREEN_PROPERTY_RENDER_BUFFERS,&ab)||screen_get_window_property_pv(b,SCREEN_PROPERTY_RENDER_BUFFERS,&bb))return 2;
 if(screen_get_buffer_property_pv(ab,SCREEN_PROPERTY_POINTER,(void **)&pixels))return 3;for(i=0;i<4;i++)pixels[i]=0x00ff0000;
 if(screen_get_buffer_property_pv(bb,SCREEN_PROPERTY_POINTER,(void **)&pixels))return 4;for(i=0;i<4;i++)pixels[i]=0x000000ff;
 if(screen_post_window(a,ab,0,0,0)||screen_post_window(b,bb,0,0,0)||*(volatile unsigned *)0x83000000!=0x000000ff)return 5;
 value=128;if(screen_set_window_property_iv(b,SCREEN_PROPERTY_GLOBAL_ALPHA,&value)||*(volatile unsigned *)0x83000000!=0xff7f0080)return 6;
 value=5;if(screen_set_window_property_iv(a,SCREEN_PROPERTY_ZORDER,&value)||*(volatile unsigned *)0x83000000!=0x00ff0000)return 7;
 value=6;if(screen_set_window_property_iv(b,SCREEN_PROPERTY_ZORDER,&value)||*(volatile unsigned *)0x83000000!=0xff7f0080)return 8;
 value=1;if(screen_set_window_property_iv(b,SCREEN_PROPERTY_SWAP_INTERVAL,&value)||screen_post_window(b,bb,0,0,0))return 9;start=now();if(screen_post_window(b,bb,0,0,0))return 10;end=now();if(end<start+16000000)return 11;
 if(screen_get_context_property_pv(c,SCREEN_PROPERTY_DISPLAYS,(void **)&display)||screen_get_context_property_pv(other,SCREEN_PROPERTY_DISPLAYS,(void **)&foreign)||screen_set_window_property_pv(a,SCREEN_PROPERTY_DISPLAY,(void **)&display)||screen_get_window_property_pv(a,SCREEN_PROPERTY_DISPLAY,(void **)&pixels)||pixels!=display)return 12;
 if(screen_set_window_property_pv(a,SCREEN_PROPERTY_DISPLAY,(void **)&foreign)!=-1||*__get_errno_ptr()!=1||screen_set_window_property_pv(a,SCREEN_PROPERTY_DISPLAY,(void *)0x60000000)!=-1||*__get_errno_ptr()!=14)return 13;
 value=2;if(screen_set_window_property_iv(a,SCREEN_PROPERTY_ALPHA_MODE,&value)!=-1||*__get_errno_ptr()!=48||screen_set_window_property_iv(a,SCREEN_PROPERTY_SWAP_INTERVAL,&value)!=-1||*__get_errno_ptr()!=48)return 14;
 value=256;if(screen_set_window_property_iv(a,SCREEN_PROPERTY_GLOBAL_ALPHA,&value)!=-1||*__get_errno_ptr()!=22)return 15;
 if(screen_destroy_window(a)||screen_destroy_window(b)||screen_destroy_context(c)||screen_destroy_context(other))return 16;
 puts("SS_ARM_REAL_WINDOW_RGBX_OPACITY_ZORDER_CADENCE_DISPLAY_AUTHORITY_PASS");return 0;
}
