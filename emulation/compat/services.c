/* Independent single-process services. No QNX code or fabricated device reply.
 * Public interface facts: QNX Screen create/destroy and delay documentation.
 * This is an in-process reference service, NOT the QNX Screen server/protocol.
 */
#include "services.h"
#ifdef SS_COMPAT_THREADS
#define service_error (*ss_thread_errno())
#else
static int service_error;
#endif
int *__get_errno_ptr(void){return &service_error;}
static int service_fail(int error){service_error=error;return -1;}
struct ss_screen_context {unsigned generation;void *events;unsigned count,head,tail;
#ifdef SS_COMPAT_THREAD_EVENTS
 unsigned waiting;
#endif
};
static struct ss_screen_context screen_contexts[4];
struct ss_event {unsigned generation;int *data;
#ifdef SS_COMPAT_THREAD_EVENTS
 unsigned waiting;
#endif
};
static struct ss_event screen_events[4];
static struct ss_screen_context *pointer_context(int,int,int);
#ifdef SS_COMPAT_USB
extern int ss_usb_next_pointer(int *,int *,int *);
#ifdef SS_COMPAT_SCREEN_EVENT_WINDOW
extern int ss_usb_next_pointer_details(int *,int *,int *,int *);
static int ss_queue_pointer_details(int,int,int,int);
#endif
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
  if(e->generation>=0x7fffff)return service_fail(79);
  #ifdef SS_COMPAT_THREAD_EVENTS
  e->waiting=0;
#endif
  e->data=calloc(16,sizeof(int));if(!e->data)return service_fail(12);e->generation++;
  *out=(void *)(uintptr_t)((e->generation<<8)|(81+i));return 0;
 }return service_fail(12);
}
int screen_destroy_event(screen_event_t h){struct ss_event *e=event_for(h);if(!e)return service_fail(22);
#ifdef SS_COMPAT_THREAD_EVENTS
 if(e->waiting)return service_fail(16);
#endif
 free(e->data);e->data=0;return 0;}
static struct ss_screen_context *screen_context(screen_context_t handle){
 uintptr_t value=(uintptr_t)handle;unsigned index=(value&255);
 if(!index||index>4)return 0;
 struct ss_screen_context *c=&screen_contexts[index-1];
 return c->events && c->generation==(value>>8)?c:0;
}
#ifdef SS_COMPAT_SCREEN_DISPLAY
/* Actual retained Qt QNX createDisplays calls property59 DISPLAY_COUNT.
 * The qualified reference machine has exactly one actual800x480 DISPC output;
 * enabled scanout/window visibility is separate from display existence. */
static struct ss_screen_context *display_context(screen_display_t display){u32 value=(u32)display,index=value&255;if(index<113||index>116)return 0;return screen_context((void *)((value&~255u)|(index-112)));}
int screen_get_context_property_pv(screen_context_t handle,int property,void **out){u32 value=(u32)handle;
 if(!screen_context(handle))return service_fail(22);if(property!=SCREEN_PROPERTY_DISPLAYS)return service_fail(48);
 if(!out||((u32)out&3)||!ss_user_writable((u32)out,4))return service_fail(14);
 if(*(volatile u32 *)0x58001014!=1)return service_fail(19);
 *out=(void *)((value&~255u)|((value&255u)+112));return 0;
}
int screen_get_display_property_cv(screen_display_t display,int property,int length,char *out){
 static const char identity[]="syncscan-omap5-dispc-0"; /* actual QEMU device type/instance, not an APIM serial */
 if(!display_context(display))return service_fail(22);if(property!=SCREEN_PROPERTY_ID_STRING)return service_fail(48);
 if(length<=0)return service_fail(22);if(length>4096)return service_fail(48);if((unsigned)length<sizeof(identity))return service_fail(34);
 if(!out||!ss_user_writable((u32)out,sizeof(identity)))return service_fail(14);memcpy(out,identity,sizeof(identity));return 0;
}
/* Independently declared documented legacy6.6 mode ABI, not a copied SDK.
 * Public _screen_mode reference:14uint32 words. The actual DISPC output is
 * progressive800x480 and its timer schedules16666667ns (rounded60Hz).
 * https://www.qnx.com/developers/docs/6.6.0.update/com.qnx.doc.screen/topic/struct__screen__mode.html
 */
