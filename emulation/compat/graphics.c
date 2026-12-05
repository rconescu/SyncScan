/* Real guest UART requests -> isolated actual host Mesa -> checked RGBX rows.
 * Unknown operations or invalid replies fail visibly; no device success stubs.
 */
#include "graphics_api.h"
static unsigned graphics_sequence;
static int graphics_receive(void *out,unsigned bytes,uint64_t end){unsigned char *p=out;
 while(bytes--){while(!(*(volatile u32 *)0x48020014&1)){if(ss_compat_milliseconds()>end)return -1;__asm__ volatile("yield");}
  if(*(volatile u32 *)0x48020014&0x1e)return -1;*p++=(unsigned char)*(volatile u32 *)0x48020000;}return 0;}
int ss_gl_call(unsigned operation,const void *request,unsigned bytes,void *response,unsigned capacity,unsigned *size){
 struct ss_gl_message message;unsigned i;uint64_t end=ss_compat_milliseconds()+3000;
 if(bytes>SS_GL_MAX_PAYLOAD||capacity>SS_GL_MAX_PAYLOAD||(bytes&&!request)||(capacity&&!response)||!size)return service_fail(22);
 message=(struct ss_gl_message){SS_GL_MAGIC,++graphics_sequence,operation,bytes,ss_gl_checksum(request,bytes)};
 for(i=0;i<sizeof(message);i++)uart_byte(((unsigned char *)&message)[i]);for(i=0;i<bytes;i++)uart_byte(((const unsigned char *)request)[i]);
 if(graphics_receive(&message,sizeof(message),end)||message.magic!=SS_GL_MAGIC||message.sequence!=graphics_sequence||message.operation!=operation||message.bytes>capacity||graphics_receive(response,message.bytes,end)||ss_gl_checksum(response,message.bytes)!=message.checksum){text("SS_GRAPHICS_PROTOCOL_FAILURE\n");return service_fail(5);}
 *size=message.bytes;return 0;
}
static int graphics_present(screen_window_t window,unsigned operation,unsigned display,unsigned surface){
 struct ss_window *w=window_for(window);unsigned row[1600],y,index;screen_buffer_t buffer;
 if(!w||!w->buffers||(!(w->usage&38))||(operation==SS_GL_ROW&&(w->width!=800||w->height!=480)))return service_fail(22);
 index=(unsigned)(w->front+1)%(unsigned)w->buffers;buffer=buffer_handle(w,index);
 for(y=0;y<(unsigned)w->height;y++){unsigned size,x=0,i,args[3]={display,surface,y};u32 *pixels=(u32 *)w->pixels[index]+y*w->width;
  if(ss_gl_call(operation,operation==SS_GL_ROW?(const void *)&y:(const void *)args,operation==SS_GL_ROW?4:12,row,sizeof(row),&size)||!size||size%8)return -1;
  for(i=0;i<size/4;i+=2){unsigned count=row[i],pixel=row[i+1];if(!count||count>(unsigned)w->width-x||pixel&0xff000000)return service_fail(5);while(count--)pixels[x++]=pixel;}
  if(x!=(unsigned)w->width)return service_fail(5);
 }
 return screen_post_window(window,buffer,0,0,0);
}
int ss_gl_present(screen_window_t window){return graphics_present(window,SS_GL_ROW,0,0);}
