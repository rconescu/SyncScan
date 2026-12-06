/* Own bounded GLES2 marshalling to actual isolated Mesa. No guest address is
 * accepted as a host pointer. Unsupported sizes/layouts stop observably; this
 * deliberately does not claim a complete GLES implementation or QNX driver. */
static void gles_refuse(void){text("SS_GLES_ARGUMENT_REFUSAL\n");finish(84);}
static unsigned gles_float(float f){unsigned u;memcpy(&u,&f,4);return u;}
static unsigned gles_rpc(unsigned operation,const void *in,unsigned bytes,void *out,unsigned capacity){unsigned n=0;if(ss_gl_call(operation,in,bytes,out,capacity,&n))gles_refuse();return n;}
static unsigned gles_value(unsigned operation,const unsigned *in,unsigned words){unsigned value=0,n=gles_rpc(operation,in,words*4,&value,4);if(n!=0&&n!=4)gles_refuse();return value;}
#include "gles_scalar_guest.h"
static unsigned char gles_message[SS_GL_MAX_PAYLOAD];
static unsigned gles_name(unsigned operation,unsigned object,const char *name,unsigned extra){unsigned n=name?(unsigned)strlen(name):0,*in=(unsigned *)gles_message;if(!n||n>256)gles_refuse();in[0]=object;in[1]=extra;in[2]=n;memcpy(in+3,name,n);return gles_value(operation,in,(12+n+3)/4);}
void glBindAttribLocation(GLuint program,GLuint index,const GLchar *name){(void)gles_name(550,program,name,index);}
GLint glGetUniformLocation(GLuint program,const GLchar *name){return (GLint)gles_name(551,program,name,0);}
GLint glGetAttribLocation(GLuint program,const GLchar *name){return (GLint)gles_name(552,program,name,0);}
void glGetIntegerv(GLenum name,GLint *values){unsigned in=name,n;if(!values)gles_refuse();n=gles_rpc(553,&in,4,values,16);if(!n||n%4)gles_refuse();}
const GLubyte *glGetString(GLenum name){static unsigned char value[8192];unsigned n=gles_rpc(554,&name,4,value,sizeof(value));if(!n)return 0;if(value[n-1])gles_refuse();return value;}
static void gles_query(unsigned operation,GLuint object,GLenum name,GLint *value){unsigned in[2]={object,name};if(!value||gles_rpc(operation,in,8,value,4)!=4)gles_refuse();}
void glGetProgramiv(GLuint object,GLenum name,GLint *value){gles_query(555,object,name,value);}
void glGetShaderiv(GLuint object,GLenum name,GLint *value){gles_query(556,object,name,value);}
static void gles_log(unsigned operation,GLuint object,GLsizei capacity,GLsizei *length,char *log){unsigned in[2]={object,(unsigned)capacity},n;if(capacity<0||capacity>4096||(capacity&&!log))gles_refuse();n=gles_rpc(operation,in,8,gles_message,4100);if(n<4||n>4+(unsigned)capacity)gles_refuse();if(length)*length=(GLsizei)*(unsigned *)gles_message;if(n>4)memcpy(log,gles_message+4,n-4);}
void glGetShaderInfoLog(GLuint object,GLsizei capacity,GLsizei *length,GLchar *log){gles_log(557,object,capacity,length,log);}
void glGetProgramInfoLog(GLuint object,GLsizei capacity,GLsizei *length,GLchar *log){gles_log(558,object,capacity,length,log);}
void glShaderSource(GLuint shader,GLsizei count,const GLchar *const *strings,const GLint *lengths){unsigned in[2]={shader,0};if(count<0||count>32||(count&&!strings))gles_refuse();for(int i=0;i<count;i++){unsigned n;if(!strings[i])gles_refuse();n=lengths&&lengths[i]>=0?(unsigned)lengths[i]:(unsigned)strlen(strings[i]);if(n>8192-in[1])gles_refuse();memcpy(gles_message+8+in[1],strings[i],n);in[1]+=n;}memcpy(gles_message,in,8);gles_rpc(559,gles_message,8+in[1],0,0);}
static void gles_generate(unsigned op,GLsizei count,GLuint *objects){if(count<0||count>64||(count&&!objects)||gles_rpc(op,&count,4,objects,(unsigned)count*4)!=(unsigned)count*4)gles_refuse();}
static void gles_delete(unsigned op,GLsizei count,const GLuint *objects){if(count<0||count>64||(count&&!objects))gles_refuse();memcpy(gles_message,&count,4);if(count)memcpy(gles_message+4,objects,(unsigned)count*4);gles_rpc(op,gles_message,4+(unsigned)count*4,0,0);}
void glGenBuffers(GLsizei count,GLuint *objects){gles_generate(560,count,objects);}
void glGenTextures(GLsizei count,GLuint *objects){gles_generate(561,count,objects);}
void glGenFramebuffers(GLsizei count,GLuint *objects){gles_generate(562,count,objects);}
void glDeleteBuffers(GLsizei count,const GLuint *objects){gles_delete(563,count,objects);}
void glDeleteTextures(GLsizei count,const GLuint *objects){gles_delete(564,count,objects);}
void glDeleteFramebuffers(GLsizei count,const GLuint *objects){gles_delete(565,count,objects);}
void glBufferSubData(GLenum target,GLintptr offset,GLsizeiptr size,const void *data){unsigned in[3]={target,(unsigned)offset,0},copied=0;if(offset<0||size<0||size>2097152||(size&&!data))gles_refuse();while(copied<(unsigned)size){unsigned part=(unsigned)size-copied;if(part>SS_GL_MAX_PAYLOAD-12)part=SS_GL_MAX_PAYLOAD-12;in[1]=(unsigned)offset+copied;in[2]=part;memcpy(gles_message,in,12);memcpy(gles_message+12,(const char *)data+copied,part);gles_rpc(567,gles_message,12+part,0,0);copied+=part;}}
void glBufferData(GLenum target,GLsizeiptr size,const void *data,GLenum usage){unsigned in[3]={target,(unsigned)size,usage};if(size<0||size>2097152)gles_refuse();gles_rpc(566,in,12,0,0);if(data&&size)glBufferSubData(target,0,size,data);}
/* Copy the three guest scalars into the existing value-only transport. */
void glVertexAttrib3fv(GLuint index,const GLfloat *values){if(!values)gles_refuse();glVertexAttrib3f(index,values[0],values[1],values[2]);}
#ifdef SS_COMPAT_GLES_CLIENT_ARRAYS
#include "gles_client_arrays.c"
#endif
void glVertexAttribPointer(GLuint index,GLint size,GLenum type,GLboolean normalized,GLsizei stride,const void *offset){
#ifdef SS_COMPAT_GLES_CLIENT_ARRAYS
 GLint bound=0;if(index>=32)gles_refuse();glGetIntegerv(GL_ARRAY_BUFFER_BINDING,&bound);gles_client_pointer(index,size,type,normalized,stride,offset,bound);if(!bound)return;
#endif
 unsigned in[6]={index,(unsigned)size,type,normalized,(unsigned)stride,(unsigned)(uintptr_t)offset};gles_rpc(568,in,24,0,0);}
