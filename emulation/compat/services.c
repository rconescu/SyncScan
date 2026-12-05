/* Independent single-process services. No QNX code or fabricated device reply.
 * Public interface facts: QNX Screen create/destroy and delay documentation.
 * This is an in-process reference service, NOT the QNX Screen server/protocol.
 */
#include "services.h"
static int service_error;
int *__get_errno_ptr(void){return &service_error;}
static int service_fail(int error){service_error=error;return -1;}
struct ss_screen_context {unsigned generation;void *events;unsigned count;};
static struct ss_screen_context screen_contexts[4];
struct ss_event {unsigned generation;int *data;};
static struct ss_event screen_events[4];
#ifdef SS_COMPAT_USB
extern int ss_usb_next_pointer(int *,int *,int *);
static unsigned usb_messages;
void ss_usb_evidence(const char *s){if(usb_messages++>=64)fail("USB diagnostic budget");text(s);}
#endif
static struct ss_event *event_for(screen_event_t h){
 uintptr_t v=(uintptr_t)h;unsigned i=v&255;if(i<81||i>84)return 0;
 struct ss_event *e=&screen_events[i-81];return e->data&&e->generation==(v>>8)?e:0;
}
int screen_create_event(screen_event_t *out){
 unsigned i;if(!out)return service_fail(22);*out=0;
 for(i=0;i<4;i++)if(!screen_events[i].data){struct ss_event *e=&screen_events[i];
  if(e->generation>=0x7fffff)return service_fail(75);
  e->data=calloc(16,sizeof(int));if(!e->data)return service_fail(12);e->generation++;
  *out=(void *)(uintptr_t)((e->generation<<8)|(81+i));return 0;
 }return service_fail(12);
}
int screen_destroy_event(screen_event_t h){struct ss_event *e=event_for(h);if(!e)return service_fail(22);free(e->data);e->data=0;return 0;}
static struct ss_screen_context *screen_context(screen_context_t handle){
 uintptr_t value=(uintptr_t)handle;unsigned index=(value&255);
 if(!index||index>4)return 0;
 struct ss_screen_context *c=&screen_contexts[index-1];
 return c->events && c->generation==(value>>8)?c:0;
}
int screen_create_context(screen_context_t *out,int flags){
 unsigned i;if(!out)return service_fail(22);*out=0;
 if(flags)return service_fail(95); /* Privileged/provider contexts unsupported. */
 if(*(volatile u32 *)0x58001014!=1)return service_fail(19);
 for(i=0;i<4;i++)if(!screen_contexts[i].events){
  struct ss_screen_context *c=&screen_contexts[i];
  if(c->generation>=0x7fffff)return service_fail(75);
  c->events=calloc(64,32);if(!c->events)return service_fail(12);
  c->generation++;c->count=0;
  *out=(void *)(uintptr_t)((c->generation<<8)|(i+1));return 0;
 }
 return service_fail(12);
}
int screen_destroy_context(screen_context_t handle){
 struct ss_screen_context *c=screen_context(handle);
 if(!c)return service_fail(22);
 if(c->count)return service_fail(16);
 free(c->events);c->events=0;return 0;
}
int screen_get_event(screen_context_t c,screen_event_t h,uint64_t timeout){
 struct ss_event *e=event_for(h);if(!screen_context(c)||!e)return service_fail(22);
 if(timeout)return service_fail(95); /* Blocking/threaded delivery not implemented. */
 e->data[0]=SCREEN_EVENT_NONE;
#ifdef SS_COMPAT_USB
 {int x,y,b,r=ss_usb_next_pointer(&x,&y,&b);if(r<0)return service_fail(5);
  if(r){e->data[0]=SCREEN_EVENT_POINTER;e->data[1]=x;e->data[2]=y;e->data[3]=b;}}
#endif
 return 0;
}
int screen_get_event_property_iv(screen_event_t h,int property,int *out){
 struct ss_event *e=event_for(h);if(!e||!out)return service_fail(22);
 if(property==SCREEN_PROPERTY_TYPE){*out=e->data[0];return 0;}
 if(e->data[0]==SCREEN_EVENT_POINTER&&property==SCREEN_PROPERTY_POSITION){out[0]=e->data[1];out[1]=e->data[2];return 0;}
 if(e->data[0]==SCREEN_EVENT_POINTER&&property==SCREEN_PROPERTY_BUTTONS){*out=e->data[3];return 0;}
 return service_fail(95);
}
/* Software fullscreen windows. No compositor/GPU/protected-buffer successes.
 * Numeric property facts from public QNX6.5/6.6 documentation; actual legacy
 * service ABI/protocol is not inferred. Token generations prevent stale reuse. */