struct ss_reference_display_mode {u32 width,height,refresh,interlaced,aspect[2],flags,index,reserved[6];};
typedef char ss_reference_mode_layout[sizeof(struct ss_reference_display_mode)==56&&__builtin_offsetof(struct ss_reference_display_mode,refresh)==8&&__builtin_offsetof(struct ss_reference_display_mode,flags)==24?1:-1];
int screen_get_display_property_pv(screen_display_t display,int property,void **out){
 static const struct ss_reference_display_mode mode={800,480,60,0,{5,3},1,0,{0,0,0,0,0,0}};
 if(!display_context(display))return service_fail(22);if(property!=SCREEN_PROPERTY_MODE)return service_fail(48);
 if(!out||((u32)out&3)||!ss_user_writable((u32)out,sizeof(mode)))return service_fail(14);memcpy(out,&mode,sizeof(mode));return 0;
}
int screen_get_display_property_iv(screen_display_t display,int property,int *out){
 unsigned bytes=(property==SCREEN_PROPERTY_SIZE||property==SCREEN_PROPERTY_PHYSICAL_SIZE)?8:4;
 if(!display_context(display))return service_fail(22);if(property!=SCREEN_PROPERTY_SIZE&&property!=SCREEN_PROPERTY_ROTATION&&property!=SCREEN_PROPERTY_PHYSICAL_SIZE)return service_fail(48);
 if(!out||((u32)out&3)||!ss_user_writable((u32)out,bytes))return service_fail(14);
 if(property==SCREEN_PROPERTY_ROTATION){*out=0;return 0;} /* actual unrotated scanout */
 if(property==SCREEN_PROPERTY_PHYSICAL_SIZE){/* Defined virtual panel: approx8-inch5:3, rounded mm. Not an Owner APIM measurement. */out[0]=174;out[1]=104;return 0;}
 out[0]=800;out[1]=480;return 0;
}
int screen_get_context_property_iv(screen_context_t handle,int property,int *out){
 if(!screen_context(handle))return service_fail(22);
 if(property!=SCREEN_PROPERTY_DISPLAY_COUNT)return service_fail(48);
 if(!out||((u32)out&3)||!ss_user_writable((u32)out,4))return service_fail(14);
 if(*(volatile u32 *)0x58001014!=1)return service_fail(19);
 *out=1;return 0;
}
#endif
int screen_create_context(screen_context_t *out,int flags){
 unsigned i;if(!out)return service_fail(22);*out=0;
 if(flags)return service_fail(48); /* Privileged/provider contexts unsupported. */
 if(*(volatile u32 *)0x58001014!=1)return service_fail(19);
 for(i=0;i<4;i++)if(!screen_contexts[i].events){
  struct ss_screen_context *c=&screen_contexts[i];
  if(c->generation>=0x7fffff)return service_fail(79);
  c->events=calloc(64,32);if(!c->events)return service_fail(12);
  c->generation++;c->count=c->head=c->tail=0;
#ifdef SS_COMPAT_THREAD_EVENTS
  c->waiting=0;
#endif
  *out=(void *)(uintptr_t)((c->generation<<8)|(i+1));return 0;
 }
 return service_fail(12);
}
int screen_destroy_context(screen_context_t handle){
 struct ss_screen_context *c=screen_context(handle);
 if(!c)return service_fail(22);
 if(c->count
#ifdef SS_COMPAT_THREAD_EVENTS
 ||c->waiting
#endif
 )return service_fail(16);
 free(c->events);c->events=0;return 0;
}
#ifdef SS_COMPAT_THREAD_EVENTS
static uint64_t clock_nanoseconds(void);
/* Timeout is nanoseconds, zero polls and UINT64_MAX waits for actual input.
 * Positive reference waits are bounded to one second. Actual queue/USB polling
 * continues across context yields; no fabricated event wakes a caller. */
int screen_get_event(screen_context_t c,screen_event_t h,uint64_t timeout){
 struct ss_screen_context *context=screen_context(c);struct ss_event *e=event_for(h);int result=0;uint64_t start;
 if(!context||!e)return service_fail(22);if(e->waiting)return service_fail(16);
 if(timeout>1000000000ULL&&timeout!=~(uint64_t)0)return service_fail(48);
 start=clock_nanoseconds();e->waiting=pthread_self();context->waiting++;
 for(;;){e->data[0]=SCREEN_EVENT_NONE;
#ifdef SS_COMPAT_USB
#ifdef SS_COMPAT_SCREEN_EVENT_WINDOW
  {int x,y,b,wheel,r=ss_usb_next_pointer_details(&x,&y,&b,&wheel);if(r<0){result=service_fail(5);break;}if(r&&ss_queue_pointer_details(x,y,b,wheel)){result=-1;break;}}
#else
  {int x,y,b,r=ss_usb_next_pointer(&x,&y,&b);if(r<0){result=service_fail(5);break;}
   if(r){struct ss_screen_context *target=pointer_context(x,y,b);if(target){unsigned next=(target->head+1)%64;int *row=(int *)target->events+target->head*8;
    if(next==target->tail){result=service_fail(11);break;}row[0]=SCREEN_EVENT_POINTER;row[1]=x;row[2]=y;row[3]=b;target->head=next;}}}
#endif
#endif
  if(context->tail!=context->head){int *row=(int *)context->events+context->tail*8;memcpy(e->data,row,
#ifdef SS_COMPAT_SCREEN_EVENT_WINDOW
 8*sizeof(int)
#else
 4*sizeof(int)
#endif
 );context->tail=(context->tail+1)%64;break;}
  if(!timeout||(timeout!=~(uint64_t)0&&clock_nanoseconds()-start>=timeout))break;sched_yield();
 }
 context->waiting--;e->waiting=0;return result;
}
#else
int screen_get_event(screen_context_t c,screen_event_t h,uint64_t timeout){
 struct ss_screen_context *context=screen_context(c);struct ss_event *e=event_for(h);if(!context||!e)return service_fail(22);
 if(timeout)return service_fail(48); /* Blocking/threaded delivery not implemented. */
 e->data[0]=SCREEN_EVENT_NONE;
#ifdef SS_COMPAT_USB
 {int x,y,b,r=ss_usb_next_pointer(&x,&y,&b);if(r<0)return service_fail(5);
  if(r){struct ss_screen_context *target=pointer_context(x,y,b);if(target){unsigned next=(target->head+1)%64;int *row=(int *)target->events+target->head*8;
   if(next==target->tail)return service_fail(11);
   row[0]=SCREEN_EVENT_POINTER;row[1]=x;row[2]=y;row[3]=b;target->head=next;}}}
#endif
 if(context->tail!=context->head){int *row=(int *)context->events+context->tail*8;memcpy(e->data,row,
#ifdef SS_COMPAT_SCREEN_EVENT_WINDOW
 8*sizeof(int)
#else
 4*sizeof(int)
#endif
 );context->tail=(context->tail+1)%64;}
 return 0;
}
#endif
int screen_get_event_property_iv(screen_event_t h,int property,int *out){
 struct ss_event *e=event_for(h);
#ifdef SS_COMPAT_SCREEN_EVENT_WINDOW
 {unsigned bytes=(property==SCREEN_PROPERTY_POSITION||property==SCREEN_PROPERTY_SOURCE_POSITION)?8:4;
  if(!e)return service_fail(22);if(property!=SCREEN_PROPERTY_TYPE&&!(e->data[0]==SCREEN_EVENT_POINTER&&(property==SCREEN_PROPERTY_POSITION||property==SCREEN_PROPERTY_SOURCE_POSITION||property==SCREEN_PROPERTY_BUTTONS||property==SCREEN_PROPERTY_MOUSE_WHEEL)))return service_fail(48);
  if(!out||((u32)out&3)||!ss_user_writable((u32)out,bytes))return service_fail(14);
  if(property==SCREEN_PROPERTY_SOURCE_POSITION){out[0]=e->data[5];out[1]=e->data[6];return 0;}if(property==SCREEN_PROPERTY_MOUSE_WHEEL){*out=e->data[7];return 0;}
 }
#else
 if(!e||!out)return service_fail(22);
#endif
 if(property==SCREEN_PROPERTY_TYPE){*out=e->data[0];return 0;}
 if(e->data[0]==SCREEN_EVENT_POINTER&&property==SCREEN_PROPERTY_POSITION){out[0]=e->data[1];out[1]=e->data[2];return 0;}
 if(e->data[0]==SCREEN_EVENT_POINTER&&property==SCREEN_PROPERTY_BUTTONS){*out=e->data[3];return 0;}
 return service_fail(48);
}
#ifdef SS_COMPAT_SCREEN_USER_EVENTS
/* Independently scoped in-process USER notifications. Not privileged Screen
 * input injection or interprocess transport. The single process namespace is1;
 * no host PID, input-provider permission or cross-process authority is exposed.
 * TYPE47/USER8 corroborated by actual retained Qt shutdown call. */
