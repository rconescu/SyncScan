/* Actual Mesa EGL core/own offscreen-driver acceptance. Host only. */
#define EGL_NO_PLATFORM_SPECIFIC_TYPES 1
#define GL_GLEXT_PROTOTYPES 1
#include <EGL/egl.h>
#include <GL/gl.h>
#include <stdio.h>
#include <string.h>
#include "egl_offscreen.h"
#define REQUIRE(x,n) do{if(!(x)){fprintf(stderr,"Actual EGL backend failed at %d error=%x\n",n,eglGetError());return n;}}while(0)
int main(void){
 EGLDisplay display;EGLConfig config;EGLint major,minor,count,value;EGLContext context,extra,refused;EGLSurface surface,more[3];uint32_t row[800];unsigned width,contexts,surfaces;unsigned char pixel[4];
 const EGLint choose[]={EGL_SURFACE_TYPE,EGL_PBUFFER_BIT,EGL_RENDERABLE_TYPE,EGL_OPENGL_ES2_BIT,EGL_RED_SIZE,8,EGL_GREEN_SIZE,8,EGL_BLUE_SIZE,8,EGL_NONE};
 const EGLint client[]={EGL_CONTEXT_CLIENT_VERSION,2,EGL_NONE},size[]={EGL_WIDTH,800,EGL_HEIGHT,480,EGL_NONE},too_wide[]={EGL_WIDTH,801,EGL_HEIGHT,480,EGL_NONE};
 REQUIRE(!eglInitialize((EGLDisplay)0xdead,0,0)&&eglGetError()==EGL_BAD_DISPLAY,10);
 display=eglGetDisplay(EGL_DEFAULT_DISPLAY);REQUIRE(display!=EGL_NO_DISPLAY&&eglInitialize(display,&major,&minor),11);
 REQUIRE(eglBindAPI(EGL_OPENGL_ES_API)&&eglChooseConfig(display,choose,&config,1,&count)&&count==1,12);
 REQUIRE(eglGetConfigAttrib(display,config,EGL_NATIVE_RENDERABLE,&value)&&value==EGL_FALSE,13);
 context=eglCreateContext(display,config,EGL_NO_CONTEXT,client);surface=eglCreatePbufferSurface(display,config,size);REQUIRE(context!=EGL_NO_CONTEXT&&surface!=EGL_NO_SURFACE,14);
 REQUIRE(eglMakeCurrent(display,surface,surface,context)&&strstr((const char *)glGetString(GL_VERSION),"OpenGL ES"),15);
 REQUIRE(eglGetConfigAttrib(display,config,EGL_DEPTH_SIZE,&value)&&value==24,35);glGetIntegerv(GL_DEPTH_BITS,&value);REQUIRE(value==24,36);
 REQUIRE(eglGetConfigAttrib(display,config,EGL_STENCIL_SIZE,&value)&&value==8,37);glGetIntegerv(GL_STENCIL_BITS,&value);REQUIRE(value==8&&glGetError()==GL_NO_ERROR,38);
 glViewport(0,0,800,480);glClearColor(17.0f/255,34.0f/255,51.0f/255,1);glClear(GL_COLOR_BUFFER_BIT|GL_DEPTH_BUFFER_BIT);REQUIRE(eglSwapBuffers(display,surface)&&glGetError()==GL_NO_ERROR,16);
 REQUIRE(ss_egl_copy_row(display,surface,240,row,800,&width)&&width==800&&row[0]==0x112233&&row[799]==0x112233,17);
 REQUIRE(ss_egl_copy_row_rgba(display,surface,240,row,800,&width)&&row[0]==0xff112233&&row[799]==0xff112233,32);
 glClearColor(51.0f/255,68.0f/255,85.0f/255,0.5f);glClear(GL_COLOR_BUFFER_BIT);
 REQUIRE(ss_egl_copy_row_rgba(display,surface,240,row,800,&width)&&row[0]==0x80334455&&row[799]==0x80334455,33);
 REQUIRE(ss_egl_copy_row(display,surface,240,row,800,&width)&&row[0]==0x334455,34);
 REQUIRE(!ss_egl_copy_row(display,surface,480,row,800,&width)&&!ss_egl_copy_row(display,(EGLSurface)0xdead,0,row,800,&width),18);
 REQUIRE(!eglSwapBuffers(display,(EGLSurface)0xdead)&&eglGetError()==EGL_BAD_SURFACE,19);
 extra=eglCreateContext(display,config,context,client);REQUIRE(extra!=EGL_NO_CONTEXT,20);refused=eglCreateContext(display,config,context,client);REQUIRE(refused==EGL_NO_CONTEXT&&eglGetError()==EGL_BAD_ALLOC&&eglDestroyContext(display,extra),21);
 for(unsigned i=0;i<3;i++){more[i]=eglCreatePbufferSurface(display,config,size);REQUIRE(more[i]!=EGL_NO_SURFACE,22);}
 REQUIRE(eglCreatePbufferSurface(display,config,size)==EGL_NO_SURFACE&&eglGetError()==EGL_BAD_ALLOC,23);
 for(unsigned i=0;i<3;i++)REQUIRE(eglDestroySurface(display,more[i]),24);
 REQUIRE(eglCreatePbufferSurface(display,config,too_wide)==EGL_NO_SURFACE&&eglGetError()==EGL_BAD_ALLOC,25);
 /* Real deferred deletion is Mesa core behavior, not an adapter success flag. */
 REQUIRE(eglDestroyContext(display,context)&&eglDestroySurface(display,surface),26);glClearColor(0,1,0,1);glClear(GL_COLOR_BUFFER_BIT);glReadPixels(0,0,1,1,GL_RGBA,GL_UNSIGNED_BYTE,pixel);REQUIRE(glGetError()==GL_NO_ERROR&&pixel[0]==0&&pixel[1]==255,27);
 REQUIRE(ss_egl_resource_counts(display,&contexts,&surfaces)&&contexts==1&&surfaces==1,30);
 REQUIRE(eglMakeCurrent(display,EGL_NO_SURFACE,EGL_NO_SURFACE,EGL_NO_CONTEXT)&&eglTerminate(display),28);
 REQUIRE(ss_egl_resource_counts(display,&contexts,&surfaces)&&contexts==0&&surfaces==0,31);
 REQUIRE(eglInitialize(display,&major,&minor)&&eglTerminate(display),29);
 printf("SS_MESA_EGL_CORE_HANDLES_PIXELS_BUDGETS_DEFERRED_DELETE_PASS version=%d.%d\n",major,minor);return 0;
}
