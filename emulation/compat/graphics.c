/* Real guest UART requests -> isolated actual host Mesa -> checked RGBX rows.
 * Unknown operations or invalid replies fail visibly; no device success stubs.
 */
#include "graphics_api.h"
static unsigned graphics_sequence,graphics_uart_initialized;
static int graphics_receive(void *out,unsigned bytes,uint64_t end){unsigned char *p=out;
 while(bytes--){while(!(*(volatile u32 *)0x48020014&1)){if(ss_compat_milliseconds()>end)return -1;__asm__ volatile("yield");}
  if(*(volatile u32 *)0x48020014&0x1e)return -1;*p++=(unsigned char)*(volatile u32 *)0x48020000;}return 0;}
static int graphics_call(unsigned operation,const void *request,unsigned bytes,void *response,unsigned capacity,unsigned *size){
 struct ss_gl_message message;unsigned i;uint64_t end=ss_compat_milliseconds()+3000;
 if(bytes>SS_GL_MAX_PAYLOAD||capacity>SS_GL_MAX_PAYLOAD||(bytes&&!request)||(capacity&&!response)||!size)return service_fail(22);
 if(!graphics_uart_initialized){
  /* Public 16550 FCR: enable and initially clear FIFOs before any RPC. The
   * disabled one-byte RBR forced one chardev wakeup for each reply byte. */
  *(volatile u32 *)0x48020008=7;graphics_uart_initialized=1;
  text("SS_GRAPHICS_UART_FIFO_ENABLED\n");
 }
 message=(struct ss_gl_message){SS_GL_MAGIC,++graphics_sequence,operation,bytes,ss_gl_checksum(request,bytes)};
 for(i=0;i<sizeof(message);i++)uart_byte(((unsigned char *)&message)[i]);for(i=0;i<bytes;i++)uart_byte(((const unsigned char *)request)[i]);
 if(graphics_receive(&message,sizeof(message),end)||message.magic!=SS_GL_MAGIC||message.sequence!=graphics_sequence||message.operation!=operation||message.bytes>capacity||graphics_receive(response,message.bytes,end)||ss_gl_checksum(response,message.bytes)!=message.checksum){text("SS_GRAPHICS_PROTOCOL_FAILURE\n");return service_fail(5);}
 *size=message.bytes;return 0;
}
/* Keep each request/reply indivisible under the cooperative scheduler. Actual
 * host threads supply renderer TLS; these tags contain no host thread handles. */
int ss_gl_call(unsigned operation,const void *request,unsigned bytes,void *response,unsigned capacity,unsigned *size){
#ifdef SS_COMPAT_THREAD_GRAPHICS
 static unsigned executing;unsigned self=pthread_self();
 if(executing!=self){unsigned actual=0,n=0;if(graphics_call(SS_GL_EXECUTION_CONTEXT,&self,4,&actual,4,&n)||n!=4||actual!=self)return service_fail(5);executing=self;}
#endif
 return graphics_call(operation,request,bytes,response,capacity,size);
}
static int graphics_unpack(struct ss_window *w,unsigned index,unsigned y,const unsigned *row,unsigned size){unsigned x=0,i;u32 *pixels=(u32 *)w->pixels[index]+y*w->width;
 if(!size||size%8)return service_fail(5);for(i=0;i<size/4;i+=2){unsigned count=row[i],pixel=row[i+1];if(!count||count>(unsigned)w->width-x||(w->format!=8&&(pixel&0xff000000)))return service_fail(5);while(count--)pixels[x++]=pixel;}return x==(unsigned)w->width?0:service_fail(5);
}
static int graphics_post_complete(screen_window_t window,struct ss_window *w,screen_buffer_t buffer){
#ifdef SS_COMPAT_SCREEN_NATIVE_DIRTY
 int bounds[4]={0,0,w->width,w->height};return screen_post_window(window,buffer,1,bounds,0);
#else
 (void)w;return screen_post_window(window,buffer,0,0,0);
#endif
}
static int graphics_present(screen_window_t window,unsigned operation,unsigned display,unsigned surface){
 struct ss_window *w=window_for(window);unsigned row[SS_GL_MAX_PAYLOAD/4],y=0,index;screen_buffer_t buffer;
 if(!w||!w->buffers||(!(w->usage&38))||(operation==SS_GL_ROW&&(w->width!=800||w->height!=480)))return service_fail(22);
 if(operation==SS_GL_ROW&&w->format==8)return service_fail(48); /* Legacy RGB-only transport cannot present alpha. */
 index=(unsigned)(w->front+1)%(unsigned)w->buffers;buffer=buffer_handle(w,index);
#ifdef SS_COMPAT_GRAPHICS_DMA
 if(operation!=SS_GL_ROW&&w->format!=8){unsigned args[5]={display,surface,SS_GL_RAM_ADDRESS,(unsigned)w->width,(unsigned)w->height},result[2]={0},bytes=0;
  if(ss_gl_call(SS_EGL_RAM,args,20,result,8,&bytes)||bytes!=8||result[0]!=(unsigned)w->width*(unsigned)w->height*4)return service_fail(5);
  __asm__ volatile("dsb sy":::"memory");if(ss_gl_checksum((const unsigned char *)SS_GL_RAM_ADDRESS,result[0])!=result[1])return service_fail(5);memcpy(w->pixels[index],(const void *)SS_GL_RAM_ADDRESS,result[0]);
  return graphics_post_complete(window,w,buffer);
 }
#endif
 while(y<(unsigned)w->height){unsigned size;
  if(operation==SS_GL_ROW){if(ss_gl_call(operation,&y,4,row,sizeof(row),&size)||graphics_unpack(w,index,y,row,size))return -1;y++;}
  else {unsigned count=(unsigned)w->height-y,args[5]={display,surface,y,count>32?32:count,(unsigned)w->format},offset=4,done;
   if(ss_gl_call(w->format==8?SS_EGL_ROWS_FORMAT:SS_EGL_ROWS,args,w->format==8?20:16,row,sizeof(row),&size)||size<4||size%4||!(done=row[0])||done>args[3])return service_fail(5);
   for(unsigned i=0;i<done;i++){if(offset+4>size)return service_fail(5);unsigned bytes=row[offset/4];offset+=4;if(bytes>size-offset||graphics_unpack(w,index,y+i,row+offset/4,bytes))return service_fail(5);offset+=bytes;}
   if(offset!=size)return service_fail(5);y+=done;
  }
 }
 return graphics_post_complete(window,w,buffer);
}
int ss_gl_present(screen_window_t window){return graphics_present(window,SS_GL_ROW,0,0);}
