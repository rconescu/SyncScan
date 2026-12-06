/* Independent single-client-context GLES2 CPU vertex lowering. Guest addresses
 * stay in the guest; real copied vertex bytes feed bounded temporary Mesa VBOs.
 * Only enabled arrays are read. Query APIs other than the internal enabled-state
 * query remain unsupported. No full GLES conformance/deferred-client lifetime
 * claim: destroying the tracked context forgets its descriptors.
 */
#ifndef SS_COMPAT_SCREEN_FILL
#error Client-array copies require the qualified user-readable memory checker
#endif
static struct {const void *pointer;unsigned size,type,normalized,stride,defined;} gles_clients[32];
static unsigned gles_client_context,gles_client_reported;
static void gles_client_forget_context(unsigned id){if(id==gles_client_context){memset(gles_clients,0,sizeof(gles_clients));gles_client_context=gles_client_reported=0;}}
static void gles_client_pointer(GLuint index,GLint size,GLenum type,GLboolean normalized,GLsizei stride,const void *pointer,GLint bound){
 unsigned context=(unsigned)(uintptr_t)eglGetCurrentContext();GLint maximum=0;
 if(!context)gles_refuse();if(bound){if(context==gles_client_context)gles_clients[index].defined=0;return;}
 glGetIntegerv(GL_MAX_VERTEX_ATTRIBS,&maximum);
 if(!pointer||index>=32||maximum<1||maximum>32||index>=(unsigned)maximum||size<1||size>4||(type!=GL_FLOAT&&type!=GL_UNSIGNED_BYTE)||normalized>1||stride<0||stride>256)gles_refuse();
 if(gles_client_context&&gles_client_context!=context)gles_refuse();
 gles_client_context=context;gles_clients[index].pointer=pointer;gles_clients[index].size=(unsigned)size;gles_clients[index].type=type;gles_clients[index].normalized=normalized;gles_clients[index].stride=(unsigned)stride;gles_clients[index].defined=1;
}
static void gles_client_draw(GLenum mode,GLint first,GLsizei count){
 unsigned args[3]={mode,(unsigned)first,(unsigned)count},selected[32],elements[32],strides[32],slots=0,i;GLuint temporary[32];GLint saved=0;
 unsigned context=(unsigned)(uintptr_t)eglGetCurrentContext();
 if(first<0||count<0||count>65536)gles_refuse();
 if(!count||context!=gles_client_context){gles_rpc(569,args,12,0,0);return;}
 /* Preflight every guest range before generating or filling any host buffer. */
 for(i=0;i<32;i++)if(gles_clients[i].defined){unsigned request[2]={i,GL_VERTEX_ATTRIB_ARRAY_ENABLED},enabled=0;
  if(gles_rpc(576,request,8,&enabled,4)!=4||enabled>1)gles_refuse();if(!enabled)continue;
  unsigned element=gles_clients[i].size*(gles_clients[i].type==GL_FLOAT?4:1),stride=gles_clients[i].stride?gles_clients[i].stride:element;
  uint64_t start=(uint64_t)(uintptr_t)gles_clients[i].pointer+(uint64_t)(unsigned)first*stride,span=(uint64_t)((unsigned)count-1)*stride+element,total=((uint64_t)(unsigned)first+(unsigned)count)*element;
  if(total>2097152||span>2097152||start>0xffffffffu||span>0xffffffffu-start||!ss_user_readable((u32)start,(u32)span))gles_refuse();
  selected[slots]=i;elements[slots]=element;strides[slots]=stride;slots++;
 }
 if(!slots){gles_rpc(569,args,12,0,0);return;}
 glGetIntegerv(GL_ARRAY_BUFFER_BINDING,&saved);glGenBuffers((GLsizei)slots,temporary);
 for(i=0;i<slots;i++){unsigned index=selected[i],element=elements[i],j,bytes=(unsigned)count*element;unsigned char *packed=malloc(bytes);
  if(!temporary[i]||!packed)gles_refuse();
  const unsigned char *source=(const unsigned char *)gles_clients[index].pointer+(unsigned)first*strides[i];
  for(j=0;j<(unsigned)count;j++)memcpy(packed+j*element,source+j*strides[i],element);
  glBindBuffer(GL_ARRAY_BUFFER,temporary[i]);glBufferData(GL_ARRAY_BUFFER,((unsigned)first+(unsigned)count)*element,0,GL_STREAM_DRAW);glBufferSubData(GL_ARRAY_BUFFER,(unsigned)first*element,bytes,packed);free(packed);
  unsigned pointer[6]={index,gles_clients[index].size,gles_clients[index].type,gles_clients[index].normalized,0,0};gles_rpc(568,pointer,24,0,0);
 }
 glBindBuffer(GL_ARRAY_BUFFER,(GLuint)saved);gles_rpc(569,args,12,0,0);
 /* Complete actual work before reclaiming these private transfer buffers. */
 glFinish();glDeleteBuffers((GLsizei)slots,temporary);glBindBuffer(GL_ARRAY_BUFFER,(GLuint)saved);
 if(!gles_client_reported){printf("SS_GLES_REAL_CLIENT_VERTEX_COPY arrays=%u first=%u count=%u\n",slots,(unsigned)first,(unsigned)count);gles_client_reported=1;}
}
