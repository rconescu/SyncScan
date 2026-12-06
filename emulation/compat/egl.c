/* Own ARM32 transport/platform binding to real host Mesa EGL core. No QNX
 * implementation, fabricated EGL object or host pointer is mapped into guest.
 * Bounded reference; cooperative thread routing is explicitly opt-in.
 * Genuine factory/Qt execution remains unqualified. */
#include <EGL/egl.h>
#include <GLES2/gl2.h>
#ifdef SS_COMPAT_GLES_CLIENT_ARRAYS
static void gles_client_forget_context(unsigned);
#endif
static struct {unsigned id,display;screen_window_t window;int interval;uint64_t last;} egl_surfaces[4];
#ifdef SS_COMPAT_THREAD_GRAPHICS
static struct {unsigned id,bound,draw;EGLint error;} egl_threads[SS_THREAD_LIMIT];
static unsigned egl_thread_slot(void){unsigned slot=ss_thread_slot(),id=pthread_self();if(egl_threads[slot].id!=id){memset(egl_threads+slot,0,sizeof(egl_threads[slot]));egl_threads[slot].id=id;}return slot;}
#define egl_bound (egl_threads[egl_thread_slot()].bound)
#define egl_draw (egl_threads[egl_thread_slot()].draw)
#define egl_connection_error (egl_threads[egl_thread_slot()].error)
#else
static unsigned egl_bound,egl_draw;
static EGLint egl_connection_error;
#endif
static unsigned egl_rpc(unsigned operation,const void *request,unsigned bytes,unsigned *out,unsigned capacity){unsigned got=0;
 if(ss_gl_call(operation,request,bytes,out,capacity*4,&got)||got%4){egl_connection_error=EGL_CONTEXT_LOST;return 0;}return got/4;}
static unsigned egl_value(unsigned operation,const unsigned *request,unsigned count){unsigned out=0;return egl_rpc(operation,request,count*4,&out,1)==1?out:0;}
static EGLBoolean egl_error(EGLint error){unsigned value=(unsigned)error;egl_value(SS_EGL_SET_ERROR,&value,1);return EGL_FALSE;}
static unsigned egl_id(const void *p){return (unsigned)(uintptr_t)p;}
static unsigned egl_attribute_list(const EGLint *attributes,unsigned *out,unsigned maximum){unsigned n=0;if(!attributes)return 0;
 while(n<maximum){out[n]=(unsigned)attributes[n];if(attributes[n]==EGL_NONE)return n+1;if(n+1>=maximum)break;out[n+1]=(unsigned)attributes[n+1];n+=2;}return maximum+1;}
EGLDisplay eglGetDisplay(EGLNativeDisplayType native){unsigned value=0;if((uintptr_t)native){egl_error(EGL_BAD_PARAMETER);return EGL_NO_DISPLAY;}return (EGLDisplay)(uintptr_t)egl_value(SS_EGL_DISPLAY,&value,1);}
EGLBoolean eglInitialize(EGLDisplay d,EGLint *major,EGLint *minor){unsigned in=egl_id(d),out[3];if(egl_rpc(SS_EGL_INITIALIZE,&in,4,out,3)!=3)return EGL_FALSE;if(out[0]){if(major)*major=(EGLint)out[1];if(minor)*minor=(EGLint)out[2];}return out[0]?EGL_TRUE:EGL_FALSE;}
EGLBoolean eglGetConfigs(EGLDisplay d,EGLConfig *configs,EGLint capacity,EGLint *count){unsigned in[2],out[6],words;
 if(!count||capacity<0)return egl_error(EGL_BAD_PARAMETER);in[0]=egl_id(d);in[1]=configs?(unsigned)(capacity>4?4:capacity):0;words=egl_rpc(SS_EGL_CONFIGS,in,8,out,6);if(words<2||words>2+in[1])return EGL_FALSE;
 if(out[0]){*count=(EGLint)out[1];for(unsigned i=0;i<words-2;i++)configs[i]=(EGLConfig)(uintptr_t)out[i+2];}return out[0]?EGL_TRUE:EGL_FALSE;}