void glDrawArrays(GLenum mode,GLint first,GLsizei count){
#ifdef SS_COMPAT_GLES_CLIENT_ARRAYS
 gles_client_draw(mode,first,count);
#else
 unsigned in[3]={mode,(unsigned)first,(unsigned)count};gles_rpc(569,in,12,0,0);
#endif
}
void glDrawElements(GLenum mode,GLsizei count,GLenum type,const void *offset){unsigned in[4]={mode,(unsigned)count,type,(unsigned)(uintptr_t)offset};if(count<0||count>65536)gles_refuse();gles_rpc(578,in,16,0,0);}
/* Bounded copied uniform vectors; count0 performs the real no-data Mesa call. */
void glUniform4fv(GLint location,GLsizei count,const GLfloat *values){unsigned in[2]={(unsigned)location,(unsigned)count};if(count<0||count>256||(count&&!values))gles_refuse();memcpy(gles_message,in,8);if(count)memcpy(gles_message+8,values,(unsigned)count*16);gles_rpc(575,gles_message,8+(unsigned)count*16,0,0);}
void glUniform1fv(GLint location,GLsizei count,const GLfloat *values){unsigned in[2]={(unsigned)location,(unsigned)count};if(count<0||count>256||(count&&(!values||!ss_user_readable((u32)values,(unsigned)count*4))))gles_refuse();memcpy(gles_message,in,8);if(count)memcpy(gles_message+8,values,(unsigned)count*4);gles_rpc(577,gles_message,8+(unsigned)count*4,0,0);}
void glUniformMatrix4fv(GLint location,GLsizei count,GLboolean transpose,const GLfloat *values){unsigned in[3]={(unsigned)location,(unsigned)count,transpose};if(count<0||count>16||(count&&!values))gles_refuse();memcpy(gles_message,in,12);if(count)memcpy(gles_message+12,values,(unsigned)count*64);gles_rpc(570,gles_message,12+(unsigned)count*64,0,0);}
/* Transfers deliberately bounded to one message. Large/unknown pixel layouts
 * stop explicitly instead of truncating, returning success or dereferencing a
 * guest pointer on the host. Unpack/pack alignment is validated by host state. */
