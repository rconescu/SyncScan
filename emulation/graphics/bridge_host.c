/* Own isolated UART-to-Mesa compatibility adapter. Original guest instructions
 * issue commands; all shader compilation and rendering use actual Mesa code.
 * No host path/network/device request, proprietary binary or fake GL result.
 */
#define GL_GLEXT_PROTOTYPES 1
#include <GL/osmesa.h>
#include <GL/gl.h>
#include <GL/glext.h>
#include <stdio.h>
#include <stdlib.h>
#include <stdint.h>
#include <string.h>
#include <unistd.h>
#include <errno.h>
#include <signal.h>
#include <sys/wait.h>
#include <time.h>
#include <fcntl.h>
#include <sys/mman.h>
#include <sys/stat.h>
#include <stdatomic.h>
#include "bridge_protocol.h"
#ifndef SS_QEMU_PATH
#error Reviewed owned QEMU identity must be supplied by build recipe
#endif
static volatile sig_atomic_t stopping,guest_pid;
static OSMesaContext context;
static unsigned char *framebuffer;
static unsigned sequence;
static void *graphics_ram;
static int map_graphics_ram(void){const char *path=getenv("SS_OWNED_GRAPHICS_RAM");struct stat before,opened;char actual[4096];int fd;if(!path)return 0;
 if(strncmp(path,"/private/tmp/ss-",16)||!strrchr(path,'/')||strcmp(strrchr(path,'/'),"/owned-graphics-ram.bin")||!realpath(path,actual)||strcmp(actual,path)||lstat(path,&before)||!S_ISREG(before.st_mode)||before.st_uid!=getuid()||before.st_nlink!=1||(before.st_mode&077)||before.st_size!=268435456)return -1;
 fd=open(path,O_RDWR|O_NOFOLLOW|O_CLOEXEC);if(fd<0)return -1;
 if(fstat(fd,&opened)||opened.st_dev!=before.st_dev||opened.st_ino!=before.st_ino){close(fd);return -1;}
 graphics_ram=mmap(NULL,SS_GL_RAM_BYTES,PROT_READ|PROT_WRITE,MAP_SHARED,fd,SS_GL_RAM_OFFSET);close(fd);if(graphics_ram==MAP_FAILED){graphics_ram=NULL;return -1;}
 fprintf(stderr,"SS_HOST_OWNED_GRAPHICS_RAM_MAPPED bytes=%u\n",SS_GL_RAM_BYTES);return 0;
}
static void terminate_guest(int signal_number){(void)signal_number;stopping=1;if(guest_pid>0)kill(guest_pid,SIGTERM);}
static int exact(int fd,void *data,unsigned size,int writing){unsigned char *p=data;while(size){ssize_t count=writing?write(fd,p,size):read(fd,p,size);if(count<0&&errno==EINTR&&!stopping)continue;if(count<=0)return -1;p+=count;size-=(unsigned)count;}return 0;}
/* Preserve complete short UART status lines when QEMU's independent debug
 * stderr reaches the same bounded evidence pipe. No trace is disabled. */