EGLBoolean eglChooseConfig(EGLDisplay d,const EGLint *attributes,EGLConfig *configs,EGLint capacity,EGLint *count){unsigned in[68],out[6],words,n;
 if(!count||capacity<0)return egl_error(EGL_BAD_PARAMETER);n=egl_attribute_list(attributes,in+3,65);if(n>65)return egl_error(EGL_BAD_ATTRIBUTE);
 in[0]=egl_id(d);in[1]=configs?(unsigned)(capacity>4?4:capacity):0;in[2]=n;words=egl_rpc(SS_EGL_CHOOSE,in,(3+n)*4,out,6);if(words<2||words>2+in[1])return EGL_FALSE;
 if(out[0]){*count=(EGLint)out[1];for(unsigned i=0;i<words-2;i++)configs[i]=(EGLConfig)(uintptr_t)out[i+2];}return out[0]?EGL_TRUE:EGL_FALSE;}
EGLBoolean eglGetConfigAttrib(EGLDisplay d,EGLConfig config,EGLint attribute,EGLint *value){unsigned in[3]={egl_id(d),egl_id(config),(unsigned)attribute},out[2];if(!value)return egl_error(EGL_BAD_PARAMETER);if(egl_rpc(SS_EGL_CONFIG_ATTRIBUTE,in,12,out,2)!=2)return EGL_FALSE;if(out[0])*value=(EGLint)out[1];return out[0]?EGL_TRUE:EGL_FALSE;}
EGLContext eglCreateContext(EGLDisplay d,EGLConfig config,EGLContext share,const EGLint *attributes){unsigned in[69],n=egl_attribute_list(attributes,in+4,65);if(n>65){egl_error(EGL_BAD_ATTRIBUTE);return EGL_NO_CONTEXT;}in[0]=egl_id(d);in[1]=egl_id(config);in[2]=egl_id(share);in[3]=n;return (EGLContext)(uintptr_t)egl_value(SS_EGL_CONTEXT,in,n+4);}
EGLSurface eglCreateWindowSurface(EGLDisplay d,EGLConfig config,EGLNativeWindowType native,const EGLint *attributes){screen_window_t window=(void *)(uintptr_t)native;struct ss_window *w=window_for(window);unsigned in[4],id,slot;
 if(!w||!w->buffers||!(w->usage&32)){egl_error(EGL_BAD_NATIVE_WINDOW);return EGL_NO_SURFACE;}
 if(attributes){unsigned i;for(i=0;i<64&&attributes[i]!=EGL_NONE;i+=2)if(attributes[i]!=EGL_RENDER_BUFFER||attributes[i+1]!=EGL_BACK_BUFFER){egl_error(EGL_BAD_ATTRIBUTE);return EGL_NO_SURFACE;}if(i>=64){egl_error(EGL_BAD_ATTRIBUTE);return EGL_NO_SURFACE;}}
 for(slot=0;slot<4;slot++)if(egl_surfaces[slot].id&&egl_surfaces[slot].window==window){egl_error(EGL_BAD_ALLOC);return EGL_NO_SURFACE;}
 for(slot=0;slot<4&&egl_surfaces[slot].id;slot++){}if(slot==4){egl_error(EGL_BAD_ALLOC);return EGL_NO_SURFACE;}
 in[0]=egl_id(d);in[1]=egl_id(config);in[2]=(unsigned)w->width;in[3]=(unsigned)w->height;id=egl_value(SS_EGL_WINDOW_SURFACE,in,4);
 if(id){egl_surfaces[slot].id=id;egl_surfaces[slot].display=in[0];egl_surfaces[slot].window=window;egl_surfaces[slot].interval=1;egl_surfaces[slot].last=0;}return (EGLSurface)(uintptr_t)id;}
