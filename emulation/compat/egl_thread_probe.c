/* Actual Mesa EGL current/error/ownership and rendered pixels across ARM contexts. */
#include <EGL/egl.h>
#include <GLES2/gl2.h>
int pthread_create(unsigned *,const void *,void *(*)(void *),void *);int pthread_join(unsigned,void **);int sched_yield(void);int printf(const char *,...);
static EGLDisplay display;static EGLConfig config;static EGLContext root;static EGLSurface root_surface;
static const EGLint ca[]={EGL_CONTEXT_CLIENT_VERSION,2,EGL_NONE},pa[]={EGL_WIDTH,2,EGL_HEIGHT,2,EGL_NONE};
static void *worker(void *argument){unsigned id=(unsigned)argument,errors=0;EGLContext context;EGLSurface surface;unsigned char pixel[4];
 if(eglGetCurrentContext()!=EGL_NO_CONTEXT||eglGetCurrentDisplay()!=EGL_NO_DISPLAY||eglGetError()!=EGL_SUCCESS)errors|=1;
 /* The root context is still current to main. Actual Mesa must enforce ownership. */
 if(eglMakeCurrent(display,root_surface,root_surface,root)||eglGetError()!=EGL_BAD_ACCESS)errors|=2;
 context=eglCreateContext(display,config,EGL_NO_CONTEXT,ca);surface=eglCreatePbufferSurface(display,config,pa);
 if(!context||!surface)return (void *)4;
 if(!eglMakeCurrent(display,surface,surface,context))return (void *)8;
 for(unsigned i=0;i<4;i++){
  glClearColor(id==1?1.0f:0.0f,0.0f,id==2?1.0f:0.0f,1.0f);glClear(GL_COLOR_BUFFER_BIT);glFinish();sched_yield();
  if(eglGetCurrentContext()!=context||eglGetCurrentSurface(EGL_DRAW)!=surface||eglGetCurrentDisplay()!=display)errors|=16;
  glReadPixels(0,0,1,1,GL_RGBA,GL_UNSIGNED_BYTE,pixel);
  if(pixel[0]!=(id==1?255:0)||pixel[1]||pixel[2]!=(id==2?255:0)||glGetError()!=GL_NO_ERROR)errors|=32;sched_yield();
 }
 if(!eglMakeCurrent(display,EGL_NO_SURFACE,EGL_NO_SURFACE,EGL_NO_CONTEXT)||!eglDestroyContext(display,context)||!eglDestroySurface(display,surface)||!eglReleaseThread())errors|=64;
 return (void *)errors;
}
static void *reused(void *arg){(void)arg;unsigned errors=eglGetCurrentContext()!=EGL_NO_CONTEXT||eglGetCurrentDisplay()!=EGL_NO_DISPLAY||eglGetError()!=EGL_SUCCESS||eglQueryAPI()!=EGL_OPENGL_ES_API;eglReleaseThread();return (void *)errors;}
int main(void){EGLint count,value;unsigned threads[2],errors=0;void *a,*b;const EGLint attributes[]={EGL_SURFACE_TYPE,EGL_PBUFFER_BIT,EGL_RENDERABLE_TYPE,EGL_OPENGL_ES2_BIT,EGL_NONE};
 display=eglGetDisplay(EGL_DEFAULT_DISPLAY);if(!display||!eglInitialize(display,0,0)||!eglChooseConfig(display,attributes,&config,1,&count)||count!=1)return 1;
 root=eglCreateContext(display,config,EGL_NO_CONTEXT,ca);root_surface=eglCreatePbufferSurface(display,config,pa);if(!root||!root_surface||!eglMakeCurrent(display,root_surface,root_surface,root))return 2;
 if(eglQueryContext(display,root,0,&value))return 3; /* Leave main's real BAD_ATTRIBUTE pending. */
 if(pthread_create(threads,0,worker,(void *)1)||pthread_create(threads+1,0,worker,(void *)2)||pthread_join(threads[0],&a)||pthread_join(threads[1],&b))return 4;
 if(a||b){printf("SS_ARM_EGL_CONTEXT_WRONG_RESULTS:%u:%u\n",(unsigned)a,(unsigned)b);errors=1;}
 /* Read last-call error before successful query calls reset it (Khronos). */
 if(eglGetError()!=EGL_BAD_ATTRIBUTE||eglGetCurrentContext()!=root||eglGetCurrentDisplay()!=display)errors=1;
 if(pthread_create(threads,0,reused,0)||pthread_join(threads[0],&a)||a)errors=1;
 if(!eglMakeCurrent(display,EGL_NO_SURFACE,EGL_NO_SURFACE,EGL_NO_CONTEXT)||!eglDestroyContext(display,root)||!eglDestroySurface(display,root_surface)||!eglTerminate(display)||!eglReleaseThread())return 5;
 if(errors)return 42;
 printf("SS_ARM_EGL_REAL_THREAD_CURRENT_ERRORS_OWNERSHIP_AND_COLORED_PIXELS_PASS\n");return 0;
}
