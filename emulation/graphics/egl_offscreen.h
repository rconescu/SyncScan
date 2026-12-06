/* Own host-only adapter boundary; no pointer is exposed to the ARM guest. */
#ifndef SS_EGL_OFFSCREEN_H
#define SS_EGL_OFFSCREEN_H
#include <EGL/egl.h>
#include <stdint.h>
EGLBoolean ss_egl_copy_row(EGLDisplay,EGLSurface,unsigned,uint32_t *,unsigned,unsigned *);
EGLBoolean ss_egl_copy_row_rgba(EGLDisplay,EGLSurface,unsigned,uint32_t *,unsigned,unsigned *);
EGLBoolean ss_egl_resource_counts(EGLDisplay,unsigned *,unsigned *);
EGLBoolean ss_egl_adapter_error(EGLint);
#endif