EGLBoolean eglMakeCurrent(EGLDisplay d,EGLSurface draw,EGLSurface read,EGLContext context){unsigned in[4]={egl_id(d),egl_id(draw),egl_id(read),egl_id(context)};unsigned result=egl_value(SS_EGL_CURRENT,in,4);if(result){egl_bound=in[3]!=0;egl_draw=in[1];}return result?EGL_TRUE:EGL_FALSE;}
EGLBoolean eglSwapInterval(EGLDisplay d,EGLint interval){unsigned in[2]={egl_id(d),(unsigned)interval};unsigned result=egl_value(SS_EGL_INTERVAL,in,2);if(result){for(unsigned i=0;i<4;i++)if(egl_surfaces[i].id==egl_draw)egl_surfaces[i].interval=interval<0?0:interval>1?1:interval;}return result?EGL_TRUE:EGL_FALSE;}
EGLBoolean eglSwapBuffers(EGLDisplay d,EGLSurface surface){unsigned in[2]={egl_id(d),egl_id(surface)};if(!egl_value(SS_EGL_SWAP,in,2))return EGL_FALSE;
 for(unsigned i=0;i<4;i++)if(egl_surfaces[i].id==in[1]&&egl_surfaces[i].display==in[0]){
  if(!egl_surfaces[i].window)return EGL_TRUE; /* Offscreen pbuffer has no display destination. */
  if(egl_surfaces[i].interval&&egl_surfaces[i].last)while(clock_nanoseconds()-egl_surfaces[i].last<16666667)__asm__ volatile("yield");
  if(graphics_present(egl_surfaces[i].window,SS_EGL_ROW,in[0],in[1]))return egl_error(EGL_BAD_NATIVE_WINDOW);egl_surfaces[i].last=clock_nanoseconds();return EGL_TRUE;
 }return egl_error(EGL_BAD_SURFACE);}
EGLint eglGetError(void){if(egl_connection_error){EGLint error=egl_connection_error;egl_connection_error=0;return error;}return (EGLint)egl_value(SS_EGL_ERROR,0,0);}
EGLBoolean eglDestroyContext(EGLDisplay d,EGLContext context){unsigned in[2]={egl_id(d),egl_id(context)};unsigned result=egl_value(SS_EGL_DESTROY_CONTEXT,in,2);
#ifdef SS_COMPAT_GLES_CLIENT_ARRAYS
 if(result)gles_client_forget_context(in[1]);
#endif
 return result?EGL_TRUE:EGL_FALSE;}
EGLBoolean eglDestroySurface(EGLDisplay d,EGLSurface surface){unsigned in[2]={egl_id(d),egl_id(surface)};unsigned result=egl_value(SS_EGL_DESTROY_SURFACE,in,2);if(result)for(unsigned i=0;i<4;i++)if(egl_surfaces[i].id==in[1])memset(&egl_surfaces[i],0,sizeof(egl_surfaces[i]));return result?EGL_TRUE:EGL_FALSE;}
EGLBoolean eglTerminate(EGLDisplay d){unsigned in=egl_id(d),result=egl_value(SS_EGL_TERMINATE,&in,1);if(result)for(unsigned i=0;i<4;i++)if(egl_surfaces[i].display==in)memset(&egl_surfaces[i],0,sizeof(egl_surfaces[i]));return result?EGL_TRUE:EGL_FALSE;}
void glClearColor(GLfloat r,GLfloat g,GLfloat b,GLfloat a){GLfloat in[4]={r,g,b,a};unsigned n=0;if(!egl_bound){egl_connection_error=EGL_BAD_CONTEXT;return;}if(ss_gl_call(SS_GL_CLEAR_COLOR,in,16,0,0,&n))egl_connection_error=EGL_CONTEXT_LOST;}
void glClear(GLbitfield mask){unsigned n=0;if(!egl_bound){egl_connection_error=EGL_BAD_CONTEXT;return;}if(ss_gl_call(SS_GL_CLEAR_MASK,&mask,4,0,0,&n))egl_connection_error=EGL_CONTEXT_LOST;}
GLenum glGetError(void){unsigned out=0;if(!egl_bound)return GL_INVALID_OPERATION;return egl_rpc(SS_GL_ERROR,0,0,&out,1)==1?out:GL_INVALID_OPERATION;}
#ifdef SS_COMPAT_GLES
#include "gles.c"
#endif
__eglMustCastToProperFunctionPointerType eglGetProcAddress(const char *name){unsigned out,n;if(!name||(n=(unsigned)strlen(name))>256||!n)return 0;
 if(egl_rpc(SS_EGL_PROC,name,n,&out,1)!=1||!out)return 0;
 if(!strcmp(name,"glClearColor"))return (__eglMustCastToProperFunctionPointerType)glClearColor;
 if(!strcmp(name,"glClear"))return (__eglMustCastToProperFunctionPointerType)glClear;
 if(!strcmp(name,"glGetError"))return (__eglMustCastToProperFunctionPointerType)glGetError;
#ifdef SS_COMPAT_GLES
 {__eglMustCastToProperFunctionPointerType pointer=gles_lookup(name);if(pointer)return pointer;}
#endif
 text("SS_EGL_UNSUPPORTED_PROC:");text(name);text("\n");return 0; /* Unknown backend calls are never assigned a success stub. */
}

