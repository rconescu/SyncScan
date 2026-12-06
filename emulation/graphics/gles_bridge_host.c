/* Own bounded GLES wire decoder. Every supported command invokes actual Mesa.
 * No guest address is a host pointer; data is copied through bounded messages.
 * Limits are reference-lab limits, not physical APIM/GLES conformance claims. */
static float host_float(unsigned u){float f;memcpy(&f,&u,4);return f;}
static struct {OSMesaContext context;GLuint id;unsigned bytes;} gl_allocations[64];
static int gl_buffer_budget(GLuint id,unsigned bytes){unsigned total=0,slot=64;OSMesaContext current=OSMesaGetCurrentContext();for(unsigned i=0;i<64;i++){if(gl_allocations[i].id==id&&gl_allocations[i].context==current)slot=i;else total+=gl_allocations[i].bytes;}if(slot==64)for(unsigned i=0;i<64;i++)if(!gl_allocations[i].id){slot=i;break;}if(slot==64||bytes>2097152||total>16777216-bytes)return -1;gl_allocations[slot].context=current;gl_allocations[slot].id=id;gl_allocations[slot].bytes=bytes;return 0;}
static int gl_draw_bounds(GLint first,GLsizei count){GLint maximum,saved;if(first<0||count<0||count>65536)return -1;if(!count)return 0;glGetIntegerv(GL_MAX_VERTEX_ATTRIBS,&maximum);glGetIntegerv(GL_ARRAY_BUFFER_BINDING,&saved);if(maximum<1||maximum>32)return -1;
 for(GLuint i=0;i<(GLuint)maximum;i++){GLint enabled,size,type,stride,buffer,bytes;void *offset=NULL;glGetVertexAttribiv(i,GL_VERTEX_ATTRIB_ARRAY_ENABLED,&enabled);if(!enabled)continue;glGetVertexAttribiv(i,GL_VERTEX_ATTRIB_ARRAY_BUFFER_BINDING,&buffer);glGetVertexAttribiv(i,GL_VERTEX_ATTRIB_ARRAY_SIZE,&size);glGetVertexAttribiv(i,GL_VERTEX_ATTRIB_ARRAY_TYPE,&type);glGetVertexAttribiv(i,GL_VERTEX_ATTRIB_ARRAY_STRIDE,&stride);glGetVertexAttribPointerv(i,GL_VERTEX_ATTRIB_ARRAY_POINTER,&offset);if(!buffer||size<1||size>4||stride<0||stride>256||(type!=GL_FLOAT&&type!=GL_UNSIGNED_BYTE))return -1;unsigned element=(unsigned)size*(type==GL_FLOAT?4:1);if(!stride)stride=(GLint)element;glBindBuffer(GL_ARRAY_BUFFER,(GLuint)buffer);glGetBufferParameteriv(GL_ARRAY_BUFFER,GL_BUFFER_SIZE,&bytes);glBindBuffer(GL_ARRAY_BUFFER,(GLuint)saved);uint64_t end=(uintptr_t)offset+((uint64_t)(unsigned)first+(unsigned)count-1)*(unsigned)stride+element;if(bytes<0||end>(unsigned)bytes)return -1;
 }return 0;}
