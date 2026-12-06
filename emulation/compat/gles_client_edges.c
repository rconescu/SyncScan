/* Owned ARM controls inside the actual original-Qt-created EGL context.
 * Included as a statement fragment in the engineering caller only. */
{float vertices[8]={-1,-1,1,-1,1,1,-1,1};
 text("SS_GLES_CLIENT_EDGE_ENTER\n");glEnableVertexAttribArray(0);
#if SS_QTGL_CLIENT_EDGE == 1
 glVertexAttribPointer(0,2,GL_FLOAT,0,0,(void *)0x60000000);glDrawArrays(GL_TRIANGLE_FAN,0,4);
#elif SS_QTGL_CLIENT_EDGE == 2
 glVertexAttribPointer(0,2,GL_FLOAT,0,0,vertices);glDrawArrays(GL_TRIANGLE_FAN,0x7fffffff,4);
#elif SS_QTGL_CLIENT_EDGE == 3
 glVertexAttribPointer(0,2,GL_FLOAT,0,257,vertices);
#elif SS_QTGL_CLIENT_EDGE == 4
 {EGLDisplay d=eglGetDisplay(EGL_DEFAULT_DISPLAY);EGLConfig c;EGLint count;const EGLint choose[]={EGL_SURFACE_TYPE,EGL_PBUFFER_BIT,EGL_RENDERABLE_TYPE,EGL_OPENGL_ES2_BIT,EGL_NONE},attributes[]={EGL_CONTEXT_CLIENT_VERSION,2,EGL_NONE},size[]={EGL_WIDTH,1,EGL_HEIGHT,1,EGL_NONE};
 glVertexAttribPointer(0,2,GL_FLOAT,0,0,vertices);
 if(!eglChooseConfig(d,choose,&c,1,&count)||count!=1)fail("Client edge real second config");EGLContext peer=eglCreateContext(d,c,EGL_NO_CONTEXT,attributes);EGLSurface pbuffer=eglCreatePbufferSurface(d,c,size);if(!peer||!pbuffer||!eglMakeCurrent(d,pbuffer,pbuffer,peer))fail("Client edge real second context");
 glVertexAttribPointer(0,2,GL_FLOAT,0,0,vertices);}
#elif SS_QTGL_CLIENT_EDGE == 5
 glVertexAttribPointer(0,2,GL_FLOAT,0,0,(void *)0x60000000);glDrawArrays(GL_TRIANGLE_FAN,0,0);
 printf("SS_GLES_CLIENT_ZERO_COUNT_RETURNED_WITHOUT_GUEST_READ_GL_ERROR:%04X\n",(unsigned)glGetError());
#else
#error Unknown client-array edge control
#endif
#if SS_QTGL_CLIENT_EDGE != 5
 fail("Client edge refusal did not occur");
#endif
}