EGLBoolean eglBindAPI(EGLenum api){unsigned value=api;return egl_value(SS_EGL_BIND_API,&value,1)?EGL_TRUE:EGL_FALSE;}
EGLenum eglQueryAPI(void){return egl_value(SS_EGL_QUERY_API,0,0);}
const char *eglQueryString(EGLDisplay display,EGLint name){static char strings[4][2048];unsigned args[2]={egl_id(display),(unsigned)name},out[513],n,length,index=name==EGL_VENDOR?0:name==EGL_VERSION?1:name==EGL_EXTENSIONS?2:3;n=egl_rpc(SS_EGL_QUERY_STRING,args,8,out,513);if(!n||!(length=out[0]))return 0;if(length>2048||n*4!=((4+length+3)&~3u)||((char *)(out+1))[length-1])return 0;memcpy(strings[index],out+1,length);return strings[index];}
static EGLBoolean egl_query(unsigned operation,EGLDisplay display,void *object,EGLint attribute,EGLint *value){unsigned args[3]={egl_id(display),egl_id(object),(unsigned)attribute},out[2];if(!value)return egl_error(EGL_BAD_PARAMETER);if(egl_rpc(operation,args,12,out,2)!=2)return EGL_FALSE;if(out[0])*value=(EGLint)out[1];return out[0]?EGL_TRUE:EGL_FALSE;}
EGLBoolean eglQuerySurface(EGLDisplay display,EGLSurface surface,EGLint attribute,EGLint *value){return egl_query(SS_EGL_QUERY_SURFACE,display,surface,attribute,value);}
EGLBoolean eglQueryContext(EGLDisplay display,EGLContext context,EGLint attribute,EGLint *value){return egl_query(SS_EGL_QUERY_CONTEXT,display,context,attribute,value);}
EGLContext eglGetCurrentContext(void){return (EGLContext)(uintptr_t)egl_value(SS_EGL_CURRENT_CONTEXT,0,0);}
EGLDisplay eglGetCurrentDisplay(void){return (EGLDisplay)(uintptr_t)egl_value(SS_EGL_CURRENT_DISPLAY,0,0);}
EGLSurface eglGetCurrentSurface(EGLint which){unsigned value=(unsigned)which;return (EGLSurface)(uintptr_t)egl_value(SS_EGL_CURRENT_SURFACE,&value,1);}
EGLBoolean eglReleaseThread(void){if(!egl_value(SS_EGL_RELEASE_THREAD,0,0))return EGL_FALSE;egl_bound=egl_draw=0;egl_connection_error=0;return EGL_TRUE;}
EGLSurface eglCreatePbufferSurface(EGLDisplay display,EGLConfig config,const EGLint *attributes){unsigned in[68],slot,n=egl_attribute_list(attributes,in+3,65),id;if(n>65){egl_error(EGL_BAD_ATTRIBUTE);return EGL_NO_SURFACE;}for(slot=0;slot<4&&egl_surfaces[slot].id;slot++){}if(slot==4){egl_error(EGL_BAD_ALLOC);return EGL_NO_SURFACE;}in[0]=egl_id(display);in[1]=egl_id(config);in[2]=n;id=egl_value(SS_EGL_PBUFFER,in,n+3);if(id){egl_surfaces[slot].id=id;egl_surfaces[slot].display=in[0];egl_surfaces[slot].window=0;egl_surfaces[slot].interval=0;egl_surfaces[slot].last=0;}return (EGLSurface)(uintptr_t)id;}