int getpid(void){return 1;}
int screen_set_event_property_iv(screen_event_t handle,int property,const int *value){
 struct ss_event *e=event_for(handle);if(!e)return service_fail(22);
#ifdef SS_COMPAT_THREAD_EVENTS
 if(e->waiting)return service_fail(16);
#endif
 if(property!=SCREEN_PROPERTY_TYPE)return service_fail(48);
 if(!value||((u32)value&3)||!ss_user_readable((u32)value,4))return service_fail(14);
 if(*value!=SCREEN_EVENT_NONE&&*value!=SCREEN_EVENT_USER)return service_fail(48);
 memset(e->data,0,16*sizeof(int));e->data[0]=*value;return 0;
}
int screen_send_event(screen_context_t handle,screen_event_t event,int pid){
 struct ss_screen_context *c=screen_context(handle);struct ss_event *e=event_for(event);unsigned next;int *row;
 if(!c||!e)return service_fail(22);
#ifdef SS_COMPAT_THREAD_EVENTS
 if(e->waiting)return service_fail(16);
#endif
 if(pid!=getpid())return service_fail(3);
 if(e->data[0]!=SCREEN_EVENT_USER)return service_fail(48);
 next=(c->head+1)%64;if(next==c->tail)return service_fail(11);
 row=(int *)c->events+c->head*8;memcpy(row,e->data,8*sizeof(int));c->head=next;return 0;
}
#endif
/* Bounded software windows. No GPU/protected-buffer successes.
 * Numeric property facts from public QNX6.5/6.6 documentation; actual legacy
 * service ABI/protocol is not inferred. Token generations prevent stale reuse. */
struct ss_window {unsigned generation,order;struct ss_screen_context *owner;int width,height,x,y,format,usage,visible,buffers,front;void *pixels[2];
#ifdef SS_COMPAT_WINDOW_PRESENT
 int alpha_mode,global_alpha,swap_interval,z_order;
#ifdef SS_COMPAT_WINDOW_TRANSPARENCY
 int transparency;
#endif
 uint64_t last_post_ns;
#endif
#ifdef SS_COMPAT_WINDOW_GROUP
 unsigned group_exists;char group_name[64];
#endif
};
static struct ss_window windows[4];static unsigned window_order;
static int ss_window_above(const struct ss_window *a,const struct ss_window *b){
#ifdef SS_COMPAT_WINDOW_PRESENT
 if(a->z_order!=b->z_order)return a->z_order>b->z_order;
#endif
 return a->order>b->order;
}
static struct ss_window *pointer_capture;static unsigned capture_generation;
static struct ss_window *ss_pointer_window(int x,int y,int buttons){struct ss_window *target=0;unsigned i;
 if(pointer_capture&&pointer_capture->owner&&pointer_capture->generation==capture_generation)target=pointer_capture;
 else {pointer_capture=0;for(i=0;i<4;i++){struct ss_window *w=windows+i;if(w->owner&&w->visible&&w->front>=0&&x>=w->x&&y>=w->y&&x-w->x<w->width&&y-w->y<w->height&&(!target||ss_window_above(w,target)))target=w;}}
#ifdef SS_COMPAT_SCREEN_EVENT_WINDOW
 if(buttons&&target&&!pointer_capture)
#else
 if((buttons&1)&&target&&!pointer_capture)
#endif
 {pointer_capture=target;capture_generation=target->generation;}
#ifdef SS_COMPAT_SCREEN_EVENT_WINDOW
 if(!buttons)pointer_capture=0;
#else
 if(!(buttons&1))pointer_capture=0;
#endif
 return target;
}
static struct ss_screen_context *pointer_context(int x,int y,int buttons){struct ss_window *target=ss_pointer_window(x,y,buttons);return target?target->owner:0;}
#ifdef SS_COMPAT_SCREEN_EVENT_WINDOW
static int ss_queue_pointer_details(int x,int y,int hid_buttons,int wheel){
 int buttons=(hid_buttons&1)|((hid_buttons&2)<<1)|((hid_buttons&4)>>1)|(hid_buttons&24);struct ss_window *w=ss_pointer_window(x,y,buttons);struct ss_screen_context *c;unsigned next;int *row;
 if(!w)return 0;c=w->owner;next=(c->head+1)%64;if(next==c->tail)return service_fail(11);row=(int *)c->events+c->head*8;
 row[0]=SCREEN_EVENT_POINTER;row[1]=x;row[2]=y;row[3]=buttons;row[4]=(int)((w->generation<<8)|(unsigned)(w-windows+17));row[5]=x-w->x;row[6]=y-w->y;row[7]=wheel;c->head=next;return 0;
}
#endif
#ifdef SS_COMPAT_WINDOW_PRESENT
static uint64_t clock_nanoseconds(void);
/* Supported RGBX pixels are opaque in either alpha interpretation. Global
 * window opacity still blends their actual RGB against the existing underlay. */
