#include "services.h"
extern int puts(const char *);
int main(void){screen_context_t c,foreign;screen_window_t w;screen_buffer_t b[2];unsigned *a,*d,i,x,y;int size[2]={5,5},usage=14,rect[]={1,1,2,1,3,3,4,2,5,0,6,2,7,3,8,2,0},down[]={1,0,2,0,3,5,4,4,5,0,6,1,7,5,8,4,0},right[]={1,0,2,0,3,4,4,1,5,1,6,0,7,4,8,1,0},unknown[]={12,0,0},scale[]={3,3,4,2,7,2,8,2,0},duplicate[]={1,0,1,1,0},negative[]={1,-1,0},valid_dirty[]={3,3,5,5},invalid_dirty[]={3,3,2,4};
 if(screen_create_context(&c,0)||screen_create_context(&foreign,0)||screen_create_window(&w,c)||screen_set_window_property_iv(w,SCREEN_PROPERTY_SIZE,size)||screen_set_window_property_iv(w,SCREEN_PROPERTY_USAGE,&usage)||screen_create_window_buffers(w,2)||screen_get_window_property_pv(w,SCREEN_PROPERTY_RENDER_BUFFERS,b)||screen_get_buffer_property_pv(b[0],SCREEN_PROPERTY_POINTER,(void **)&a)||screen_get_buffer_property_pv(b[1],SCREEN_PROPERTY_POINTER,(void **)&d))return 1;
 for(i=0;i<25;i++){a[i]=i+1;d[i]=0;}if(screen_blit(c,b[1],b[0],rect)||screen_flush_blits(c,1))return 2;
 for(y=0;y<5;y++)for(x=0;x<5;x++)if(d[y*5+x]!=((x<3&&y>=2&&y<4)?((y-2+1)*5+x+1+1):0))return 3;
 if(screen_blit(c,b[1],b[0],0))return 4;for(i=0;i<25;i++)if(d[i]!=i+1)return 5;
 if(screen_blit(c,b[0],b[0],down))return 6;for(y=0;y<5;y++)for(x=0;x<5;x++)if(a[y*5+x]!=(y?((y-1)*5+x+1):x+1))return 7;
 if(screen_blit(c,b[0],b[0],right)||a[0]!=1||a[1]!=1||a[2]!=2||a[3]!=3||a[4]!=4)return 8;
 if(screen_blit(c,b[1],b[0],unknown)!=-1||*__get_errno_ptr()!=48||screen_blit(c,b[1],b[0],scale)!=-1||*__get_errno_ptr()!=48||screen_blit(c,b[1],b[0],duplicate)!=-1||*__get_errno_ptr()!=22||screen_blit(c,b[1],b[0],negative)!=-1||*__get_errno_ptr()!=22||screen_blit(foreign,b[1],b[0],0)!=-1||*__get_errno_ptr()!=13||screen_blit(c,b[1],b[0],(void *)0x60000000)!=-1||*__get_errno_ptr()!=14)return 9;
 for(i=0;i<25;i++)if(d[i]!=i+1)return 10;
 if(screen_post_window(w,b[1],1,valid_dirty,0)||screen_post_window(w,b[1],1,invalid_dirty,0)!=-1||*__get_errno_ptr()!=22||screen_post_window(w,b[1],1,(void *)0x60000000,0)!=-1||*__get_errno_ptr()!=14||screen_post_window(w,b[1],0,0,0)!=-1||*__get_errno_ptr()!=48)return 11;
 if(screen_destroy_window(w)||screen_blit(c,b[1],b[0],0)!=-1||*__get_errno_ptr()!=22||screen_destroy_context(c)||screen_destroy_context(foreign))return 12;
 puts("SS_ARM_REAL_RECTANGULAR_SELF_OVERLAP_BLIT_NATIVE_DIRTY_REFUSALS_PASS");return 0;
}