void glTexImage2D(GLenum target,GLint level,GLint internal,GLsizei width,GLsizei height,GLint border,GLenum format,GLenum type,const void *pixels){unsigned in[9]={target,(unsigned)level,(unsigned)internal,(unsigned)width,(unsigned)height,(unsigned)border,format,type,0};if(width<0||height<0||width>800||height>480)gles_refuse();if(pixels){if(format!=GL_RGBA||type!=GL_UNSIGNED_BYTE||(unsigned)width*(unsigned)height>(SS_GL_MAX_PAYLOAD-36)/4)gles_refuse();in[8]=(unsigned)width*(unsigned)height*4;}memcpy(gles_message,in,36);if(in[8])memcpy(gles_message+36,pixels,in[8]);if(in[8]>SS_GL_MAX_PAYLOAD-36)gles_refuse();gles_rpc(571,gles_message,36+in[8],0,0);}
void glTexSubImage2D(GLenum target,GLint level,GLint x,GLint y,GLsizei width,GLsizei height,GLenum format,GLenum type,const void *pixels){unsigned in[9]={target,(unsigned)level,(unsigned)x,(unsigned)y,(unsigned)width,0,format,type,0},row=0,rows,row_bytes;
 if(width<0||height<0||width>800||height>480||y>2147483167||format!=GL_RGBA||type!=GL_UNSIGNED_BYTE||(!pixels&&width&&height))gles_refuse();row_bytes=(unsigned)width*4;
 if(!row_bytes||!height){memcpy(gles_message,in,36);gles_rpc(572,gles_message,36,0,0);return;}
 while(row<(unsigned)height){rows=(SS_GL_MAX_PAYLOAD-36)/row_bytes;if(rows>(unsigned)height-row)rows=(unsigned)height-row;in[3]=(unsigned)y+row;in[5]=rows;in[8]=rows*row_bytes;memcpy(gles_message,in,36);memcpy(gles_message+36,(const char *)pixels+row*row_bytes,in[8]);gles_rpc(572,gles_message,36+in[8],0,0);row+=rows;}
}
void glReadPixels(GLint x,GLint y,GLsizei width,GLsizei height,GLenum format,GLenum type,void *pixels){unsigned in[6]={(unsigned)x,(unsigned)y,(unsigned)width,(unsigned)height,format,type},bytes;if(width<0||height<0||width>800||height>480||format!=GL_RGBA||type!=GL_UNSIGNED_BYTE||(unsigned)width*(unsigned)height>4096||(!pixels&&width&&height))gles_refuse();bytes=(unsigned)width*(unsigned)height*4;if(gles_rpc(573,in,24,pixels,bytes)!=bytes)gles_refuse();}
void glShaderBinary(GLsizei count,const GLuint *shaders,GLenum format,const void *binary,GLsizei length){unsigned in[3]={(unsigned)count,format,(unsigned)length};if(count<0||count>64||length<0||length>8192||(count&&!shaders)||(length&&!binary))gles_refuse();memcpy(gles_message,in,12);if(count)memcpy(gles_message+12,shaders,(unsigned)count*4);if(length)memcpy(gles_message+12+count*4,binary,(unsigned)length);gles_rpc(574,gles_message,12+count*4+(unsigned)length,0,0);}
static __eglMustCastToProperFunctionPointerType gles_lookup(const char *name){
#include "gles_scalar_lookup.h"
#define LOOKUP(n) if(!strcmp(name,#n))return (__eglMustCastToProperFunctionPointerType)n
 LOOKUP(glVertexAttrib3fv);LOOKUP(glBindAttribLocation);LOOKUP(glGetUniformLocation);LOOKUP(glGetAttribLocation);LOOKUP(glGetIntegerv);LOOKUP(glGetString);LOOKUP(glGetProgramiv);LOOKUP(glGetShaderiv);LOOKUP(glGetShaderInfoLog);LOOKUP(glGetProgramInfoLog);LOOKUP(glShaderSource);LOOKUP(glGenBuffers);LOOKUP(glGenTextures);LOOKUP(glGenFramebuffers);LOOKUP(glDeleteBuffers);LOOKUP(glDeleteTextures);LOOKUP(glDeleteFramebuffers);LOOKUP(glBufferData);LOOKUP(glBufferSubData);LOOKUP(glVertexAttribPointer);LOOKUP(glDrawArrays);LOOKUP(glDrawElements);LOOKUP(glUniform1fv);LOOKUP(glUniform4fv);LOOKUP(glUniformMatrix4fv);LOOKUP(glTexImage2D);LOOKUP(glTexSubImage2D);LOOKUP(glReadPixels);LOOKUP(glShaderBinary);
#undef LOOKUP
 return 0;
}
