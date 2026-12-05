/* Own sanitizer probe of the exact real Mesa wire decoder. Host-only negative
 * coverage; not UART/guest, factory, QNX or physical execution evidence. */
#define main ss_owned_bridge_main
#include "bridge_host.c"
#undef main
#define REQUIRE(x,n) do{if(!(x))return n;}while(0)
static int call(unsigned op,const unsigned *args,unsigned words_count,unsigned char *out,unsigned *bytes){memset(out,0,SS_GL_MAX_PAYLOAD);return process(op,(const unsigned char *)args,words_count*4,out,bytes);}
int main(void){unsigned char out[SS_GL_MAX_PAYLOAD];unsigned size,args[16]={0};GLuint buffer;EGLint major,minor,count;EGLConfig config;EGLContext ctx;EGLSurface surface;
 const EGLint context_attributes[]={EGL_CONTEXT_CLIENT_VERSION,2,EGL_NONE},dimensions[]={EGL_WIDTH,16,EGL_HEIGHT,16,EGL_NONE};
 REQUIRE(process_gles(512,(const unsigned char *)args,4,out,&size)==-1,1);
 egl_display=eglGetDisplay(EGL_DEFAULT_DISPLAY);REQUIRE(eglInitialize(egl_display,&major,&minor),2);egl_initialized=1;
 REQUIRE(eglGetConfigs(egl_display,&config,1,&count)&&count==1,3);ctx=eglCreateContext(egl_display,config,EGL_NO_CONTEXT,context_attributes);surface=eglCreatePbufferSurface(egl_display,config,dimensions);REQUIRE(ctx&&surface&&eglMakeCurrent(egl_display,surface,surface,ctx),4);
 args[0]=GL_ARRAY_BUFFER;args[1]=99;REQUIRE(call(538,args,1,out,&size)==-1,5); /* Exact length required. */
 args[0]=1;REQUIRE(!call(560,args,1,out,&size)&&size==4,6);buffer=get(out,0);REQUIRE(buffer!=0,7);
 args[0]=GL_ARRAY_BUFFER;args[1]=buffer;REQUIRE(!call(538,args,2,out,&size),8);
 args[0]=GL_ARRAY_BUFFER;args[1]=24;args[2]=GL_STATIC_DRAW;REQUIRE(!call(566,args,3,out,&size),9);
 args[1]=2097153;REQUIRE(call(566,args,3,out,&size)==-1,10);
 args[0]=GL_ARRAY_BUFFER;args[1]=20;args[2]=8;REQUIRE(call(567,args,5,out,&size)==-1,11); /* No out-of-range upload. */
 args[0]=0;args[1]=2;args[2]=GL_FLOAT;args[3]=0;args[4]=0;args[5]=0xdeadbeef;REQUIRE(call(568,args,6,out,&size)==-1,12);
 args[5]=0;REQUIRE(!call(568,args,6,out,&size),13);glEnableVertexAttribArray(0);
 args[0]=GL_TRIANGLES;args[1]=0;args[2]=4;REQUIRE(call(569,args,3,out,&size)==-1,14); /* Actual VBO contains only3 vertices. */
 args[0]=0;args[1]=0;args[2]=800;args[3]=480;args[4]=GL_RGBA;args[5]=GL_UNSIGNED_BYTE;REQUIRE(call(573,args,6,out,&size)==-1,15);
 args[0]=0;args[1]=17;args[2]=0;REQUIRE(call(570,args,3,out,&size)==-1,16);
 args[0]=1;args[1]=8193;REQUIRE(call(559,args,2,out,&size)==-1,17);
 args[0]=65;REQUIRE(call(560,args,1,out,&size)==-1,18);
 args[0]=GL_TEXTURE_2D;args[1]=0;args[2]=0;args[3]=0;args[4]=1;args[5]=1;args[6]=GL_RGBA;args[7]=GL_UNSIGNED_BYTE;args[8]=8;REQUIRE(call(572,args,9,out,&size)==-1,19);
 args[0]=0xdead;REQUIRE(!call(522,args,1,out,&size),20); /* Actual glDisable invalid enum. */
 REQUIRE(!call(SS_GL_ERROR,NULL,0,out,&size)&&get(out,0)==GL_INVALID_ENUM,21);
 REQUIRE(!call(SS_GL_ERROR,NULL,0,out,&size)&&get(out,0)==GL_NO_ERROR,22);
 /* Wrong-type/stale guest ID reaches stock Mesa handle validation, not a cast
  * into arbitrary host memory. */
 args[0]=1;args[1]=0xdead;REQUIRE(!call(SS_EGL_SWAP,args,2,out,&size)&&get(out,0)==EGL_FALSE,23);REQUIRE(eglGetError()==EGL_BAD_SURFACE,24);
 glDeleteBuffers(1,&buffer);REQUIRE(eglMakeCurrent(egl_display,EGL_NO_SURFACE,EGL_NO_SURFACE,EGL_NO_CONTEXT)&&eglDestroyContext(egl_display,ctx)&&eglDestroySurface(egl_display,surface),25);
 REQUIRE(!cleanup_egl(),26);puts("SS_HOST_GLES_ACTUAL_DECODER_BOUNDS_AND_ERRORS_PASS");return 0;
}
