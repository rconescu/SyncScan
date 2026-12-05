/* Own linked caller of standard EGL entrypoints. No factory UI or asset. */
#include "services.h"
#include <EGL/egl.h>
#include <GLES2/gl2.h>
extern __PTRDIFF_TYPE__ write(int,const void *,__SIZE_TYPE__);
#define REQUIRE(x,n) do{if(!(x))return n;}while(0)
#define SAY(s) (void)write(1,s,sizeof(s)-1)
int main(void){
 screen_context_t owner;screen_window_t window;screen_event_t event;EGLDisplay display;EGLConfig config;EGLContext context;EGLSurface surface;EGLint major,minor,count,value;int usage=32;unsigned long long end;int pressed=0,consumed=0;
 const EGLint attributes[]={EGL_RENDERABLE_TYPE,EGL_OPENGL_ES2_BIT,EGL_SURFACE_TYPE,EGL_WINDOW_BIT,EGL_RED_SIZE,8,EGL_GREEN_SIZE,8,EGL_BLUE_SIZE,8,EGL_NONE};
 const EGLint context_attributes[]={EGL_CONTEXT_CLIENT_VERSION,2,EGL_NONE};
 typedef void (*ClearColor)(GLfloat,GLfloat,GLfloat,GLfloat);typedef void (*Clear)(GLbitfield);ClearColor colour;Clear clear;
 REQUIRE(!screen_create_context(&owner,0)&&!screen_create_window(&window,owner)&&!screen_set_window_property_iv(window,SCREEN_PROPERTY_USAGE,&usage)&&!screen_create_window_buffers(window,2)&&!screen_create_event(&event),10);
 display=eglGetDisplay(EGL_DEFAULT_DISPLAY);REQUIRE(display!=EGL_NO_DISPLAY&&eglInitialize(display,&major,&minor)&&major==1&&minor>=4,11);
 REQUIRE(eglGetConfigs(display,0,0,&count)&&count==1&&eglChooseConfig(display,attributes,&config,1,&count)&&count==1,12);
 REQUIRE(eglGetConfigAttrib(display,config,EGL_DEPTH_SIZE,&value)&&value>0,13);
 REQUIRE(eglGetConfigAttrib(display,config,EGL_BUFFER_SIZE,&value)&&value==32,14);
 context=eglCreateContext(display,config,EGL_NO_CONTEXT,context_attributes);REQUIRE(context!=EGL_NO_CONTEXT,15);
 surface=eglCreateWindowSurface(display,config,(EGLNativeWindowType)window,0);REQUIRE(surface!=EGL_NO_SURFACE&&eglMakeCurrent(display,surface,surface,context),16);
 colour=(ClearColor)eglGetProcAddress("glClearColor");clear=(Clear)eglGetProcAddress("glClear");REQUIRE(colour&&clear&&!eglGetProcAddress("system")&&!eglGetProcAddress("ss_compat_install"),17);
 colour(1,0,0,1);clear(GL_COLOR_BUFFER_BIT);REQUIRE(eglSwapInterval(display,1)&&eglSwapBuffers(display,surface),18);SAY("SS_EGL_ACTUAL_CONTEXT_SURFACE_PRESENTED\n");
 end=ss_compat_milliseconds()+10000;
 while(ss_compat_milliseconds()<end){int type,point[2],buttons;REQUIRE(!screen_get_event(owner,event,0)&&!screen_get_event_property_iv(event,SCREEN_PROPERTY_TYPE,&type),19);
  if(type==SCREEN_EVENT_POINTER){REQUIRE(!screen_get_event_property_iv(event,SCREEN_PROPERTY_POSITION,point)&&!screen_get_event_property_iv(event,SCREEN_PROPERTY_BUTTONS,&buttons),20);if(point[0]>=398&&point[0]<=402&&point[1]>=238&&point[1]<=242){if(buttons&1)pressed=1;else if(pressed){consumed=1;break;}}}delay(1);}
 REQUIRE(consumed,21);colour(0,1,0,1);clear(GL_COLOR_BUFFER_BIT);REQUIRE(eglSwapBuffers(display,surface),22);SAY("SS_EGL_ACTUAL_TOUCH_REPAINT\n");delay(500);
 REQUIRE(!eglSwapBuffers(display,(EGLSurface)0xdead)&&eglGetError()==EGL_BAD_SURFACE&&eglGetError()==EGL_SUCCESS,23);
 REQUIRE(eglMakeCurrent(display,EGL_NO_SURFACE,EGL_NO_SURFACE,EGL_NO_CONTEXT)&&eglDestroyContext(display,context)&&eglDestroySurface(display,surface),24);
 REQUIRE(!eglDestroySurface(display,surface)&&eglGetError()==EGL_BAD_SURFACE,25);
 REQUIRE(eglTerminate(display)&&!screen_destroy_event(event)&&!screen_destroy_window(window)&&!screen_destroy_context(owner),26);SAY("SS_EGL_ACTUAL_LIFECYCLE_PASS\n");return 0;
}