static int process_gles(unsigned operation,const unsigned char *p,unsigned n,unsigned char *out,unsigned *size){GLint value=0;*size=0;if(!OSMesaGetCurrentContext())return -1;
 /* Only GLES2 buffer targets; CPU data transfers cannot silently become PBO offsets. */
 if(operation==538&&n==8&&get(p,0)!=GL_ARRAY_BUFFER&&get(p,0)!=GL_ELEMENT_ARRAY_BUFFER)return -1;
 switch(operation){
#include "gles_scalar_host.h"
 case 550:case 551:case 552:{char name[257];unsigned length;if(n<12||(length=get(p,2))>256||!length||n!=(12+length+3)/4*4)return -1;memcpy(name,p+12,length);name[length]=0;if(memchr(name,0,length))return -1;if(operation==550){glBindAttribLocation(get(p,0),get(p,1),name);put(out,0);}else put(out,(unsigned)(operation==551?glGetUniformLocation(get(p,0),name):glGetAttribLocation(get(p,0),name)));*size=4;return 0;}
 case 553:{unsigned count=1;if(!words(p,n,1))return -1;switch(get(p,0)){
  case GL_MAX_TEXTURE_SIZE:case GL_FRAMEBUFFER_BINDING:case GL_NUM_SHADER_BINARY_FORMATS:case GL_CURRENT_PROGRAM:case GL_ARRAY_BUFFER_BINDING:case GL_ELEMENT_ARRAY_BUFFER_BINDING:case GL_MAX_VERTEX_ATTRIBS:case GL_PACK_ALIGNMENT:case GL_UNPACK_ALIGNMENT:break;
  case GL_VIEWPORT:case GL_SCISSOR_BOX:count=4;break;
  default:fprintf(stderr,"SS_GLES_UNSUPPORTED_INTEGER_QUERY name=%u\n",get(p,0));return -1;}
  GLint values[4]={0};glGetIntegerv(get(p,0),values);memcpy(out,values,count*4);*size=count*4;return 0;}
 case 554:{const char *value;if(!words(p,n,1))return -1;/* This adapter implements no GL extensions; do not advertise host-only entrypoints. */value=get(p,0)==GL_EXTENSIONS?"":(const char *)glGetString(get(p,0));if(!value)return 0;unsigned length=(unsigned)strlen(value);if(length>=8192)return -1;memcpy(out,value,length+1);*size=length+1;return 0;}
 case 555:case 556:if(!words(p,n,2))return -1;switch(get(p,1)){case GL_COMPILE_STATUS:case GL_LINK_STATUS:case GL_INFO_LOG_LENGTH:case GL_DELETE_STATUS:case GL_SHADER_TYPE:case GL_ACTIVE_ATTRIBUTES:case GL_ACTIVE_UNIFORMS:case GL_ATTACHED_SHADERS:case GL_VALIDATE_STATUS:break;default:return -1;}if(operation==555)glGetProgramiv(get(p,0),get(p,1),&value);else glGetShaderiv(get(p,0),get(p,1),&value);put(out,(unsigned)value);*size=4;return 0;
 case 557:case 558:{GLsizei length=0;unsigned capacity;if(!words(p,n,2)||(capacity=get(p,1))>4096)return -1;if(operation==557)glGetShaderInfoLog(get(p,0),(GLsizei)capacity,&length,(char *)out+4);else glGetProgramInfoLog(get(p,0),(GLsizei)capacity,&length,(char *)out+4);if(length<0||(unsigned)length>capacity)return -1;put(out,(unsigned)length);*size=4+(capacity?(unsigned)length+1:0);return 0;}
 case 559:{const char *source=(const char *)p+8;GLint length;if(n<8||get(p,1)>8192||get(p,1)!=n-8)return -1;length=(GLint)get(p,1);glShaderSource(get(p,0),1,&source,&length);return 0;}
 case 560:case 561:case 562:{GLuint objects[64];unsigned count;if(!words(p,n,1)||(count=get(p,0))>64)return -1;if(operation==560)glGenBuffers((GLsizei)count,objects);else if(operation==561)glGenTextures((GLsizei)count,objects);else glGenFramebuffers((GLsizei)count,objects);memcpy(out,objects,count*4);*size=count*4;return 0;}
 case 563:case 564:case 565:{GLuint objects[64];unsigned count;if(n<4||(count=get(p,0))>64||n!=4+count*4)return -1;memcpy(objects,p+4,count*4);if(operation==563){glDeleteBuffers((GLsizei)count,objects);for(unsigned i=0;i<count;i++)for(unsigned j=0;j<64;j++)if(gl_allocations[j].context==OSMesaGetCurrentContext()&&gl_allocations[j].id==objects[i])memset(&gl_allocations[j],0,sizeof(gl_allocations[j]));}else if(operation==564)glDeleteTextures((GLsizei)count,objects);else glDeleteFramebuffers((GLsizei)count,objects);return 0;}
 case 566:{GLint bound=0;if(!words(p,n,3)||get(p,1)>2097152||(get(p,0)!=GL_ARRAY_BUFFER&&get(p,0)!=GL_ELEMENT_ARRAY_BUFFER))return -1;glGetIntegerv(get(p,0)==GL_ARRAY_BUFFER?GL_ARRAY_BUFFER_BINDING:GL_ELEMENT_ARRAY_BUFFER_BINDING,&bound);if(!bound||gl_buffer_budget((GLuint)bound,get(p,1)))return -1;glBufferData(get(p,0),(GLsizeiptr)get(p,1),NULL,get(p,2));return 0;}
 case 567:{GLint bytes=0;if(n<12||get(p,2)!=n-12||(get(p,0)!=GL_ARRAY_BUFFER&&get(p,0)!=GL_ELEMENT_ARRAY_BUFFER))return -1;glGetBufferParameteriv(get(p,0),GL_BUFFER_SIZE,&bytes);if(bytes<0||get(p,1)>(unsigned)bytes||get(p,2)>(unsigned)bytes-get(p,1))return -1;glBufferSubData(get(p,0),(GLintptr)get(p,1),(GLsizeiptr)get(p,2),p+12);return 0;}
 case 568:{GLint bound=0;if(!words(p,n,6))return -1;glGetIntegerv(GL_ARRAY_BUFFER_BINDING,&bound);if(get(p,0)>31||get(p,1)<1||get(p,1)>4||(get(p,2)!=GL_FLOAT&&get(p,2)!=GL_UNSIGNED_BYTE)||get(p,3)>1||get(p,4)>256||get(p,5)>2097152||!bound){fprintf(stderr,"SS_GLES_VERTEX_POINTER_REFUSED index=%u size=%u type=%u normalized=%u stride=%u token=%08X array_buffer=%d\n",get(p,0),get(p,1),get(p,2),get(p,3),get(p,4),get(p,5),bound);return -1;}glVertexAttribPointer(get(p,0),(GLint)get(p,1),get(p,2),(GLboolean)get(p,3),(GLsizei)get(p,4),(const void *)(uintptr_t)get(p,5));return 0;}
 case 569:if(!words(p,n,3)||gl_draw_bounds((GLint)get(p,1),(GLsizei)get(p,2)))return -1;glDrawArrays(get(p,0),(GLint)get(p,1),(GLsizei)get(p,2));return 0;
 case 570:{float values[256];unsigned count;if(n<12||(count=get(p,1))>16||get(p,2)>1||n!=12+count*64)return -1;memcpy(values,p+12,count*64);glUniformMatrix4fv((GLint)get(p,0),(GLsizei)count,(GLboolean)get(p,2),values);return 0;}
 case 571:{unsigned bytes;if(n<36||(bytes=get(p,8))!=n-36||get(p,3)>800||get(p,4)>480)return -1;if(bytes&&(get(p,6)!=GL_RGBA||get(p,7)!=GL_UNSIGNED_BYTE||bytes!=get(p,3)*get(p,4)*4))return -1;GLint alignment;glGetIntegerv(GL_UNPACK_ALIGNMENT,&alignment);if(bytes&&(alignment<1||alignment>8||(get(p,3)*4)%(unsigned)alignment))return -1;glTexImage2D(get(p,0),(GLint)get(p,1),(GLint)get(p,2),(GLsizei)get(p,3),(GLsizei)get(p,4),(GLint)get(p,5),get(p,6),get(p,7),bytes?p+36:NULL);return 0;}
 case 572:{unsigned bytes;if(n<36||(bytes=get(p,8))!=n-36||get(p,4)>800||get(p,5)>480||get(p,6)!=GL_RGBA||get(p,7)!=GL_UNSIGNED_BYTE||bytes!=get(p,4)*get(p,5)*4)return -1;GLint alignment;glGetIntegerv(GL_UNPACK_ALIGNMENT,&alignment);if(alignment<1||alignment>8||(get(p,4)*4)%(unsigned)alignment)return -1;glTexSubImage2D(get(p,0),(GLint)get(p,1),(GLint)get(p,2),(GLint)get(p,3),(GLsizei)get(p,4),(GLsizei)get(p,5),get(p,6),get(p,7),p+36);return 0;}
 case 573:{unsigned bytes;if(!words(p,n,6)||get(p,2)>800||get(p,3)>480||get(p,4)!=GL_RGBA||get(p,5)!=GL_UNSIGNED_BYTE||(bytes=get(p,2)*get(p,3)*4)>SS_GL_MAX_PAYLOAD)return -1;GLint alignment;glGetIntegerv(GL_PACK_ALIGNMENT,&alignment);if(alignment<1||alignment>8||(get(p,2)*4)%(unsigned)alignment)return -1;memset(out,0,bytes);glReadPixels((GLint)get(p,0),(GLint)get(p,1),(GLsizei)get(p,2),(GLsizei)get(p,3),get(p,4),get(p,5),out);*size=bytes;return 0;}
 case 574:{GLuint shaders[64];unsigned count,length;if(n<12||(count=get(p,0))>64||(length=get(p,2))>8192||n!=12+count*4+length)return -1;memcpy(shaders,p+12,count*4);glShaderBinary((GLsizei)count,shaders,get(p,1),p+12+count*4,(GLsizei)length);return 0;}
 case 576:{GLint maximum=0,enabled=0;if(!words(p,n,2)||get(p,1)!=GL_VERTEX_ATTRIB_ARRAY_ENABLED)return -1;glGetIntegerv(GL_MAX_VERTEX_ATTRIBS,&maximum);if(maximum<1||maximum>32||get(p,0)>=(unsigned)maximum)return -1;glGetVertexAttribiv(get(p,0),GL_VERTEX_ATTRIB_ARRAY_ENABLED,&enabled);put(out,(unsigned)enabled);*size=4;return 0;}
 case 575:{float values[1024];unsigned count;if(n<8||(count=get(p,1))>256||n!=8+count*16)return -1;if(count)memcpy(values,p+8,count*16);glUniform4fv((GLint)get(p,0),(GLsizei)count,values);return 0;}
 case 577:{float values[256];unsigned count;if(n<8||(count=get(p,1))>256||n!=8+count*4)return -1;if(count)memcpy(values,p+8,count*4);glUniform1fv((GLint)get(p,0),(GLsizei)count,values);return 0;}
 case 578:{GLint buffer=0,bytes=0;unsigned count,type,offset,element,maximum=0;const unsigned char *mapped;
  if(!words(p,n,4)||(count=get(p,1))>65536)return -1;type=get(p,2);offset=get(p,3);
  if(type!=GL_UNSIGNED_BYTE&&type!=GL_UNSIGNED_SHORT)return -1;element=type==GL_UNSIGNED_SHORT?2:1;
  if(offset>2097152||offset%element)return -1;
  if(count){glGetIntegerv(GL_ELEMENT_ARRAY_BUFFER_BINDING,&buffer);if(!buffer)return -1;
   glGetBufferParameteriv(GL_ELEMENT_ARRAY_BUFFER,GL_BUFFER_SIZE,&bytes);
   if(bytes<0||(uint64_t)offset+(uint64_t)count*element>(unsigned)bytes)return -1;
   /* Reuse actual Mesa's supported EXT map-buffer-range implementation. Only
    * this owned host buffer is mapped; no guest address is dereferenced. */
   mapped=glMapBufferRange(GL_ELEMENT_ARRAY_BUFFER,(GLintptr)offset,(GLsizeiptr)(count*element),GL_MAP_READ_BIT);
   if(!mapped)return -1;
   for(unsigned i=0;i<count;i++){unsigned value=mapped[i*element];if(element==2)value|=(unsigned)mapped[i*element+1]<<8;if(value>maximum)maximum=value;}
   if(!glUnmapBuffer(GL_ELEMENT_ARRAY_BUFFER)||gl_draw_bounds((GLint)maximum,1))return -1;
  }
  glDrawElements(get(p,0),(GLsizei)count,type,(const void *)(uintptr_t)offset);return 0;}
 default:return -1;
 }
}
