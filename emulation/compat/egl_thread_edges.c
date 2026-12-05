/* Actual resource limit/reuse and malformed private-rendering route refusals. */
#include <EGL/egl.h>
#include "graphics_api.h"
int printf(const char *,...);
int main(void){
#if defined(SS_EGL_BAD_TAG) || defined(SS_EGL_BAD_TAG_LENGTH) || defined(SS_EGL_THREADED_LEGACY)
 unsigned args[2]={7,480},reply=0,size=0;
#ifdef SS_EGL_THREADED_LEGACY
 args[0]=800;ss_gl_call(SS_GL_INIT,args,8,&reply,4,&size);
#else
 ss_gl_call(SS_GL_EXECUTION_CONTEXT,args,
#ifdef SS_EGL_BAD_TAG_LENGTH
  0,
#else
  4,
#endif
  &reply,4,&size);
#endif
 return 90;
#else
 EGLDisplay d=eglGetDisplay(EGL_DEFAULT_DISPLAY);EGLConfig config;EGLint count;EGLContext contexts[4],extra;const EGLint choose[]={EGL_SURFACE_TYPE,EGL_PBUFFER_BIT,EGL_RENDERABLE_TYPE,EGL_OPENGL_ES2_BIT,EGL_NONE},attributes[]={EGL_CONTEXT_CLIENT_VERSION,2,EGL_NONE};
 if(!d||!eglInitialize(d,0,0)||!eglChooseConfig(d,choose,&config,1,&count)||count!=1)return 1;
 for(unsigned i=0;i<4;i++)if(!(contexts[i]=eglCreateContext(d,config,EGL_NO_CONTEXT,attributes)))return 2;
 extra=eglCreateContext(d,config,EGL_NO_CONTEXT,attributes);if(extra||eglGetError()!=EGL_BAD_ALLOC)return 3;
 if(!eglDestroyContext(d,contexts[0])||!(contexts[0]=eglCreateContext(d,config,EGL_NO_CONTEXT,attributes)))return 4;
 for(unsigned i=0;i<4;i++)if(!eglDestroyContext(d,contexts[i]))return 5;
 if(!eglTerminate(d)||!eglReleaseThread())return 6;
 printf("SS_ARM_EGL_FOUR_CONTEXT_LIMIT_REFUSAL_AND_REUSE_PASS\n");return 0;
#endif
}
