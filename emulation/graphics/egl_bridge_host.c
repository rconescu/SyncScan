/* Own bounded object-ID transport to real stock Mesa EGL. No host pointers are
 * accepted from or returned to guest data. Guest native windows are backed by
 * actual isolated pbuffers; Mesa owns validation and object lifetimes. */
#include <EGL/egl.h>
#include "egl_offscreen.h"
struct remote_egl_object {unsigned id,type;void *object;};
static struct remote_egl_object egl_objects[16];
static EGLDisplay egl_display;
static unsigned egl_next_id=2,egl_initialized;
enum {REMOTE_CONFIG=1,REMOTE_CONTEXT,REMOTE_SURFACE};
static void *egl_object(unsigned id,unsigned type){if(!id)return NULL;for(unsigned i=0;i<16;i++)if(egl_objects[i].id==id&&egl_objects[i].type==type)return egl_objects[i].object;return (void *)(uintptr_t)1;}
static unsigned egl_identifier(void *object,unsigned type){
 if(!object)return 0;
 for(unsigned i=0;i<16;i++)if(egl_objects[i].object==object&&egl_objects[i].type==type&&egl_objects[i].id)return egl_objects[i].id;
 for(unsigned i=0;i<16;i++)if(!egl_objects[i].id){if(egl_next_id==0xffffffffu)return 0;egl_objects[i]=(struct remote_egl_object){egl_next_id++,type,object};return egl_objects[i].id;}
 return 0;
}
static void egl_forget(unsigned id){for(unsigned i=0;i<16;i++)if(egl_objects[i].id==id)egl_objects[i]=(struct remote_egl_object){0};}
static unsigned egl_current_id(void *object,unsigned type){if(!object)return 0;for(unsigned i=0;i<16;i++)if(egl_objects[i].id&&egl_objects[i].object==object&&egl_objects[i].type==type)return egl_objects[i].id;return 0;}
static EGLDisplay egl_display_for(unsigned id){return id==1&&egl_display?egl_display:(EGLDisplay)(uintptr_t)(id?1:0);}
static unsigned egl_row(const uint32_t *row,unsigned width,unsigned char *out){unsigned x=0,used=0;while(x<width){unsigned count=1;while(x+count<width&&row[x+count]==row[x])count++;put(out+used,count);put(out+used+4,row[x]);used+=8;x+=count;}return used;}
static int egl_attributes(const unsigned char *p,unsigned words_count,EGLint *out,int virtual_window){
 if(words_count>65)return -1;
 if(!words_count){out[0]=EGL_NONE;return 0;}
 for(unsigned i=0;i<words_count;i++)out[i]=(EGLint)get(p,i);
 for(unsigned i=0;i<words_count;i+=2){if(out[i]==EGL_NONE)return i==words_count-1?0:-1;if(i+1>=words_count)return -1;if(virtual_window&&out[i]==EGL_SURFACE_TYPE&&(out[i+1]&EGL_WINDOW_BIT))out[i+1]=(out[i+1]&~EGL_WINDOW_BIT)|EGL_PBUFFER_BIT;}
 return -1;
}
static int process_egl(unsigned op,const unsigned char *p,unsigned n,unsigned char *out,unsigned *size){
 EGLint value=0,count=0,attributes[65];EGLBoolean result;unsigned id;*size=4;
 switch(op){
 case SS_EGL_DISPLAY:
  if(!words(p,n,1)||get(p,0))return -1;
  egl_display=eglGetDisplay(EGL_DEFAULT_DISPLAY);put(out,egl_display?1:0);return 0;
 case SS_EGL_INITIALIZE:{EGLint major=0,minor=0;if(!words(p,n,1))return -1;result=eglInitialize(egl_display_for(get(p,0)),&major,&minor);if(result)egl_initialized=1;put(out,result);put(out+4,(unsigned)major);put(out+8,(unsigned)minor);*size=12;return 0;}
 case SS_EGL_CONFIGS:{EGLConfig configs[4];unsigned capacity;if(!words(p,n,2)||(capacity=get(p,1))>4)return -1;
  result=eglGetConfigs(egl_display_for(get(p,0)),capacity?configs:NULL,(EGLint)capacity,&count);put(out,result);put(out+4,(unsigned)count);*size=8;
  if(result&&capacity){for(unsigned i=0;i<(unsigned)count&&i<capacity;i++){id=egl_identifier(configs[i],REMOTE_CONFIG);if(!id)return -1;put(out+*size,id);*size+=4;}}return 0;}
 case SS_EGL_CHOOSE:{EGLConfig configs[4];unsigned capacity,attrs;if(n<12||(capacity=get(p,1))>4||(attrs=get(p,2))>65||n!=12+attrs*4||egl_attributes(p+12,attrs,attributes,1))return -1;
  result=eglChooseConfig(egl_display_for(get(p,0)),attrs?attributes:NULL,capacity?configs:NULL,(EGLint)capacity,&count);put(out,result);put(out+4,(unsigned)count);*size=8;
  if(result&&capacity){for(unsigned i=0;i<(unsigned)count&&i<capacity;i++){id=egl_identifier(configs[i],REMOTE_CONFIG);if(!id)return -1;put(out+*size,id);*size+=4;}}return 0;}
 case SS_EGL_CONFIG_ATTRIBUTE:
  if(!words(p,n,3))return -1;result=eglGetConfigAttrib(egl_display_for(get(p,0)),egl_object(get(p,1),REMOTE_CONFIG),(EGLint)get(p,2),&value);
  /* A real guest Screen window uses this pbuffer through actual row delivery. */
  if(result&&get(p,2)==EGL_SURFACE_TYPE&&(value&EGL_PBUFFER_BIT))value|=EGL_WINDOW_BIT;
  if(result&&get(p,2)==EGL_MAX_SWAP_INTERVAL)value=1; /* Guest monotonic virtual-vblank cap. */
  put(out,result);put(out+4,(unsigned)value);*size=8;return 0;
 case SS_EGL_CONTEXT:{EGLContext context;unsigned attrs;if(n<16||(attrs=get(p,3))>65||n!=16+attrs*4||egl_attributes(p+16,attrs,attributes,0))return -1;
  context=eglCreateContext(egl_display_for(get(p,0)),egl_object(get(p,1),REMOTE_CONFIG),egl_object(get(p,2),REMOTE_CONTEXT),attrs?attributes:NULL);id=egl_identifier(context,REMOTE_CONTEXT);
  if(context&&!id){eglDestroyContext(egl_display_for(get(p,0)),context);ss_egl_adapter_error(EGL_BAD_ALLOC);}put(out,id);return 0;}
 case SS_EGL_WINDOW_SURFACE:{EGLSurface surface;if(!words(p,n,4)||get(p,2)<1||get(p,2)>800||get(p,3)<1||get(p,3)>480)return -1;
  const EGLint dimensions[]={EGL_WIDTH,(EGLint)get(p,2),EGL_HEIGHT,(EGLint)get(p,3),EGL_NONE};surface=eglCreatePbufferSurface(egl_display_for(get(p,0)),egl_object(get(p,1),REMOTE_CONFIG),dimensions);id=egl_identifier(surface,REMOTE_SURFACE);
  if(surface&&!id){eglDestroySurface(egl_display_for(get(p,0)),surface);ss_egl_adapter_error(EGL_BAD_ALLOC);}put(out,id);return 0;}
 case SS_EGL_CURRENT:if(!words(p,n,4))return -1;result=eglMakeCurrent(egl_display_for(get(p,0)),egl_object(get(p,1),REMOTE_SURFACE),egl_object(get(p,2),REMOTE_SURFACE),egl_object(get(p,3),REMOTE_CONTEXT));put(out,result);return 0;
 case SS_EGL_INTERVAL:if(!words(p,n,2))return -1;put(out,eglSwapInterval(egl_display_for(get(p,0)),(EGLint)get(p,1)));return 0;
 case SS_EGL_SWAP:if(!words(p,n,2))return -1;put(out,eglSwapBuffers(egl_display_for(get(p,0)),egl_object(get(p,1),REMOTE_SURFACE)));return 0;
 case SS_EGL_ERROR:if(n)return -1;put(out,(unsigned)eglGetError());return 0;
 case SS_EGL_DESTROY_CONTEXT:if(!words(p,n,2))return -1;result=eglDestroyContext(egl_display_for(get(p,0)),egl_object(get(p,1),REMOTE_CONTEXT));if(result)egl_forget(get(p,1));put(out,result);return 0;
 case SS_EGL_DESTROY_SURFACE:if(!words(p,n,2))return -1;result=eglDestroySurface(egl_display_for(get(p,0)),egl_object(get(p,1),REMOTE_SURFACE));if(result)egl_forget(get(p,1));put(out,result);return 0;
 case SS_EGL_TERMINATE:if(!words(p,n,1))return -1;result=eglTerminate(egl_display_for(get(p,0)));if(result){memset(egl_objects,0,sizeof(egl_objects));egl_initialized=0;}put(out,result);return 0;
 case SS_EGL_PROC:{char name[257];if(n>256||!n)return -1;memcpy(name,p,n);name[n]=0;put(out,eglGetProcAddress(name)!=NULL);return 0;}
 case SS_EGL_ROW:{uint32_t row[800];unsigned width;if(!words(p,n,3)||!ss_egl_copy_row(egl_display_for(get(p,0)),egl_object(get(p,1),REMOTE_SURFACE),get(p,2),row,800,&width))return -1;*size=egl_row(row,width,out);return 0;}
 case SS_EGL_ROWS:case SS_EGL_ROWS_FORMAT:{uint32_t row[800];unsigned char encoded[6400];unsigned width,count,used=4,completed=0;if(!words(p,n,op==SS_EGL_ROWS_FORMAT?5:4)||(op==SS_EGL_ROWS_FORMAT&&get(p,4)!=8&&get(p,4)!=9)||(count=get(p,3))<1||count>32||get(p,2)>479||count>480-get(p,2))return -1;
  while(completed<count){if(!(op==SS_EGL_ROWS_FORMAT&&get(p,4)==8?ss_egl_copy_row_rgba:ss_egl_copy_row)(egl_display_for(get(p,0)),egl_object(get(p,1),REMOTE_SURFACE),get(p,2)+completed,row,800,&width))return -1;unsigned bytes=egl_row(row,width,encoded);if(bytes+4>SS_GL_MAX_PAYLOAD-used)break;put(out+used,bytes);memcpy(out+used+4,encoded,bytes);used+=4+bytes;completed++;}
  if(!completed)return -1;put(out,completed);*size=used;return 0;}
 case SS_EGL_RAM:{uint32_t row[800];unsigned width,height,bytes;if(!words(p,n,5)||!graphics_ram||get(p,2)!=SS_GL_RAM_ADDRESS||(width=get(p,3))<1||width>800||(height=get(p,4))<1||height>480)return -1;
  for(unsigned y=0;y<height;y++){unsigned actual;if(!ss_egl_copy_row(egl_display_for(get(p,0)),egl_object(get(p,1),REMOTE_SURFACE),y,row,800,&actual)||actual!=width)return -1;memcpy((unsigned char *)graphics_ram+y*width*4,row,width*4);}
  bytes=width*height*4;atomic_thread_fence(memory_order_seq_cst);put(out,bytes);put(out+4,ss_gl_checksum(graphics_ram,bytes));*size=8;return 0;}
 case SS_EGL_BIND_API:if(!words(p,n,1))return -1;put(out,eglBindAPI(get(p,0)));return 0;
 case SS_EGL_QUERY_API:if(n)return -1;put(out,eglQueryAPI());return 0;
 case SS_EGL_QUERY_STRING:{const char *value;unsigned length;if(!words(p,n,2))return -1;value=eglQueryString(egl_display_for(get(p,0)),(EGLint)get(p,1));if(!value){put(out,0);return 0;}if(get(p,1)==EGL_EXTENSIONS)value=""; /* No unimplemented host-only extension advertised. */
  length=(unsigned)strlen(value)+1;if(length>2048)return -1;put(out,length);memcpy(out+4,value,length);*size=(4+length+3)&~3u;return 0;}
 case SS_EGL_QUERY_SURFACE:case SS_EGL_QUERY_CONTEXT:if(!words(p,n,3))return -1;
  result=op==SS_EGL_QUERY_SURFACE?eglQuerySurface(egl_display_for(get(p,0)),egl_object(get(p,1),REMOTE_SURFACE),(EGLint)get(p,2),&value):eglQueryContext(egl_display_for(get(p,0)),egl_object(get(p,1),REMOTE_CONTEXT),(EGLint)get(p,2),&value);put(out,result);put(out+4,(unsigned)value);*size=8;return 0;
 case SS_EGL_CURRENT_CONTEXT:{EGLContext context;if(n)return -1;context=eglGetCurrentContext();id=egl_current_id(context,REMOTE_CONTEXT);if(context&&!id)return -1;put(out,id);return 0;}
 case SS_EGL_CURRENT_DISPLAY:{EGLDisplay display;if(n)return -1;display=eglGetCurrentDisplay();if(display&&display!=egl_display)return -1;put(out,display?1:0);return 0;}
 case SS_EGL_CURRENT_SURFACE:{EGLSurface surface;if(!words(p,n,1))return -1;surface=eglGetCurrentSurface((EGLint)get(p,0));id=egl_current_id(surface,REMOTE_SURFACE);if(surface&&!id)return -1;put(out,id);return 0;}
 case SS_EGL_RELEASE_THREAD:if(n)return -1;result=eglReleaseThread();put(out,result);return 0;
 case SS_EGL_PBUFFER:{EGLSurface surface;unsigned attrs;if(n<12||(attrs=get(p,2))>65||n!=12+attrs*4||egl_attributes(p+12,attrs,attributes,0))return -1;
  surface=eglCreatePbufferSurface(egl_display_for(get(p,0)),egl_object(get(p,1),REMOTE_CONFIG),attrs?attributes:NULL);id=egl_identifier(surface,REMOTE_SURFACE);if(surface&&!id){eglDestroySurface(egl_display_for(get(p,0)),surface);ss_egl_adapter_error(EGL_BAD_ALLOC);}put(out,id);return 0;}
 case SS_EGL_SET_ERROR:if(!words(p,n,1)||get(p,0)<EGL_NOT_INITIALIZED||get(p,0)>EGL_CONTEXT_LOST)return -1;ss_egl_adapter_error((EGLint)get(p,0));put(out,0);return 0;
 default:return -1;
 }
}
static int cleanup_egl(void){unsigned contexts=0,surfaces=0;if(!egl_display)return 0;
 if(!ss_egl_resource_counts(egl_display,&contexts,&surfaces))return -1;
 if(contexts||surfaces)eglReleaseThread();
 if(egl_initialized)eglTerminate(egl_display);
 if(!ss_egl_resource_counts(egl_display,&contexts,&surfaces))return -1;
 fprintf(stderr,"SS_HOST_EGL_RESOURCES contexts=%u surfaces=%u\n",contexts,surfaces);return contexts||surfaces?-1:0;
}