static u32 ss_blend_pixel(u32 source,u32 destination,unsigned opacity,int format,int mode){u32 result=0xff000000;unsigned shift,alpha=opacity;
#ifdef SS_COMPAT_WINDOW_RGBA
 if(format==8)alpha=(((source>>24)&255)*opacity+127)/255;
#else
 (void)format;(void)mode;
#endif
 for(shift=0;shift<24;shift+=8){unsigned s=(source>>shift)&255,d=(destination>>shift)&255,c;
#ifdef SS_COMPAT_WINDOW_RGBA
  if(format==8&&mode==1)c=(s*opacity+127)/255+(d*(255-alpha)+127)/255;
  else
#endif
  c=(s*alpha+d*(255-alpha)+127)/255;if(c>255)c=255;result|=c<<shift;
 }return result;
}
#endif
static void compose_windows(void){volatile u32 *display=(volatile u32 *)0x58001000;u32 *output=(u32 *)0x83000000;struct ss_window *last=0;unsigned pass;int any=0;
 memset(output,0,800*480*4);
 for(pass=0;pass<4;pass++){struct ss_window *w=0;unsigned i;int left,top,right,bottom,y;
  for(i=0;i<4;i++)if(windows[i].owner&&windows[i].visible&&windows[i].front>=0&&(!last||ss_window_above(windows+i,last))&&(!w||ss_window_above(w,windows+i)))w=windows+i;
  if(!w)break;last=w;
#ifdef SS_COMPAT_WINDOW_TRANSPARENCY
  if(w->transparency==5)continue;
#endif
  left=w->x<0?0:w->x;top=w->y<0?0:w->y;right=w->x+w->width;bottom=w->y+w->height;if(right>800)right=800;if(bottom>480)bottom=480;
  if(left>=right||top>=bottom)continue;
  for(y=top;y<bottom;y++){
#ifdef SS_COMPAT_WINDOW_TRANSPARENCY
   if(w->transparency==4){int x;for(x=left;x<right;x++)output[y*800+x]=0xff000000|(((u32 *)w->pixels[w->front])[(y-w->y)*w->width+x-w->x]&0xffffff);}
   else if(w->transparency==0)memcpy(output+y*800+left,(u32 *)w->pixels[w->front]+(y-w->y)*w->width+left-w->x,(size_t)(right-left)*4);
   else
#endif
#ifdef SS_COMPAT_WINDOW_PRESENT
   if(w->global_alpha!=255
#ifdef SS_COMPAT_WINDOW_RGBA
    ||w->format==8
#endif
   ){int x;for(x=left;x<right;x++)output[y*800+x]=ss_blend_pixel(((u32 *)w->pixels[w->front])[(y-w->y)*w->width+x-w->x],output[y*800+x],w->global_alpha,w->format,w->alpha_mode);}
   else
#endif
   memcpy(output+y*800+left,(u32 *)w->pixels[w->front]+(y-w->y)*w->width+left-w->x,(size_t)(right-left)*4);
  }any=1;
 }
 if(!any){display[0x40/4]=0;return;}
 display[0x7c/4]=display[0x8c/4]=(479<<16)|799;display[0x80/4]=0x83000000;display[0xac/4]=display[0xb0/4]=1;display[0xa0/4]=17;__asm__ volatile("dsb sy":::"memory");display[0x40/4]=0x21;
}
static struct ss_window *window_for(screen_window_t handle){
 uintptr_t v=(uintptr_t)handle;unsigned i=v&255;
 if(i<17||i>20)return 0;
 struct ss_window *w=&windows[i-17];return w->owner&&w->generation==(v>>8)?w:0;
}
#ifdef SS_COMPAT_SCREEN_EVENT_WINDOW
int screen_get_event_property_pv(screen_event_t handle,int property,void **out){struct ss_event *e=event_for(handle);
 if(!e)return service_fail(22);if(property!=SCREEN_PROPERTY_WINDOW||e->data[0]!=SCREEN_EVENT_POINTER)return service_fail(48);
 if(!out||((u32)out&3)||!ss_user_writable((u32)out,4))return service_fail(14);*out=0;if(!window_for((void *)(u32)e->data[4]))return service_fail(22);*out=(void *)(u32)e->data[4];return 0;
}
#endif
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
  struct ss_window *w=&windows[i];if(w->generation>=0x7fffff)return service_fail(79);
  if(window_order==0xffffffffu)return service_fail(79);
  #ifdef SS_COMPAT_WINDOW_GROUP
  w->group_exists=0;memset(w->group_name,0,sizeof(w->group_name));
