/* Own bounded UART command transport for isolated host Mesa rendering.
 * Not a QNX protocol or a hardware GPU register specification. */
#ifndef SS_GL_BRIDGE_PROTOCOL_H
#define SS_GL_BRIDGE_PROTOCOL_H
#define SS_GL_MAGIC 0x314c4753u
#define SS_GL_MAX_PAYLOAD 16384u
/* Independent lab transfer slot, not an OMAP GPU register or QNX interface. */
#define SS_GL_RAM_ADDRESS 0x87e00000u
#define SS_GL_RAM_OFFSET 0x07e00000u
#define SS_GL_RAM_BYTES 0x00200000u
enum ss_gl_operation {SS_GL_INIT=1,SS_GL_SHADER,SS_GL_SOURCE,SS_GL_COMPILE,SS_GL_SHADER_QUERY,
 SS_GL_PROGRAM,SS_GL_ATTACH,SS_GL_LINK,SS_GL_PROGRAM_QUERY,SS_GL_USE,SS_GL_CLEAR,
 SS_GL_DRAW_ARRAY,SS_GL_LOCATION,SS_GL_ERROR,SS_GL_ROW,SS_GL_DELETE_SHADER,
 SS_GL_DELETE_PROGRAM,SS_GL_DESTROY,SS_GL_ENABLE,SS_GL_VERSION,SS_GL_CLEAR_COLOR,SS_GL_CLEAR_MASK};
enum ss_egl_operation {SS_EGL_DISPLAY=256,SS_EGL_INITIALIZE,SS_EGL_CONFIGS,
 SS_EGL_CHOOSE,SS_EGL_CONFIG_ATTRIBUTE,SS_EGL_CONTEXT,SS_EGL_WINDOW_SURFACE,
 SS_EGL_CURRENT,SS_EGL_INTERVAL,SS_EGL_SWAP,SS_EGL_ERROR,SS_EGL_DESTROY_CONTEXT,
 SS_EGL_DESTROY_SURFACE,SS_EGL_TERMINATE,SS_EGL_PROC,SS_EGL_ROW,SS_EGL_SET_ERROR,SS_EGL_ROWS,SS_EGL_RAM};
struct ss_gl_message {unsigned magic,sequence,operation,bytes,checksum;};
static unsigned ss_gl_checksum(const unsigned char *data,unsigned size){unsigned h=2166136261u;while(size--)h=(h^*data++)*16777619u;return h;}
#endif
