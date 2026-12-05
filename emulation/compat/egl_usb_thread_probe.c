/* Internal real EGL/Screen/USB integration. No factory UI or vehicle data. */
#include "services.h"
#include <EGL/egl.h>
#include <GLES2/gl2.h>
typedef __UINT64_TYPE__ uint64_t;
int pthread_create(unsigned *,const void *,void *(*)(void *),void *);int pthread_join(unsigned,void **);int sched_yield(void);int printf(const char *,...);
static screen_context_t back,target;static screen_window_t window;static screen_event_t passive,input;
static volatile unsigned ready,input_done,input_error,render_done,render_error,peer_ticks;
static void paint_marker(float blue){glEnable(GL_SCISSOR_TEST);glScissor(799,0,1,1);glClearColor(0,0,blue,1);glClear(GL_COLOR_BUFFER_BIT);glDisable(GL_SCISSOR_TEST);}
static void *render(void *argument){EGLDisplay d;EGLConfig config;EGLContext context;EGLSurface surface;EGLint count;int result=0;(void)argument;
 const EGLint attributes[]={EGL_RENDERABLE_TYPE,EGL_OPENGL_ES2_BIT,EGL_SURFACE_TYPE,EGL_WINDOW_BIT,EGL_NONE},ca[]={EGL_CONTEXT_CLIENT_VERSION,2,EGL_NONE};
 d=eglGetDisplay(EGL_DEFAULT_DISPLAY);if(!d||!eglInitialize(d,0,0)||!eglChooseConfig(d,attributes,&config,1,&count)||count!=1){result=1;goto end;}
 context=eglCreateContext(d,config,EGL_NO_CONTEXT,ca);surface=eglCreateWindowSurface(d,config,(EGLNativeWindowType)window,0);
 if(!context||!surface||!eglMakeCurrent(d,surface,surface,context)){result=2;goto end;}
 glEnable(GL_SCISSOR_TEST);glScissor(0,0,267,480);glClearColor(1,0,0,1);glClear(GL_COLOR_BUFFER_BIT);glScissor(267,0,267,480);glClearColor(0,1,0,1);glClear(GL_COLOR_BUFFER_BIT);glScissor(534,0,266,480);glClearColor(0,0,1,1);glClear(GL_COLOR_BUFFER_BIT);paint_marker(1.0f/255);glFinish();
 if(!eglSwapInterval(d,0)||!eglSwapBuffers(d,surface)){result=3;goto end;}ready=1;printf("SS_THREADED_EGL_USB_NATIVE_READY\n");
 while(!input_done)sched_yield();if(input_error){result=4;goto end;}
 paint_marker(119.0f/255);glFinish();if(!eglSwapBuffers(d,surface)){result=5;goto end;}
 printf("SS_THREADED_EGL_USB_NATIVE_FRAME_PASS\n");printf("SS_SCREEN_ROUTED_USB_PRESS_RELEASE\n");delay(500);
 if(!eglMakeCurrent(d,EGL_NO_SURFACE,EGL_NO_SURFACE,EGL_NO_CONTEXT)||!eglDestroyContext(d,context)||!eglDestroySurface(d,surface)||!eglTerminate(d)||!eglReleaseThread())result=6;
end:render_error=(unsigned)result;render_done=1;return (void *)(unsigned)result;
}
static void *touch(void *argument){unsigned pressed=0;(void)argument;
 for(;;){int type,point[2],buttons;if(screen_get_event(target,input,~(uint64_t)0)||screen_get_event_property_iv(input,SCREEN_PROPERTY_TYPE,&type)){input_error=1;break;}
  if(type!=SCREEN_EVENT_POINTER)continue;
  if(screen_get_event_property_iv(input,SCREEN_PROPERTY_POSITION,point)||screen_get_event_property_iv(input,SCREEN_PROPERTY_BUTTONS,&buttons)){input_error=2;break;}
  if(point[0]>=398&&point[0]<=402&&point[1]>=238&&point[1]<=242){if(buttons&1)pressed=1;else if(pressed)break;}
 }input_done=1;return (void *)input_error;
}
int main(void){unsigned threads[2];void *a,*b;int usage=32;uint64_t end;
 if(screen_create_context(&back,0)||screen_create_context(&target,0)||screen_create_window(&window,target)||screen_set_window_property_iv(window,SCREEN_PROPERTY_USAGE,&usage)||screen_create_window_buffers(window,2)||screen_create_event(&passive)||screen_create_event(&input))return 1;
 if(pthread_create(threads,0,render,0))return 2;end=ss_compat_milliseconds()+12000;while(!ready&&!render_done&&ss_compat_milliseconds()<end)sched_yield();if(!ready||render_error||pthread_create(threads+1,0,touch,0))return 3;
 while(!render_done&&ss_compat_milliseconds()<end){int type;if(screen_get_event(back,passive,0)||screen_get_event_property_iv(passive,SCREEN_PROPERTY_TYPE,&type)||type!=SCREEN_EVENT_NONE)return 4;peer_ticks++;sched_yield();delay(1);}
 if(!render_done||render_error||!input_done||input_error||!peer_ticks||pthread_join(threads[0],&a)||pthread_join(threads[1],&b)||a||b)return 5;
 if(screen_destroy_event(input)||screen_destroy_event(passive)||screen_destroy_window(window)||screen_destroy_context(target)||screen_destroy_context(back))return 6;
 printf("SS_THREADED_EGL_USB_NATIVE_CLEAN_LIFECYCLE_PASS:%u\n",peer_ticks);return 0;
}