static unsigned char plain[512];static unsigned plain_size;
static int plain_flush(void){if(plain_size&&exact(STDOUT_FILENO,plain,plain_size,1))return -1;plain_size=0;return 0;}
static int plain_output(const unsigned char *data,unsigned bytes){for(unsigned i=0;i<bytes;i++){plain[plain_size++]=data[i];if((data[i]=='\n'||plain_size==sizeof(plain))&&plain_flush())return -1;}return 0;}
static int words(const unsigned char *request,unsigned size,unsigned count){(void)request;return size==count*4;}
static unsigned get(const unsigned char *p,unsigned index){unsigned n;memcpy(&n,p+index*4,4);return n;}
static void put(unsigned char *p,unsigned n){memcpy(p,&n,4);}
#ifdef SS_HAVE_EGL_ADAPTER
#include "egl_bridge_host.c"
#ifdef SS_HAVE_GLES_ADAPTER
#include "gles_bridge_host.c"
#endif
#endif
static int process(unsigned operation,const unsigned char *p,unsigned n,unsigned char *out,unsigned *size){
 GLint result;unsigned a,b;*size=0;
#ifdef SS_HAVE_EGL_ADAPTER
#ifdef SS_HAVE_GLES_ADAPTER
 if(operation>=512)return process_gles(operation,p,n,out,size);
#endif
 if(operation>=SS_EGL_DISPLAY)return process_egl(operation,p,n,out,size);
#endif
 if(operation!=SS_GL_INIT&&!OSMesaGetCurrentContext())return -1;
 switch(operation){
 case SS_GL_INIT:{const int attributes[]={OSMESA_FORMAT,OSMESA_RGBA,OSMESA_PROFILE,0x5353,OSMESA_CONTEXT_MAJOR_VERSION,2,OSMESA_CONTEXT_MINOR_VERSION,0,0};
  if(!words(p,n,2)||get(p,0)!=800||get(p,1)!=480||context||OSMesaGetCurrentContext())return -1;
  framebuffer=calloc(800*480,4);if(!framebuffer)return -1;
  context=OSMesaCreateContextAttribs(attributes,NULL);if(!context||!OSMesaMakeCurrent(context,framebuffer,GL_UNSIGNED_BYTE,800,480))return -1;if(!strstr((const char *)glGetString(GL_VERSION),"OpenGL ES"))return -1;OSMesaPixelStore(OSMESA_Y_UP,0);glViewport(0,0,800,480);
  fprintf(stderr,"SS_HOST_MESA_CONTEXT renderer=%s version=%s\n",glGetString(GL_RENDERER),glGetString(GL_VERSION));put(out,1);*size=4;return 0;}
 case SS_GL_SHADER:if(!words(p,n,1)||(get(p,0)!=GL_VERTEX_SHADER&&get(p,0)!=GL_FRAGMENT_SHADER))return -1;put(out,glCreateShader(get(p,0)));*size=4;return 0;
 case SS_GL_SOURCE:{const char *text;GLint length;if(n<8||get(p,1)>4096||get(p,1)!=n-8)return -1;text=(const char *)p+8;length=(GLint)get(p,1);glShaderSource(get(p,0),1,&text,&length);return 0;}
 case SS_GL_COMPILE:if(!words(p,n,1))return -1;glCompileShader(get(p,0));return 0;
 case SS_GL_SHADER_QUERY:if(!words(p,n,2)||(get(p,1)!=GL_COMPILE_STATUS&&get(p,1)!=GL_SHADER_TYPE))return -1;glGetShaderiv(get(p,0),get(p,1),&result);put(out,(unsigned)result);*size=4;return 0;
 case SS_GL_PROGRAM:if(n)return -1;put(out,glCreateProgram());*size=4;return 0;
 case SS_GL_ATTACH:if(!words(p,n,2))return -1;glAttachShader(get(p,0),get(p,1));return 0;
 case SS_GL_LINK:if(!words(p,n,1))return -1;glLinkProgram(get(p,0));return 0;
 case SS_GL_PROGRAM_QUERY:if(!words(p,n,2)||get(p,1)!=GL_LINK_STATUS)return -1;glGetProgramiv(get(p,0),get(p,1),&result);put(out,(unsigned)result);*size=4;return 0;
 case SS_GL_USE:if(!words(p,n,1))return -1;glUseProgram(get(p,0));return 0;
 case SS_GL_CLEAR_COLOR:{float color[4];if(n!=16)return -1;memcpy(color,p,16);glClearColor(color[0],color[1],color[2],color[3]);return 0;}
 case SS_GL_CLEAR_MASK:if(!words(p,n,1))return -1;glClear(get(p,0));return 0;
 case SS_GL_CLEAR:{float color[4];if(n!=sizeof(color)&&n!=sizeof(color)+4)return -1;memcpy(color,p,sizeof(color));glClearColor(color[0],color[1],color[2],color[3]);glClear(n==sizeof(color)?GL_COLOR_BUFFER_BIT:get(p,4));return 0;}
 case SS_GL_DRAW_ARRAY:{GLuint buffer;float color[4];if(n<28)return -1;a=get(p,0);b=get(p,1);if(a>15||b<3||b>1024||n!=28+b*8)return -1;memcpy(color,p+12,16);
  glUniform4fv((GLint)get(p,2),1,color);glGenBuffers(1,&buffer);glBindBuffer(GL_ARRAY_BUFFER,buffer);glBufferData(GL_ARRAY_BUFFER,b*8,p+28,GL_STREAM_DRAW);glVertexAttribPointer(a,2,GL_FLOAT,GL_FALSE,0,NULL);glEnableVertexAttribArray(a);glDrawArrays(GL_TRIANGLES,0,(GLsizei)b);glFinish();glDisableVertexAttribArray(a);glBindBuffer(GL_ARRAY_BUFFER,0);glDeleteBuffers(1,&buffer);return 0;}
 case SS_GL_LOCATION:{char name[257];if(n<12||get(p,1)>1||get(p,2)>256||get(p,2)!=n-12)return -1;a=get(p,2);memcpy(name,p+12,a);name[a]=0;
  result=get(p,1)?glGetUniformLocation(get(p,0),name):glGetAttribLocation(get(p,0),name);put(out,(unsigned)result);*size=4;return 0;}
 case SS_GL_ERROR:if(n)return -1;put(out,glGetError());*size=4;return 0;
 case SS_GL_ROW:{unsigned y,x=0,used=0;const unsigned char *row;if(!words(p,n,1)||(y=get(p,0))>=480||!framebuffer)return -1;glFinish();row=framebuffer+y*800*4;
  while(x<800){unsigned pixel=((unsigned)row[x*4]<<16)|((unsigned)row[x*4+1]<<8)|row[x*4+2],count=1;
   while(x+count<800&&row[(x+count)*4]==row[x*4]&&row[(x+count)*4+1]==row[x*4+1]&&row[(x+count)*4+2]==row[x*4+2])count++;
   put(out+used,count);put(out+used+4,pixel);used+=8;x+=count;}
  *size=used;return 0;}
 case SS_GL_DELETE_SHADER:if(!words(p,n,1))return -1;glDeleteShader(get(p,0));return 0;
 case SS_GL_DELETE_PROGRAM:if(!words(p,n,1))return -1;glDeleteProgram(get(p,0));return 0;
 case SS_GL_DESTROY:if(n||!context)return -1;OSMesaDestroyContext(context);context=NULL;free(framebuffer);framebuffer=NULL;fprintf(stderr,"SS_HOST_MESA_CONTEXT_DESTROYED\n");return 0;
 case SS_GL_ENABLE:if(!words(p,n,1))return -1;glEnable(get(p,0));return 0;
 case SS_GL_VERSION:{const char *version=(const char *)glGetString(GL_VERSION);if(n||!version||strlen(version)>255)return -1;*size=(unsigned)strlen(version)+1;memcpy(out,version,*size);return 0;}
 default:return -1;
 }
}
#ifdef SS_HAVE_EXECUTION_THREADS
#include "execution_threads.c"
#else
#define execution_dispatch process
#endif
int main(int argc,char **argv){
 int input[2],output[2],status=80,code=0;struct sigaction action={0};char **arguments;unsigned requests=0;pid_t pid;
 if(argc<2||argc>96||map_graphics_ram()||pipe(input)||pipe(output))return 64;
 arguments=calloc((unsigned)argc+1,sizeof(char *));if(!arguments)return 65;arguments[0]=(char *)SS_QEMU_PATH;for(int i=1;i<argc;i++)arguments[i]=argv[i];
 action.sa_handler=terminate_guest;sigemptyset(&action.sa_mask);sigaction(SIGTERM,&action,NULL);sigaction(SIGINT,&action,NULL);signal(SIGPIPE,SIG_IGN);
 pid=fork();if(pid<0)return 66;
 if(!pid){dup2(input[0],STDIN_FILENO);dup2(output[1],STDOUT_FILENO);close(input[0]);close(input[1]);close(output[0]);close(output[1]);execv(SS_QEMU_PATH,arguments);perror("Owned emulator exec failed");_exit(127);}
 guest_pid=pid;close(input[0]);close(output[1]);
 while(!stopping){unsigned char first[4],payload[SS_GL_MAX_PAYLOAD],result[SS_GL_MAX_PAYLOAD];struct ss_gl_message header;unsigned length=0;
  if(exact(output[0],first,1,0))break;
  if(first[0]!='S'){if(plain_output(first,1)){code=67;break;}continue;}
  /* Compare incrementally: ASCII PASS\n must not wait for a nonexistent
   * fourth byte after its first S. UART text and framed RPC share this pipe. */
  {const unsigned char magic[4]={'S','G','L','1'};int binary=1;
   for(unsigned held=1;held<4;held++){
    if(exact(output[0],first+held,1,0)){if(plain_output(first,held))code=67;goto stream_done;}
    if(first[held]!=magic[held]){if(plain_output(first,held+1))code=67;binary=0;break;}
   }
   if(code)break;if(!binary)continue;
  }
  if(plain_flush()){code=67;break;}
  header.magic=SS_GL_MAGIC;if(exact(output[0],((unsigned char *)&header)+4,sizeof(header)-4,0)){code=68;break;}
  if(header.bytes>SS_GL_MAX_PAYLOAD||header.sequence!=++sequence||++requests>20000||exact(output[0],payload,header.bytes,0)||ss_gl_checksum(payload,header.bytes)!=header.checksum){code=69;break;}
  memset(result,0,sizeof(result));
  if(execution_dispatch(header.operation,payload,header.bytes,result,&length)){fprintf(stderr,"SS_HOST_GL_UNSUPPORTED operation=%u bytes=%u\n",header.operation,header.bytes);code=70;break;}
  header.bytes=length;header.checksum=ss_gl_checksum(result,length);if(exact(input[1],&header,sizeof(header),1)||exact(input[1],result,length,1)){code=71;break;}
 }
stream_done:
 if(plain_flush()&&!code)code=67;
 close(input[1]);close(output[0]);if(code||stopping)kill(pid,SIGTERM);
 for(unsigned i=0;i<100;i++){if(waitpid(pid,&status,WNOHANG)==pid){guest_pid=0;break;}struct timespec t={0,10000000};nanosleep(&t,NULL);}
 if(guest_pid){kill(pid,SIGKILL);while(waitpid(pid,&status,0)<0&&errno==EINTR){}guest_pid=0;}
#ifdef SS_HAVE_EXECUTION_THREADS
 if(execution_cleanup()&&!code)code=74;
#endif
#ifdef SS_HAVE_EGL_ADAPTER
 if(cleanup_egl()&&!code)code=73;
#endif
 if(context)OSMesaDestroyContext(context);free(framebuffer);free(arguments);if(graphics_ram)munmap(graphics_ram,SS_GL_RAM_BYTES);
 fprintf(stderr,"SS_HOST_GL_BRIDGE_REAPED requests=%u code=%d\n",requests,code);
 return code?code:WIFEXITED(status)?WEXITSTATUS(status):stopping?0:72;
}