#endif
#ifdef SS_COMPAT_WINDOW_PRESENT
  w->z_order=0;w->alpha_mode=0;w->global_alpha=255;w->swap_interval=0;w->last_post_ns=0;
#ifdef SS_COMPAT_WINDOW_TRANSPARENCY
  w->transparency=3;
#endif
#endif
  w->generation++;w->order=++window_order;w->owner=c;w->width=800;w->height=480;w->x=w->y=0;w->format=9;w->usage=6;w->visible=1;w->buffers=0;w->front=-1;c->count++;
  *out=(void *)(uintptr_t)((w->generation<<8)|(i+17));return 0;
 }
 return service_fail(12);
}
#ifdef SS_COMPAT_WINDOW_GROUP
/* Named, single-process application groups. No foreign window acquisition,
 * child membership, focus authority or generated-name API is claimed yet.
 * A real reservation lives exactly as long as its owning window generation. */
int screen_create_window_group(screen_window_t h,const char *name){struct ss_window *w=window_for(h);unsigned n,i;
 if(!w)return service_fail(22);if(w->group_exists)return service_fail(17);if(!name)return service_fail(48);
 for(n=0;n<sizeof(w->group_name);n++){if(!ss_user_readable((u32)(name+n),1))return service_fail(14);if(!name[n])break;}
 if(n==sizeof(w->group_name))return service_fail(7);
 for(i=0;i<4;i++)if(windows[i].owner&&windows[i].group_exists&&!strcmp(windows[i].group_name,name))return service_fail(17);
 memcpy(w->group_name,name,n+1);w->group_exists=1;return 0;
}
int screen_get_window_property_cv(screen_window_t h,int property,int length,char *out){struct ss_window *w=window_for(h);unsigned n;
 if(!w)return service_fail(22);if(property!=SCREEN_PROPERTY_GROUP)return service_fail(48);if(!w->group_exists)return service_fail(2);
 if(length<=0)return service_fail(22);n=strlen(w->group_name)+1;if((unsigned)length<n)return service_fail(34);
 if(!out||!ss_user_writable((u32)out,n))return service_fail(14);memcpy(out,w->group_name,n);return 0;
}
#endif
int screen_destroy_window(screen_window_t h){
 struct ss_window *w=window_for(h);int i;if(!w)return service_fail(22);
 /* Scanout owns a separate fixed framebuffer: no DMA from freed heap. */
 for(i=0;i<w->buffers;i++){free(w->pixels[i]);w->pixels[i]=0;}
 w->buffers=0;w->owner->count--;w->owner=0;compose_windows();return 0;
}
int screen_set_window_property_iv(screen_window_t h,int property,const int *p){
 struct ss_window *w=window_for(h);if(!w||!p)return service_fail(22);
#ifdef SS_COMPAT_WINDOW_PRESENT
#ifdef SS_COMPAT_WINDOW_TRANSPARENCY
 if(property==SCREEN_PROPERTY_TRANSPARENCY){if(((u32)p&3)||!ss_user_readable((u32)p,4))return service_fail(14);if(*p!=0&&*p!=3&&*p!=4&&*p!=5)return service_fail(48);w->transparency=*p;compose_windows();return 0;}
#endif
 if(property==SCREEN_PROPERTY_ALPHA_MODE||property==SCREEN_PROPERTY_GLOBAL_ALPHA||property==SCREEN_PROPERTY_SWAP_INTERVAL||property==SCREEN_PROPERTY_ZORDER){
  if(((u32)p&3)||!ss_user_readable((u32)p,4))return service_fail(14);
  if(property==SCREEN_PROPERTY_ZORDER){w->z_order=*p;compose_windows();return 0;}
  if(property==SCREEN_PROPERTY_ALPHA_MODE){if(*p!=0&&*p!=1)return service_fail(48);w->alpha_mode=*p;return 0;}
  if(property==SCREEN_PROPERTY_GLOBAL_ALPHA){if(*p<0||*p>255)return service_fail(22);w->global_alpha=*p;compose_windows();return 0;}
  if(*p!=0&&*p!=1)return service_fail(48);w->swap_interval=*p;return 0;
 }
#endif
 if(property==SCREEN_PROPERTY_BUFFER_SIZE||property==SCREEN_PROPERTY_SIZE||property==SCREEN_PROPERTY_SOURCE_SIZE){
  if(w->buffers)return service_fail(16);
  if(p[0]<1||p[1]<1||p[0]>800||p[1]>480)return service_fail(22);
  w->width=p[0];w->height=p[1];return 0;
 }
 if(property==SCREEN_PROPERTY_FORMAT){if(w->buffers)return service_fail(16);if(*p!=9
#ifdef SS_COMPAT_WINDOW_RGBA
 &&*p!=8
#endif
 )return service_fail(48);w->format=*p;return 0;}
 if(property==SCREEN_PROPERTY_USAGE){unsigned supported=6;if(w->buffers)return service_fail(16);
#ifdef SS_COMPAT_GRAPHICS
 supported|=32; /* Real host-renderer backing, not general CPU write access. */
#endif
#ifdef SS_COMPAT_WINDOW_PRESENT
 supported|=8; /* SCREEN_USAGE_NATIVE: actual linear software-native buffers; no protected/contiguous/GPU guarantee. */
#endif
 if(*p&~supported)return service_fail(48);w->usage=*p;return 0;}
 if(property==SCREEN_PROPERTY_POSITION){if(p[0]<-799||p[0]>799||p[1]<-479||p[1]>479)return service_fail(22);w->x=p[0];w->y=p[1];compose_windows();return 0;}
 if(property==SCREEN_PROPERTY_VISIBLE){if(*p!=0&&*p!=1)return service_fail(22);w->visible=*p;compose_windows();return 0;}
 return service_fail(48);
}
int screen_get_window_property_iv(screen_window_t h,int property,int *p){
 struct ss_window *w=window_for(h);if(!w||!p)return service_fail(22);
#ifdef SS_COMPAT_WINDOW_BUFFER_INFO
 if(property==SCREEN_PROPERTY_RENDER_BUFFER_COUNT){if(((u32)p&3)||!ss_user_writable((u32)p,4))return service_fail(14);*p=w->buffers;return 0;}
#endif
#ifdef SS_COMPAT_WINDOW_PRESENT
#ifdef SS_COMPAT_WINDOW_TRANSPARENCY
 if(property==SCREEN_PROPERTY_TRANSPARENCY){if(((u32)p&3)||!ss_user_writable((u32)p,4))return service_fail(14);*p=w->transparency;return 0;}
#endif
 if(property==SCREEN_PROPERTY_ALPHA_MODE||property==SCREEN_PROPERTY_GLOBAL_ALPHA||property==SCREEN_PROPERTY_SWAP_INTERVAL||property==SCREEN_PROPERTY_ZORDER){
  if(((u32)p&3)||!ss_user_writable((u32)p,4))return service_fail(14);*p=property==SCREEN_PROPERTY_ALPHA_MODE?w->alpha_mode:property==SCREEN_PROPERTY_GLOBAL_ALPHA?w->global_alpha:property==SCREEN_PROPERTY_ZORDER?w->z_order:w->swap_interval;return 0;
 }
#endif
 if(property==SCREEN_PROPERTY_BUFFER_SIZE||property==SCREEN_PROPERTY_SIZE||property==SCREEN_PROPERTY_SOURCE_SIZE){p[0]=w->width;p[1]=w->height;return 0;}
 if(property==SCREEN_PROPERTY_FORMAT){*p=w->format;return 0;}
 if(property==SCREEN_PROPERTY_USAGE){*p=w->usage;return 0;}
 if(property==SCREEN_PROPERTY_VISIBLE){*p=w->visible;return 0;}
 if(property==SCREEN_PROPERTY_POSITION){p[0]=w->x;p[1]=w->y;return 0;}
 return service_fail(48);
}
int screen_create_window_buffers(screen_window_t h,int count){
 struct ss_window *w=window_for(h);int i;if(!w||w->buffers||count<1||count>2)return service_fail(22);
 for(i=0;i<count;i++)if(!(w->pixels[i]=calloc((size_t)w->width*w->height,4))){while(i)free(w->pixels[--i]);return service_fail(12);}
 w->buffers=count;return 0;
}
#if defined(SS_COMPAT_WINDOW_PRESENT) && defined(SS_COMPAT_SCREEN_DISPLAY)
int screen_set_window_property_pv(screen_window_t h,int property,void **value){struct ss_window *w=window_for(h);struct ss_screen_context *target;
 if(!w)return service_fail(22);if(property!=SCREEN_PROPERTY_DISPLAY)return service_fail(48);
 if(!value||((u32)value&3)||!ss_user_readable((u32)value,4))return service_fail(14);
 target=*value?display_context(*value):w->owner;if(!target)return service_fail(22);if(target!=w->owner)return service_fail(1);
 /* Exactly one output per owning context; accepted assignment selects that
  * actual output. No external/foreign display or pipeline authority exists. */return 0;
}
#endif
int screen_get_window_property_pv(screen_window_t h,int property,void **p){
 struct ss_window *w=window_for(h);int i;if(!w||!p)return service_fail(22);
#if defined(SS_COMPAT_WINDOW_PRESENT) && defined(SS_COMPAT_SCREEN_DISPLAY)
 if(property==SCREEN_PROPERTY_DISPLAY){u32 index=(u32)(w->owner-screen_contexts)+1;
  if(((u32)p&3)||!ss_user_writable((u32)p,4))return service_fail(14);*p=(void *)((w->owner->generation<<8)|(index+112));return 0;}
#endif
 if(!w->buffers)return service_fail(22);
 if(property!=SCREEN_PROPERTY_RENDER_BUFFERS)return service_fail(48);
 for(i=0;i<w->buffers;i++)p[i]=buffer_handle(w,(w->front+1+i)%w->buffers);return 0;
}
int screen_get_buffer_property_pv(screen_buffer_t h,int property,void **p){
 unsigned index;struct ss_window *w=buffer_for(h,&index);if(!w||!p)return service_fail(22);
 if(property!=SCREEN_PROPERTY_POINTER)return service_fail(48);
 if(!(w->usage&6))return service_fail(13);*p=w->pixels[index];return 0;
}
int screen_get_buffer_property_iv(screen_buffer_t h,int property,int *p){
 unsigned index;struct ss_window *w=buffer_for(h,&index);if(!w||!p)return service_fail(22);
#ifdef SS_COMPAT_WINDOW_BUFFER_INFO
 if(property==SCREEN_PROPERTY_BUFFER_SIZE||property==SCREEN_PROPERTY_FORMAT||property==SCREEN_PROPERTY_STRIDE){unsigned bytes=property==SCREEN_PROPERTY_BUFFER_SIZE?8:4;
  if(((u32)p&3)||!ss_user_writable((u32)p,bytes))return service_fail(14);
  if(property==SCREEN_PROPERTY_BUFFER_SIZE){p[0]=w->width;p[1]=w->height;}else *p=property==SCREEN_PROPERTY_FORMAT?w->format:w->width*4;return 0;
 }
#endif
 if(property!=SCREEN_PROPERTY_STRIDE)return service_fail(48);*p=w->width*4;return 0;
}
#ifdef SS_COMPAT_SCREEN_FILL
/* Synchronous independent linear-buffer fill. Attribute parsing/ownership is
 * completed before changing any pixel. No hardware blitter/GPU or protected
 * buffer authority is claimed; unsupported blending remains observable. */
