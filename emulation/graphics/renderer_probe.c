/* Own offscreen integration caller, not factory artwork or guest execution.
 * All rendering/shader work is done by the reviewed Mesa library. */
#define GL_GLEXT_PROTOTYPES 1
#include <GL/osmesa.h>
#include <GL/gl.h>
#include <GL/glext.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <time.h>
#include <sys/resource.h>
#define REQUIRE(x,n) do{if(!(x)){fprintf(stderr,"Actual Mesa acceptance failed at %d GL=%x\n",n,glGetError());return n;}}while(0)
static GLuint shader(GLenum kind,const char *text,int success){GLuint id=glCreateShader(kind);GLint result;char log[512];glShaderSource(id,1,&text,NULL);glCompileShader(id);glGetShaderiv(id,GL_COMPILE_STATUS,&result);if((result!=0)!=success){glGetShaderInfoLog(id,sizeof(log),NULL,log);fprintf(stderr,"Actual shader compiler: %.511s\n",log);return 0;}return id;}
static double now(void){struct timespec t;clock_gettime(CLOCK_MONOTONIC,&t);return t.tv_sec+t.tv_nsec/1e9;}
int main(int argc,char **argv){
 int attributes[]={OSMESA_FORMAT,OSMESA_RGBA,OSMESA_PROFILE,OSMESA_COMPAT_PROFILE,OSMESA_CONTEXT_MAJOR_VERSION,3,OSMESA_CONTEXT_MINOR_VERSION,3,0};
 const char *vertex="#version 100\nattribute vec2 position; void main(){gl_Position=vec4(position,0.0,1.0);}";
 const char *fragment="#version 100\nprecision mediump float; uniform vec4 colour; void main(){gl_FragColor=colour;}";
 float vertices[]={-.8f,-.8f,.8f,-.8f,0,.8f};unsigned char *pixels,*second;OSMesaContext context,other;GLuint vs,fs,program,bad;GLint linked,location,colour;struct rusage usage;double start=now();FILE *file;
 REQUIRE(argc==2||(argc==3&&!strcmp(argv[2],"--gles")),10);
 if(argc==3){attributes[3]=0x5353;attributes[5]=2;attributes[7]=0;}
 pixels=calloc(800*480,4);second=calloc(800*480,4);REQUIRE(pixels&&second,11);
 context=OSMesaCreateContextAttribs(attributes,NULL);REQUIRE(context,12);REQUIRE(OSMesaMakeCurrent(context,pixels,GL_UNSIGNED_BYTE,800,480),13);OSMesaPixelStore(OSMESA_Y_UP,0);
 REQUIRE(strstr((const char *)glGetString(GL_RENDERER),"softpipe"),14);
 if(argc==3)REQUIRE(strstr((const char *)glGetString(GL_VERSION),"OpenGL ES"),28);
 vs=shader(GL_VERTEX_SHADER,vertex,1);fs=shader(GL_FRAGMENT_SHADER,fragment,1);REQUIRE(vs&&fs,15);
 program=glCreateProgram();glAttachShader(program,vs);glAttachShader(program,fs);glLinkProgram(program);glGetProgramiv(program,GL_LINK_STATUS,&linked);REQUIRE(linked,16);
 glUseProgram(program);location=glGetAttribLocation(program,"position");colour=glGetUniformLocation(program,"colour");REQUIRE(location>=0&&colour>=0,17);glViewport(0,0,800,480);glClearColor(0,0,1,1);glClear(GL_COLOR_BUFFER_BIT);glUniform4f(colour,1,0,0,1);
 glVertexAttribPointer((GLuint)location,2,GL_FLOAT,GL_FALSE,0,vertices);glEnableVertexAttribArray((GLuint)location);glDrawArrays(GL_TRIANGLES,0,3);glFinish();REQUIRE(glGetError()==GL_NO_ERROR,18);
 REQUIRE(pixels[(240*800+400)*4]==255&&pixels[(240*800+400)*4+2]==0&&pixels[0]==0&&pixels[2]==255,19);
 bad=shader(GL_FRAGMENT_SHADER,"#version 100\nthis is invalid shader syntax",0);REQUIRE(bad,20);glDeleteShader(bad);
 glEnable(0xffffffffu);REQUIRE(glGetError()==GL_INVALID_ENUM&&glGetError()==GL_NO_ERROR,21);
 other=OSMesaCreateContextAttribs(attributes,NULL);REQUIRE(other&&OSMesaMakeCurrent(other,second,GL_UNSIGNED_BYTE,800,480),22);glClearColor(0,1,0,1);glClear(GL_COLOR_BUFFER_BIT);glFinish();REQUIRE(second[1]==255&&second[0]==0,23);
 REQUIRE(pixels[(240*800+400)*4]==255&&OSMesaMakeCurrent(context,pixels,GL_UNSIGNED_BYTE,800,480),24);REQUIRE(glIsProgram(program)&&glGetError()==GL_NO_ERROR,25);
 file=fopen(argv[1],"wb");REQUIRE(file&&fwrite(pixels,1,800*480*4,file)==800*480*4&&fclose(file)==0,26);
 printf("SS_ACTUAL_SOFTPIPE renderer=%s version=%s\n",glGetString(GL_RENDERER),glGetString(GL_VERSION));
 glDeleteProgram(program);glDeleteShader(vs);glDeleteShader(fs);OSMesaDestroyContext(other);OSMesaDestroyContext(context);free(second);free(pixels);getrusage(RUSAGE_SELF,&usage);
 printf("SS_MESA_REAL_SHADER_PIXELS_CONTEXTS_AND_ERRORS_PASS seconds=%.6f peak_rss_bytes=%ld\n",now()-start,usage.ru_maxrss);return 0;
}
