/* Own engineering interface. Not EGL, QNX or full OpenGL ES ABI support. */
#ifndef SS_COMPAT_GRAPHICS_API_H
#define SS_COMPAT_GRAPHICS_API_H
#include "services.h"
#include "bridge_protocol.h"
int ss_gl_call(unsigned,const void *,unsigned,void *,unsigned,unsigned *);
int ss_gl_present(screen_window_t);
#endif