int screen_fill(screen_context_t handle,screen_buffer_t buffer,const int *attributes){
 struct ss_screen_context *c=screen_context(handle);unsigned index,n,seen=0;struct ss_window *w=buffer_for(buffer,&index);int x=0,y=0,width,height,alpha=255;u32 color=0xffffffff;
 if(!c||!w)return service_fail(22);if(w->owner!=c)return service_fail(13);if(!(w->usage&8))return service_fail(13);width=w->width;height=w->height;
 if(attributes){if((u32)attributes&3)return service_fail(14);
  for(n=0;;n+=2){int key,value;if(n>24)return service_fail(22);if(!ss_user_readable((u32)(attributes+n),4))return service_fail(14);key=attributes[n];if(!key)break;
   if(!ss_user_readable((u32)(attributes+n+1),4))return service_fail(14);value=attributes[n+1];
   if(key!=5&&key!=6&&key!=7&&key!=8&&key!=9&&key!=12)return service_fail(48);if(seen&(1u<<key))return service_fail(22);seen|=1u<<key;
   switch(key){case 5:x=value;break;case 6:y=value;break;case 7:width=value;break;case 8:height=value;break;case 9:alpha=value;break;case 12:color=(u32)value;break;}
  }
 }
 if(alpha!=255)return service_fail(48);if(x<0||y<0||width<0||height<0||x>w->width||y>w->height||width>w->width-x||height>w->height-y)return service_fail(22);
 {int row,column;u32 *pixels=w->pixels[index];for(row=y;row<y+height;row++)for(column=x;column<x+width;column++)pixels[row*w->width+column]=color;}
 return 0;
}
#ifdef SS_COMPAT_SCREEN_BLIT
/* Equal-format1:1 software copy only. Validate complete operation before any
 * write. memmove plus row direction handles actual same-buffer overlap. No
 * scaling, alpha/color conversion, protected buffers or GPU success is invented. */
