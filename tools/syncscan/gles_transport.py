"""Own bounded scalar GLES marshalling. Public Khronos APIs, no SDK code.
Pointers are handled separately; never forwarded as host addresses.
"""
SCALAR = [
 ('glActiveTexture',['GLenum'],'void'),('glAttachShader',['GLuint','GLuint'],'void'),
 ('glBindTexture',['GLenum','GLuint'],'void'),('glBlendEquationSeparate',['GLenum','GLenum'],'void'),
 ('glBlendFuncSeparate',['GLenum']*4,'void'),('glCompileShader',['GLuint'],'void'),
 ('glCreateProgram',[],'GLuint'),('glCreateShader',['GLenum'],'GLuint'),
 ('glDeleteProgram',['GLuint'],'void'),('glDeleteShader',['GLuint'],'void'),
 ('glDisable',['GLenum'],'void'),('glDisableVertexAttribArray',['GLuint'],'void'),
 ('glEnable',['GLenum'],'void'),('glEnableVertexAttribArray',['GLuint'],'void'),
 ('glFinish',[],'void'),('glLinkProgram',['GLuint'],'void'),
 ('glPixelStorei',['GLenum','GLint'],'void'),('glScissor',['GLint']*4,'void'),
 ('glTexParameteri',['GLenum','GLenum','GLint'],'void'),('glUniform1i',['GLint']*2,'void'),
 ('glUniform4f',['GLint']+['GLfloat']*4,'void'),('glUseProgram',['GLuint'],'void'),
 ('glViewport',['GLint']*4,'void'),('glBindFramebuffer',['GLenum','GLuint'],'void'),
 ('glFramebufferTexture2D',['GLenum','GLenum','GLenum','GLuint','GLint'],'void'),
 ('glCheckFramebufferStatus',['GLenum'],'GLenum'),('glBindBuffer',['GLenum','GLuint'],'void'),
 ('glStencilFunc',['GLenum','GLint','GLuint'],'void'),
 ('glStencilOp',['GLenum']*3,'void'),('glStencilMask',['GLuint'],'void'),
 ('glClearStencil',['GLint'],'void'),
 ('glVertexAttrib3f',['GLuint']+['GLfloat']*3,'void'),
 ('glBlendFunc',['GLenum']*2,'void'),
 ('glDepthMask',['GLboolean'],'void'),
 ('glDepthFunc',['GLenum'],'void'),
 ('glClearDepthf',['GLfloat'],'void'),
 ('glColorMask',['GLboolean']*4,'void'),
]

def generate(folder):
 if 512+len(SCALAR)>550:raise ValueError('Scalar GLES operation range overlaps pointer operations')
 guest=['/* Generated own scalar bindings. No pointer crosses the wire. */'];host=['/* Generated actual Mesa calls after exact request validation. */'];lookup=[]
 for index,(name,types,result) in enumerate(SCALAR,512):
  args=[f'{kind} a{i}' for i,kind in enumerate(types)];values=[f'gles_float(a{i})' if kind=='GLfloat' else f'(unsigned)a{i}' for i,kind in enumerate(types)]
  guest.append(f'{result} {name}('+(','.join(args) or 'void')+'){'+('unsigned in[]={'+','.join(values)+'};' if types else '')+f'unsigned result=gles_value({index},'+('in' if types else '0')+f',{len(types)});'+('return ('+result+')result;' if result!='void' else '(void)result;')+'}')
  call=name+'('+','.join(f'host_float(get(p,{i}))' if kind=='GLfloat' else f'({kind})get(p,{i})' for i,kind in enumerate(types))+')'
  host.append(f'case {index}:if(!words(p,n,{len(types)}))return -1;'+('put(out,(unsigned)'+call+');*size=4;' if result!='void' else call+';')+'return 0;')
  lookup.append(f'if(!strcmp(name,"{name}"))return (__eglMustCastToProperFunctionPointerType){name};')
 (folder/'gles_scalar_guest.h').write_text('\n'.join(guest)+'\n');(folder/'gles_scalar_host.h').write_text('\n'.join(host)+'\n');(folder/'gles_scalar_lookup.h').write_text('\n'.join(lookup)+'\n')
 return [name for name,_,_ in SCALAR]