struct ss_window {unsigned generation;struct ss_screen_context *owner;int width,height,format,usage,visible,buffers,front;void *pixels[2];};
static struct ss_window windows[4];static struct ss_window *active_window;
static struct ss_window *window_for(screen_window_t handle){
 uintptr_t v=(uintptr_t)handle;unsigned i=v&255;
 if(i<17||i>20)return 0;
 struct ss_window *w=&windows[i-17];return w->owner&&w->generation==(v>>8)?w:0;
}
static screen_buffer_t buffer_handle(struct ss_window *w,unsigned i){return (void *)(uintptr_t)((w->generation<<8)|((w-windows)*2+i+49));}
static struct ss_window *buffer_for(screen_buffer_t h,unsigned *index){
 uintptr_t v=(uintptr_t)h;unsigned n=v&255;if(n<49||n>56)return 0;
 struct ss_window *w=&windows[(n-49)/2];*index=(n-49)%2;
 return w->owner&&w->generation==(v>>8)&&*index<(unsigned)w->buffers?w:0;
}
int screen_create_window(screen_window_t *out,screen_context_t context){
 struct ss_screen_context *c=screen_context(context);unsigned i;
 if(!out||!c)return service_fail(22);*out=0;
 for(i=0;i<4;i++)if(!windows[i].owner){
  struct ss_window *w=&windows[i];if(w->generation>=0x7fffff)return service_fail(75);
  w->generation++;w->owner=c;w->width=800;w->height=480;w->format=9;w->usage=6;w->visible=1;w->buffers=0;w->front=-1;c->count++;
  *out=(void *)(uintptr_t)((w->generation<<8)|(i+17));return 0;
 }
 return service_fail(12);
}
int screen_destroy_window(screen_window_t h){
 struct ss_window *w=window_for(h);int i;if(!w)return service_fail(22);
 /* Scanout owns a separate fixed framebuffer: no DMA from freed heap. */
 for(i=0;i<w->buffers;i++){free(w->pixels[i]);w->pixels[i]=0;}
 if(active_window==w){*(volatile u32 *)0x58001040=0;active_window=0;}w->buffers=0;w->owner->count--;w->owner=0;return 0;
}
int screen_set_window_property_iv(screen_window_t h,int property,const int *p){
 struct ss_window *w=window_for(h);if(!w||!p)return service_fail(22);
 if(property==SCREEN_PROPERTY_BUFFER_SIZE||property==SCREEN_PROPERTY_SIZE||property==SCREEN_PROPERTY_SOURCE_SIZE){
  if(w->buffers)return service_fail(16);
  if(p[0]!=800||p[1]!=480)return service_fail(95);
  w->width=p[0];w->height=p[1];return 0;
 }
 if(property==SCREEN_PROPERTY_FORMAT){if(w->buffers)return service_fail(16);if(*p!=9)return service_fail(95);w->format=*p;return 0;}
 if(property==SCREEN_PROPERTY_USAGE){if(w->buffers)return service_fail(16);if(*p&~6)return service_fail(95);w->usage=*p;return 0;}
 if(property==SCREEN_PROPERTY_VISIBLE){if(*p!=0&&*p!=1)return service_fail(22);w->visible=*p;if(!*p&&active_window==w){*(volatile u32 *)0x58001040=0;active_window=0;}return 0;}
 return service_fail(95);
}
int screen_get_window_property_iv(screen_window_t h,int property,int *p){
 struct ss_window *w=window_for(h);if(!w||!p)return service_fail(22);
 if(property==SCREEN_PROPERTY_BUFFER_SIZE||property==SCREEN_PROPERTY_SIZE||property==SCREEN_PROPERTY_SOURCE_SIZE){p[0]=w->width;p[1]=w->height;return 0;}
 if(property==SCREEN_PROPERTY_FORMAT){*p=w->format;return 0;}
 if(property==SCREEN_PROPERTY_USAGE){*p=w->usage;return 0;}
 if(property==SCREEN_PROPERTY_VISIBLE){*p=w->visible;return 0;}
 return service_fail(95);
}
int screen_create_window_buffers(screen_window_t h,int count){
 struct ss_window *w=window_for(h);int i;if(!w||w->buffers||count<1||count>2)return service_fail(22);
 for(i=0;i<count;i++)if(!(w->pixels[i]=calloc((size_t)w->width*w->height,4))){while(i)free(w->pixels[--i]);return service_fail(12);}
 w->buffers=count;return 0;
}
int screen_get_window_property_pv(screen_window_t h,int property,void **p){
 struct ss_window *w=window_for(h);int i;if(!w||!p||!w->buffers)return service_fail(22);
 if(property!=SCREEN_PROPERTY_RENDER_BUFFERS)return service_fail(95);
 for(i=0;i<w->buffers;i++)p[i]=buffer_handle(w,(w->front+1+i)%w->buffers);return 0;
}
int screen_get_buffer_property_pv(screen_buffer_t h,int property,void **p){
 unsigned index;struct ss_window *w=buffer_for(h,&index);if(!w||!p)return service_fail(22);
 if(property!=SCREEN_PROPERTY_POINTER)return service_fail(95);
 if(!(w->usage&6))return service_fail(13);*p=w->pixels[index];return 0;
}
int screen_get_buffer_property_iv(screen_buffer_t h,int property,int *p){
 unsigned index;struct ss_window *w=buffer_for(h,&index);if(!w||!p)return service_fail(22);
 if(property!=SCREEN_PROPERTY_STRIDE)return service_fail(95);*p=w->width*4;return 0;
}
int screen_post_window(screen_window_t h,screen_buffer_t buffer,int count,const int *rects,int flags){
 struct ss_window *w=window_for(h),*owner;unsigned index,i;volatile u32 *d=(volatile u32 *)0x58001000;
 if(!w||flags||count<0||count>64||(count&&!rects))return service_fail(22);
 owner=buffer_for(buffer,&index);if(owner!=w)return service_fail(22);
 for(i=0;i<(unsigned)count;i++){const int *r=rects+i*4;if(r[0]<0||r[1]<0||r[2]<0||r[3]<0||r[0]>w->width-r[2]||r[1]>w->height-r[3])return service_fail(22);}
 if(w->visible){
  /* Every displayed byte comes from the real application render buffer. */
  memcpy((void *)0x83000000,w->pixels[index],(size_t)w->width*w->height*4);
  d[0x7c/4]=d[0x8c/4]=((w->height-1)<<16)|(w->width-1);d[0x80/4]=0x83000000;
  d[0xac/4]=d[0xb0/4]=1;d[0xa0/4]=17;__asm__ volatile("dsb sy":::"memory");d[0x40/4]=0x21;active_window=w;
 }
 w->front=(int)index;return 0;
}
int screen_flush_context(screen_context_t c,int flags){if(!screen_context(c)||flags)return service_fail(22);return 0;}
static uint64_t clock_ticks(void){unsigned lo,hi;__asm__ volatile("mrrc p15,0,%0,%1,c14":"=r"(lo),"=r"(hi));return (uint64_t)hi<<32|lo;}
static unsigned clock_frequency(void){unsigned f;__asm__ volatile("mrc p15,0,%0,c14,c0,0":"=r"(f));if(!f)fail("clock frequency unavailable");return f;}
static uint64_t clock_milliseconds(void){uint64_t rest,seconds=ss_udivrem(clock_ticks(),clock_frequency(),&rest);return seconds*1000+ss_udivrem(rest*1000,clock_frequency(),0);}
uint64_t ss_compat_milliseconds(void){return clock_milliseconds();}
unsigned delay(unsigned milliseconds){
 uint64_t start=clock_milliseconds();if(milliseconds>1000){service_error=22;return milliseconds;}
 while(clock_milliseconds()-start<milliseconds)__asm__ volatile("yield");
 return 0;
}
