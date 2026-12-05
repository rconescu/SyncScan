/* Own caller of EGL APIs statically observed in retained Qt QNX plugins.
 * Real stock Mesa state/pbuffer pixels are required; no Qt/Ford execution. */
#include "services.h"
#include <EGL/egl.h>
#include <GLES2/gl2.h>
extern int write(int,const void *,unsigned);extern int strcmp(const char *,const char *);
#define CHECK(x,n) do{if(!(x))return n;}while(0)
int main(void){screen_context_t owner;screen_window_t window;EGLDisplay d;EGLContext c,other;EGLSurface surface,pbuffer;EGLConfig config;EGLint count,value,usage=32;unsigned char pixel[4];
 const EGLint context_attributes[]={EGL_CONTEXT_CLIENT_VERSION,2,EGL_NONE},dimensions[]={EGL_WIDTH,4,EGL_HEIGHT,4,EGL_NONE};
 const EGLint choose[]={EGL_RENDERABLE_TYPE,EGL_OPENGL_ES2_BIT,EGL_SURFACE_TYPE,EGL_WINDOW_BIT,EGL_NONE};
 CHECK(!screen_create_context(&owner,0)&&!screen_create_window(&window,owner)&&!screen_set_window_property_iv(window,SCREEN_PROPERTY_USAGE,&usage)&&!screen_create_window_buffers(window,2),10);
 CHECK(eglGetCurrentContext()==EGL_NO_CONTEXT&&eglGetCurrentDisplay()==EGL_NO_DISPLAY&&eglGetCurrentSurface(EGL_DRAW)==EGL_NO_SURFACE,11);
 d=eglGetDisplay(EGL_DEFAULT_DISPLAY);CHECK(d&&eglInitialize(d,0,0)&&eglBindAPI(EGL_OPENGL_ES_API)&&eglQueryAPI()==EGL_OPENGL_ES_API,12);
 const char *vendor=eglQueryString(d,EGL_VENDOR),*version=eglQueryString(d,EGL_VERSION);CHECK(vendor&&*vendor&&version&&*version&&vendor!=version&&*vendor,13);
 CHECK(eglChooseConfig(d,choose,&config,1,&count)&&count==1,14);c=eglCreateContext(d,config,EGL_NO_CONTEXT,context_attributes);surface=eglCreateWindowSurface(d,config,(EGLNativeWindowType)window,0);CHECK(c&&surface&&eglMakeCurrent(d,surface,surface,c),15);
 CHECK(eglGetCurrentContext()==c&&eglGetCurrentDisplay()==d&&eglGetCurrentSurface(EGL_DRAW)==surface&&eglGetCurrentSurface(EGL_READ)==surface,16);
 CHECK(eglQuerySurface(d,surface,EGL_WIDTH,&value)&&value==800&&eglQuerySurface(d,surface,EGL_HEIGHT,&value)&&value==480,17);
 CHECK(eglQueryContext(d,c,EGL_CONTEXT_CLIENT_VERSION,&value)&&value==2,18);value=12345;CHECK(!eglQuerySurface(d,surface,0xdead,&value)&&value==12345&&eglGetError()==EGL_BAD_ATTRIBUTE,19);
 CHECK(eglDestroyContext(d,c)&&eglGetCurrentContext()==EGL_NO_CONTEXT,20);CHECK(!eglQueryContext(d,c,EGL_CONTEXT_CLIENT_VERSION,&value)&&eglGetError()==EGL_BAD_CONTEXT,21);
 CHECK(eglDestroySurface(d,surface)&&eglGetCurrentSurface(EGL_DRAW)==EGL_NO_SURFACE,22);CHECK(!eglQuerySurface(d,surface,EGL_WIDTH,&value)&&eglGetError()==EGL_BAD_SURFACE,23);
 CHECK(eglReleaseThread()&&eglGetCurrentContext()==EGL_NO_CONTEXT&&eglGetCurrentDisplay()==EGL_NO_DISPLAY&&eglGetCurrentSurface(EGL_DRAW)==EGL_NO_SURFACE,24);
 pbuffer=eglCreatePbufferSurface(d,config,dimensions);other=eglCreateContext(d,config,EGL_NO_CONTEXT,context_attributes);CHECK(pbuffer&&other&&other!=c&&eglMakeCurrent(d,pbuffer,pbuffer,other),25);
 CHECK(eglQuerySurface(d,pbuffer,EGL_WIDTH,&value)&&value==4,26);
 __typeof__(&glClearColor) colour=(__typeof__(&glClearColor))eglGetProcAddress("glClearColor");__typeof__(&glClear) clear=(__typeof__(&glClear))eglGetProcAddress("glClear");__typeof__(&glReadPixels) read=(__typeof__(&glReadPixels))eglGetProcAddress("glReadPixels");CHECK(colour&&clear&&read,27);
 colour(0,0,1,1);clear(GL_COLOR_BUFFER_BIT);CHECK(eglSwapBuffers(d,pbuffer),28);read(1,1,1,1,GL_RGBA,GL_UNSIGNED_BYTE,pixel);CHECK(pixel[0]==0&&pixel[1]==0&&pixel[2]==255&&pixel[3]==255,29);
 CHECK(eglMakeCurrent(d,EGL_NO_SURFACE,EGL_NO_SURFACE,EGL_NO_CONTEXT)&&eglDestroyContext(d,other)&&eglDestroySurface(d,pbuffer)&&eglTerminate(d),30);
 CHECK(!screen_destroy_window(window)&&!screen_destroy_context(owner),31);{const char message[]="SS_EGL_QUERY_CURRENT_INVALID_HANDLE_PBUFFER_PASS\n";write(1,message,sizeof(message)-1);}return 0;
}
