/* Own offscreen driver for the retained MIT Mesa EGL core. Uses Mesa's existing
 * API validation, handles, thread bindings and reference-counted lifetimes.
 * Interface/lifetime references: upstream Mesa egl{context,surface,display}.h
 * and MIT wgl/haiku drivers. No QNX, native window, DRM or factory UI claim. */
#define GL_GLEXT_PROTOTYPES 1
#include <GL/osmesa.h>
#include <GL/gl.h>
#include <stdlib.h>
#include <string.h>
#include "egldriver.h"
#include "egldisplay.h"
#include "eglconfig.h"
#include "eglcontext.h"
#include "eglcurrent.h"
#include "eglsurface.h"
#include "egldevice.h"
#include "egllog.h"
#include "egl_offscreen.h"
#ifndef SS_EGL_CONTEXT_LIMIT
#define SS_EGL_CONTEXT_LIMIT 2u
#endif
#if SS_EGL_CONTEXT_LIMIT < 2 || SS_EGL_CONTEXT_LIMIT > 4
#error Bounded offscreen context profile must be between two and four
#endif
struct own_display {unsigned references,contexts,surfaces;};
struct own_context {_EGLContext base;OSMesaContext mesa;};
struct own_surface {_EGLSurface base;unsigned char *pixels;};
static void display_release(_EGLDisplay *display){struct own_display *d=display->DriverData;if(--d->references==0){_eglCleanupDisplay(display);display->DriverData=NULL;free(d);}}
static EGLBoolean destroy_context(_EGLDisplay *display,_EGLContext *base){if(base&&_eglPutContext(base)){struct own_context *c=(void *)base;OSMesaDestroyContext(c->mesa);free(c);((struct own_display *)display->DriverData)->contexts--;display_release(display);}return EGL_TRUE;}
static EGLBoolean destroy_surface(_EGLDisplay *display,_EGLSurface *base){if(base&&_eglPutSurface(base)){struct own_surface *s=(void *)base;free(s->pixels);free(s);((struct own_display *)display->DriverData)->surfaces--;display_release(display);}return EGL_TRUE;}
static EGLBoolean initialize(_EGLDisplay *display){
 struct own_display *d=display->DriverData;_EGLConfig *config;OSMesaContext probe;
 const int attributes[]={OSMESA_FORMAT,OSMESA_RGBA,OSMESA_PROFILE,0x5353,OSMESA_CONTEXT_MAJOR_VERSION,2,OSMESA_CONTEXT_MINOR_VERSION,0,OSMESA_DEPTH_BITS,24,OSMESA_STENCIL_BITS,8,0};
 if(display->Platform!=_EGL_PLATFORM_SURFACELESS||display->PlatformDisplay)return _eglError(EGL_NOT_INITIALIZED,"own offscreen platform");
 if(d){d->references++;return EGL_TRUE;}
 probe=OSMesaCreateContextAttribs(attributes,NULL);if(!probe)return _eglError(EGL_NOT_INITIALIZED,"actual Mesa GLES profile unavailable");OSMesaDestroyContext(probe);
 d=calloc(1,sizeof(*d));config=calloc(1,sizeof(*config));if(!d||!config){free(d);free(config);return _eglError(EGL_BAD_ALLOC,"offscreen display allocation");}
 _eglInitConfig(config,display,1);
 config->RedSize=config->GreenSize=config->BlueSize=config->AlphaSize=8;config->BufferSize=32;
 config->ColorBufferType=EGL_RGB_BUFFER;config->ConfigCaveat=EGL_NONE;config->DepthSize=24;config->StencilSize=8;config->NativeRenderable=EGL_FALSE;config->NativeVisualID=0;config->NativeVisualType=EGL_NONE;
 config->RenderableType=EGL_OPENGL_ES2_BIT;config->Conformant=0;config->SurfaceType=EGL_PBUFFER_BIT;config->TransparentType=EGL_NONE;config->MaxPbufferWidth=800;config->MaxPbufferHeight=480;config->MaxPbufferPixels=800*480;config->MinSwapInterval=config->MaxSwapInterval=0;
 if(!_eglValidateConfig(config,EGL_FALSE)){free(config);free(d);return _eglError(EGL_BAD_CONFIG,"offscreen configuration");}
 d->references=1;display->DriverData=d;display->ClientAPIs=EGL_OPENGL_ES2_BIT;display->Device=&_eglSoftwareDevice;
 if(!_eglLinkConfig(config)){display->DriverData=NULL;free(config);free(d);return _eglError(EGL_BAD_ALLOC,"offscreen configuration storage");}return EGL_TRUE;
}
static EGLBoolean terminate(_EGLDisplay *display){_eglReleaseDisplayResources(display);display_release(display);return EGL_TRUE;}
static _EGLContext *create_context(_EGLDisplay *display,_EGLConfig *config,_EGLContext *share,const EGLint *attributes){
 struct own_display *d=display->DriverData;struct own_context *c;
 const int mesa_attributes[]={OSMESA_FORMAT,OSMESA_RGBA,OSMESA_PROFILE,0x5353,OSMESA_CONTEXT_MAJOR_VERSION,2,OSMESA_CONTEXT_MINOR_VERSION,0,OSMESA_DEPTH_BITS,24,OSMESA_STENCIL_BITS,8,0};
 if(d->contexts>=SS_EGL_CONTEXT_LIMIT){_eglError(EGL_BAD_ALLOC,"offscreen context budget");return NULL;}
 c=calloc(1,sizeof(*c));if(!c){_eglError(EGL_BAD_ALLOC,"offscreen context allocation");return NULL;}
 if(!_eglInitContext(&c->base,display,config,share,attributes)){free(c);return NULL;}
 if(c->base.ClientAPI!=EGL_OPENGL_ES_API||c->base.ClientMajorVersion!=2){free(c);_eglError(EGL_BAD_MATCH,"only GLES2 context requests supported");return NULL;}
 c->mesa=OSMesaCreateContextAttribs(mesa_attributes,share?((struct own_context *)share)->mesa:NULL);
 if(!c->mesa){free(c);_eglError(EGL_BAD_ALLOC,"actual Mesa context creation failed");return NULL;}d->contexts++;d->references++;return &c->base;
}
static _EGLSurface *create_pbuffer(_EGLDisplay *display,_EGLConfig *config,const EGLint *attributes){
 struct own_display *d=display->DriverData;struct own_surface *s;
 if(d->surfaces>=4){_eglError(EGL_BAD_ALLOC,"offscreen surface budget");return NULL;}
 s=calloc(1,sizeof(*s));if(!s){_eglError(EGL_BAD_ALLOC,"offscreen surface allocation");return NULL;}
 if(!_eglInitSurface(&s->base,display,EGL_PBUFFER_BIT,config,attributes,NULL)){free(s);return NULL;}
 if(s->base.Width<1||s->base.Height<1||s->base.Width>800||s->base.Height>480){free(s);_eglError(EGL_BAD_ALLOC,"offscreen dimensions exceed budget");return NULL;}
 s->pixels=calloc((size_t)s->base.Width*s->base.Height,4);if(!s->pixels){free(s);_eglError(EGL_BAD_ALLOC,"offscreen pixel storage");return NULL;}d->surfaces++;d->references++;return &s->base;
}
static EGLBoolean bind_mesa(_EGLContext *base,_EGLSurface *surface){
 if(!base)return OSMesaMakeCurrent(NULL,NULL,GL_UNSIGNED_BYTE,0,0);
 struct own_context *c=(void *)base;struct own_surface *s=(void *)surface;
 if(!OSMesaMakeCurrent(c->mesa,s->pixels,GL_UNSIGNED_BYTE,s->base.Width,s->base.Height))return EGL_FALSE;
 OSMesaPixelStore(OSMESA_Y_UP,0);return EGL_TRUE;
}
static EGLBoolean make_current(_EGLDisplay *display,_EGLSurface *draw,_EGLSurface *read,_EGLContext *context){
 _EGLContext *old_context;_EGLSurface *old_draw,*old_read;
 if(context&&(!draw||draw!=read))return _eglError(EGL_BAD_MATCH,"offscreen requires same read/draw surface");
 if(!_eglBindContext(context,draw,read,&old_context,&old_draw,&old_read))return EGL_FALSE;
 if(!bind_mesa(context,draw)){
  _EGLContext *failed;_EGLSurface *failed_draw,*failed_read;
  _eglBindContext(old_context,old_draw,old_read,&failed,&failed_draw,&failed_read);
  destroy_surface(display,failed_draw);destroy_surface(display,failed_read);destroy_context(display,failed);
  if(!bind_mesa(old_context,old_draw)){
   _EGLContext *lost;_EGLSurface *lost_draw,*lost_read;
   _eglBindContext(NULL,NULL,NULL,&lost,&lost_draw,&lost_read);
   destroy_surface(lost_draw?lost_draw->Resource.Display:display,lost_draw);destroy_surface(lost_read?lost_read->Resource.Display:display,lost_read);destroy_context(lost?lost->Resource.Display:display,lost);
  }
  destroy_surface(old_draw?old_draw->Resource.Display:display,old_draw);destroy_surface(old_read?old_read->Resource.Display:display,old_read);destroy_context(old_context?old_context->Resource.Display:display,old_context);
  return _eglError(EGL_BAD_ALLOC,"actual offscreen binding failed");
 }
 destroy_surface(old_draw?old_draw->Resource.Display:display,old_draw);destroy_surface(old_read?old_read->Resource.Display:display,old_read);destroy_context(old_context?old_context->Resource.Display:display,old_context);return EGL_TRUE;
}
static EGLBoolean swap(_EGLDisplay *display,_EGLSurface *surface){(void)display;if(surface->CurrentContext==_eglGetCurrentContext())glFinish();return EGL_TRUE;}
static EGLBoolean wait_client(_EGLDisplay *display,_EGLContext *context){(void)display;(void)context;glFinish();return EGL_TRUE;}
static EGLBoolean wait_native(EGLint engine){return engine==EGL_CORE_NATIVE_ENGINE?EGL_TRUE:_eglError(EGL_BAD_PARAMETER,"no native rendering engine");}
const _EGLDriver _eglDriver={.Initialize=initialize,.Terminate=terminate,.CreateContext=create_context,.DestroyContext=destroy_context,.MakeCurrent=make_current,.CreatePbufferSurface=create_pbuffer,.DestroySurface=destroy_surface,.QuerySurface=_eglQuerySurface,.SwapBuffers=swap,.WaitClient=wait_client,.WaitNative=wait_native};
/* Copy under Mesa's display lock. No host pointer escapes to guest data. */
static EGLBoolean ss_egl_read_row(EGLDisplay handle,EGLSurface surface,unsigned y,uint32_t *pixels,unsigned capacity,unsigned *width,int alpha){
 _EGLDisplay *d;_EGLSurface *base;struct own_surface *s;unsigned x;
 if(!pixels||!width||capacity>800)return EGL_FALSE;
 d=_eglLockDisplay(handle);if(!d)return EGL_FALSE;base=_eglLookupSurface(surface,d);
 if(!base||y>=(unsigned)base->Height||(unsigned)base->Width>capacity){_eglUnlockDisplay(d);return EGL_FALSE;}
 s=(void *)base;
 /* EGL pbuffer swaps need not flush: this actual readback does. */
 if(base->CurrentContext==_eglGetCurrentContext())glFinish();
 for(x=0;x<(unsigned)base->Width;x++){const unsigned char *p=s->pixels+(y*(unsigned)base->Width+x)*4;pixels[x]=((uint32_t)p[0]<<16)|((uint32_t)p[1]<<8)|p[2]|(alpha?((uint32_t)p[3]<<24):0);}
 *width=(unsigned)base->Width;_eglUnlockDisplay(d);return EGL_TRUE;
}
__attribute__((visibility("default"))) EGLBoolean ss_egl_copy_row(EGLDisplay d,EGLSurface s,unsigned y,uint32_t *p,unsigned capacity,unsigned *width){return ss_egl_read_row(d,s,y,p,capacity,width,0);}
__attribute__((visibility("default"))) EGLBoolean ss_egl_copy_row_rgba(EGLDisplay d,EGLSurface s,unsigned y,uint32_t *p,unsigned capacity,unsigned *width){return ss_egl_read_row(d,s,y,p,capacity,width,1);}
__attribute__((visibility("default"))) EGLBoolean ss_egl_resource_counts(EGLDisplay handle,unsigned *contexts,unsigned *surfaces){
 _EGLDisplay *d;struct own_display *data;if(!contexts||!surfaces)return EGL_FALSE;d=_eglLockDisplay(handle);if(!d)return EGL_FALSE;
 data=d->DriverData;*contexts=data?data->contexts:0;*surfaces=data?data->surfaces:0;_eglUnlockDisplay(d);return EGL_TRUE;
}
__attribute__((visibility("default"))) EGLBoolean ss_egl_adapter_error(EGLint error){
 if(error<EGL_NOT_INITIALIZED||error>EGL_CONTEXT_LOST)return EGL_FALSE;
 return _eglError(error,"virtual window adapter");
}
