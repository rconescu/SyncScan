#include "services.h"
extern int puts(const char *);
int main(void){screen_context_t c;screen_window_t w;screen_buffer_t b[2],stale;int size[2]={23,17},out[4]={91,0,0,91},count;
 if(screen_create_context(&c,0)||screen_create_window(&w,c))return 1;
 if(screen_get_window_property_iv(w,SCREEN_PROPERTY_RENDER_BUFFER_COUNT,&count)){puts("SS_BUFFER_INFO_NOT_SUPPORTED");return 42;}if(count)return 2;
 if(screen_set_window_property_iv(w,SCREEN_PROPERTY_SIZE,size)||screen_create_window_buffers(w,2)||screen_get_window_property_iv(w,SCREEN_PROPERTY_RENDER_BUFFER_COUNT,&count)||count!=2||screen_get_window_property_pv(w,SCREEN_PROPERTY_RENDER_BUFFERS,b))return 3;
 if(screen_get_buffer_property_iv(b[0],SCREEN_PROPERTY_BUFFER_SIZE,out+1)||out[0]!=91||out[1]!=23||out[2]!=17||out[3]!=91||screen_get_buffer_property_iv(b[1],SCREEN_PROPERTY_FORMAT,&count)||count!=9||screen_get_buffer_property_iv(b[0],SCREEN_PROPERTY_STRIDE,&count)||count!=92)return 4;
 if(screen_get_buffer_property_iv(b[0],SCREEN_PROPERTY_BUFFER_SIZE,(void *)0x60000000)!=-1||*__get_errno_ptr()!=14||screen_get_window_property_iv(w,SCREEN_PROPERTY_RENDER_BUFFER_COUNT,(void *)0x60000000)!=-1||*__get_errno_ptr()!=14||screen_get_buffer_property_iv(b[0],999,&count)!=-1||*__get_errno_ptr()!=48)return 5;
 stale=b[0];if(screen_destroy_window(w)||screen_get_buffer_property_iv(stale,SCREEN_PROPERTY_FORMAT,&count)!=-1||*__get_errno_ptr()!=22||screen_destroy_context(c))return 6;
 puts("SS_ARM_REAL_ALLOCATED_BUFFER_COUNT_DIMENSIONS_FORMAT_STRIDE_BOUNDS_PASS");return 0;
}