int screen_blit(screen_context_t handle,screen_buffer_t destination,screen_buffer_t source,const int *attributes){
 struct ss_screen_context *c=screen_context(handle);unsigned di,si,n,seen=0;struct ss_window *d=buffer_for(destination,&di),*s=buffer_for(source,&si);int sx=0,sy=0,dx=0,dy=0,sw,sh,dw,dh;
 if(!c||!d||!s)return service_fail(22);if(d->owner!=c||s->owner!=c)return service_fail(13);if(!(d->usage&8)||!(s->usage&8))return service_fail(13);if(d->format!=s->format)return service_fail(48);
 sw=s->width;sh=s->height;dw=d->width;dh=d->height;
 if(attributes){if((u32)attributes&3)return service_fail(14);
  for(n=0;;n+=2){int key,value;if(n>32)return service_fail(22);if(!ss_user_readable((u32)(attributes+n),4))return service_fail(14);key=attributes[n];if(!key)break;
   if(!ss_user_readable((u32)(attributes+n+1),4))return service_fail(14);value=attributes[n+1];if(key<1||key>8)return service_fail(48);if(seen&(1u<<key))return service_fail(22);seen|=1u<<key;
   switch(key){case 1:sx=value;break;case 2:sy=value;break;case 3:sw=value;break;case 4:sh=value;break;case 5:dx=value;break;case 6:dy=value;break;case 7:dw=value;break;case 8:dh=value;break;}
  }
 }
 if(sw!=dw||sh!=dh)return service_fail(48);
 if(sx<0||sy<0||dx<0||dy<0||sw<0||sh<0||sx>s->width||sy>s->height||dx>d->width||dy>d->height||sw>s->width-sx||sh>s->height-sy||dw>d->width-dx||dh>d->height-dy)return service_fail(22);
 {int row;u32 *src=s->pixels[si],*dst=d->pixels[di];if(src==dst&&dy>sy){for(row=sh;row>0;row--)memmove(dst+(dy+row-1)*d->width+dx,src+(sy+row-1)*s->width+sx,(size_t)sw*4);}
  else for(row=0;row<sh;row++)memmove(dst+(dy+row)*d->width+dx,src+(sy+row)*s->width+sx,(size_t)sw*4);
 }return 0;
}
#endif
int screen_flush_blits(screen_context_t handle,int flags){if(!screen_context(handle))return service_fail(22);if(flags&~1)return service_fail(48);__asm__ volatile("dsb sy":::"memory");return 0;}
#endif
int screen_post_window(screen_window_t h,screen_buffer_t buffer,int count,const int *rects,int flags){
 struct ss_window *w=window_for(h),*owner;unsigned index,i;
 if(!w||flags||count<0||count>64||(count&&!rects))return service_fail(22);
#ifdef SS_COMPAT_SCREEN_NATIVE_DIRTY
 if(!count)return service_fail(48); /* Native discard/requeue semantics are not implemented; never post on discard. */
#endif
 owner=buffer_for(buffer,&index);if(owner!=w)return service_fail(22);
 for(i=0;i<(unsigned)count;i++){const int *r=rects+i*4;
#ifdef SS_COMPAT_SCREEN_NATIVE_DIRTY
 if(((u32)r&3)||!ss_user_readable((u32)r,16))return service_fail(14);
 if(r[0]<0||r[1]<0||r[2]<r[0]||r[3]<r[1]||r[2]>w->width||r[3]>w->height)return service_fail(22);
#else
 if(r[0]<0||r[1]<0||r[2]<0||r[3]<0||r[0]>w->width-r[2]||r[1]>w->height-r[3])return service_fail(22);
#endif
 }
#ifdef SS_COMPAT_WINDOW_PRESENT
 if(w->swap_interval&&w->last_post_ns){uint64_t target=w->last_post_ns+16666667u;while(clock_nanoseconds()<target){
#ifdef SS_COMPAT_THREADS
  sched_yield();
#else
  __asm__ volatile("yield");
#endif
 }}
#endif
 /* Every displayed window pixel comes from an actual client render buffer. */
 w->front=(int)index;compose_windows();
#ifdef SS_COMPAT_SCANOUT_LATCH_TEST
 {uint64_t deadline=ss_compat_milliseconds()+200;
 while((*(volatile u32 *)0x58001040&0x20)&&ss_compat_milliseconds()<deadline)delay(1);
 if((*(volatile u32 *)0x58001040&0x21)!=1||*(volatile u32 *)0x58001080!=0x83000000||!(*(volatile u32 *)0x58001018&3))fail("Real display latch deadline/state");
 text("SS_SCREEN_ACTUAL_GO_LATCHED_LCD_ACTIVE\n");}
#endif
#ifdef SS_COMPAT_WINDOW_PRESENT
 w->last_post_ns=clock_nanoseconds(); /* Timestamp actual completed publication, not pre-compose work. */
#endif
 return 0;
}
int screen_flush_context(screen_context_t c,int flags){if(!screen_context(c)||flags)return service_fail(22);return 0;}
static uint64_t clock_ticks(void){unsigned lo,hi;__asm__ volatile("mrrc p15,0,%0,%1,c14":"=r"(lo),"=r"(hi));return (uint64_t)hi<<32|lo;}
static unsigned clock_frequency(void){unsigned f;__asm__ volatile("mrc p15,0,%0,c14,c0,0":"=r"(f));if(!f)fail("clock frequency unavailable");return f;}
static uint64_t clock_milliseconds(void){uint64_t rest,seconds=ss_udivrem(clock_ticks(),clock_frequency(),&rest);return seconds*1000+ss_udivrem(rest*1000,clock_frequency(),0);}
uint64_t ss_compat_milliseconds(void){return clock_milliseconds();}
unsigned delay(unsigned milliseconds){
 uint64_t start=clock_ticks(),ticks;if(milliseconds>1000){service_error=22;return milliseconds;}
 /* Round UP from requested milliseconds to the actual architectural counter,
  * so truncation of two whole-millisecond timestamps cannot return early. */
 ticks=ss_udivrem((uint64_t)milliseconds*clock_frequency()+999,1000,0);
 while(clock_ticks()-start<ticks){
#ifdef SS_COMPAT_THREAD_SLEEP
  sched_yield();
#else
  __asm__ volatile("yield");
#endif
 }return 0;
}

