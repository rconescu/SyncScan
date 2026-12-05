#include "services.h"
extern int puts(const char *);extern void *malloc(__SIZE_TYPE__);extern void free(void *);
int main(void){screen_context_t c,foreign;screen_window_t w;screen_buffer_t b;unsigned *pixels,i,x,y;int size[2]={5,4},usage=14,full[]={12,0x12345678,0},rect[]={5,1,6,1,7,2,8,2,12,(int)0x89abcdefu,0},bad[]={12,7,99,0,0},duplicate[]={12,0,12,1,0},alpha[]={9,128,0},*unterminated;
 if(screen_create_context(&c,0)||screen_create_context(&foreign,0)||screen_create_window(&w,c)||screen_set_window_property_iv(w,SCREEN_PROPERTY_SIZE,size)||screen_set_window_property_iv(w,SCREEN_PROPERTY_USAGE,&usage)||screen_create_window_buffers(w,1)||screen_get_window_property_pv(w,SCREEN_PROPERTY_RENDER_BUFFERS,&b)||screen_get_buffer_property_pv(b,SCREEN_PROPERTY_POINTER,(void **)&pixels))return 1;
 if(screen_fill(c,b,0)||screen_flush_blits(c,1))return 2;for(i=0;i<20;i++)if(pixels[i]!=0xffffffffu)return 3;
 if(screen_fill(c,b,full)||screen_fill(c,b,rect)||screen_flush_blits(c,0))return 4;
 for(y=0;y<4;y++)for(x=0;x<5;x++)if(pixels[y*5+x]!=((x>=1&&x<3&&y>=1&&y<3)?0x89abcdefu:0x12345678u))return 5;
 if(screen_fill(c,b,bad)!=-1||*__get_errno_ptr()!=48||screen_fill(c,b,duplicate)!=-1||*__get_errno_ptr()!=22||screen_fill(c,b,alpha)!=-1||*__get_errno_ptr()!=48||screen_fill(foreign,b,full)!=-1||*__get_errno_ptr()!=13||screen_fill(c,b,(void *)0x60000000)!=-1||*__get_errno_ptr()!=14||screen_flush_blits(c,2)!=-1||*__get_errno_ptr()!=48)return 6;
 unterminated=malloc(8);if(!unterminated)return 7;unterminated[0]=12;unterminated[1]=0;if(screen_fill(c,b,unterminated)!=-1||*__get_errno_ptr()!=14)return 8;free(unterminated);
 for(y=0;y<4;y++)for(x=0;x<5;x++)if(pixels[y*5+x]!=((x>=1&&x<3&&y>=1&&y<3)?0x89abcdefu:0x12345678u))return 9;
 if(screen_destroy_window(w)||screen_fill(c,b,full)!=-1||*__get_errno_ptr()!=22||screen_destroy_context(c)||screen_destroy_context(foreign))return 10;
 puts("SS_ARM_SCREEN_REAL_FULL_RECTANGLE_FILL_ATOMIC_REFUSALS_FLUSH_BOUNDS_PASS");return 0;
}
