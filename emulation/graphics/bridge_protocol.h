/* Own bounded UART command transport for isolated host Mesa rendering.
 * Not a QNX protocol or a hardware GPU register specification. */
#ifndef SS_GL_BRIDGE_PROTOCOL_H
#define SS_GL_BRIDGE_PROTOCOL_H
#define SS_GL_MAGIC 0x314c4753u
#define SS_GL_MAX_PAYLOAD 16384u
enum ss_gl_operation {SS_GL_INIT=1,SS_GL_SHADER,SS_GL_SOURCE,SS_GL_COMPILE,SS_GL_SHADER_QUERY,
 SS_GL_PROGRAM,SS_GL_ATTACH,SS_GL_LINK,SS_GL_PROGRAM_QUERY,SS_GL_USE,SS_GL_CLEAR,
 SS_GL_DRAW_ARRAY,SS_GL_LOCATION,SS_GL_ERROR,SS_GL_ROW,SS_GL_DELETE_SHADER,
 SS_GL_DELETE_PROGRAM,SS_GL_DESTROY,SS_GL_ENABLE,SS_GL_VERSION};
struct ss_gl_message {unsigned magic,sequence,operation,bytes,checksum;};
static unsigned ss_gl_checksum(const unsigned char *data,unsigned size){unsigned h=2166136261u;while(size--)h=(h^*data++)*16777619u;return h;}
#endif