/* Real architectural time, not a fabricated time-of-day or scheduler. Public
 * QNX6.5 timespec/clock APIs; specific ARM32 call shape observed statically in
 * retained Qt QElapsedTimer::start (id2,8-byte output). */
static int monotonic_clock(int id){
 if(id==2)return 0;
 if(id==0||id==1||id==-2||id==-3)return service_fail(48);
 return service_fail(22);
}
static uint64_t clock_nanoseconds(void){
 uint64_t rest,seconds=ss_udivrem(clock_ticks(),clock_frequency(),&rest);
 return seconds*1000000000u+ss_udivrem(rest*1000000000u,clock_frequency(),0);
}
int clock_gettime(int id,struct ss_timespec *out){
 uint64_t rest,seconds;if(monotonic_clock(id))return -1;if(!out)return service_fail(14);
 seconds=ss_udivrem(clock_ticks(),clock_frequency(),&rest);
 if(seconds>0xffffffffu)return service_fail(79);
 out->tv_sec=(__UINT32_TYPE__)seconds;out->tv_nsec=(__INT32_TYPE__)ss_udivrem(rest*1000000000u,clock_frequency(),0);return 0;
}
int clock_getres(int id,struct ss_timespec *out){
 unsigned frequency;if(monotonic_clock(id))return -1;if(!out)return 0;
 frequency=clock_frequency();out->tv_sec=0;out->tv_nsec=(__INT32_TYPE__)ss_udivrem(1000000000ULL+frequency-1,frequency,0);return 0;
}
int nanosleep(const struct ss_timespec *request,struct ss_timespec *remaining){
 __UINT32_TYPE__ seconds;__INT32_TYPE__ nanos;uint64_t duration,start;
 if(!request)return service_fail(14);seconds=request->tv_sec;nanos=request->tv_nsec;
 if(nanos<0||nanos>=1000000000)return service_fail(22);
 /* No cancellation or signal delivery. The explicit one-second reference
  * budget remains, including the cooperative sleep profile. */
 if(seconds>1||(seconds==1&&nanos))return service_fail(48);
 duration=(uint64_t)seconds*1000000000u+(__UINT32_TYPE__)nanos;start=clock_nanoseconds();
 while(clock_nanoseconds()-start<duration){
#ifdef SS_COMPAT_THREAD_SLEEP
  sched_yield();
#else
  __asm__ volatile("yield");
#endif
 }
 if(remaining){remaining->tv_sec=0;remaining->tv_nsec=0;}return 0;
}
