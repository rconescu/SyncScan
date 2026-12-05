/* Own actual ARM shader client; no Ford assets, runtime or copied screens. */
#include "graphics_api.h"
#include <stdint.h>
#include <string.h>
extern __PTRDIFF_TYPE__ write(int,const void *,__SIZE_TYPE__);
#define REQUIRE(x,n) do{if(!(x))return n;}while(0)
#define SAY(s) (void)write(1,s,sizeof(s)-1)
static unsigned result_size;
static int command(unsigned op,const void *in,unsigned count,void *out,unsigned capacity){return ss_gl_call(op,in,count,out,capacity,&result_size)==0;}
static unsigned scalar(unsigned op,unsigned *in,unsigned count){unsigned out=0;if(!command(op,in,count*4,&out,4)||result_size!=4)return 0xffffffffu;return out;}
static unsigned shader(unsigned kind,const char *text){unsigned id,p[1026],value[2];id=scalar(SS_GL_SHADER,&kind,1);if(!id||id==0xffffffffu)return 0;p[0]=id;p[1]=(unsigned)strlen(text);if(p[1]>4096)return 0;memcpy(p+2,text,p[1]);if(!command(SS_GL_SOURCE,p,8+p[1],0,0)||!command(SS_GL_COMPILE,&id,4,0,0))return 0;value[0]=id;value[1]=0x8b81;if(scalar(SS_GL_SHADER_QUERY,value,2)!=1)return 0;return id;}
/* Names have explicit byte lengths; do not send rounded uninitialized padding. */
static int named(unsigned program,unsigned uniform,const char *name){unsigned p[67],out;p[0]=program;p[1]=uniform;p[2]=(unsigned)strlen(name);memcpy(p+3,name,p[2]);if(!command(SS_GL_LOCATION,p,12+p[2],&out,4)||result_size!=4)return -1;return (int)out;}
static int draw(int attribute,int colour,int green,screen_window_t window){
 unsigned char packet[52];unsigned a=(unsigned)attribute,count=3,c=(unsigned)colour;float value[4]={green?0:1,green?1:0,0,1},vertices[6]={-.8f,-.8f,.8f,-.8f,0,.8f},background[4]={0,0,1,1};
 memcpy(packet,&a,4);memcpy(packet+4,&count,4);memcpy(packet+8,&c,4);memcpy(packet+12,value,16);memcpy(packet+28,vertices,24);
 return command(SS_GL_CLEAR,background,sizeof(background),0,0)&&command(SS_GL_DRAW_ARRAY,packet,sizeof(packet),0,0)&&scalar(SS_GL_ERROR,0,0)==0&&ss_gl_present(window)==0;
}
int main(void){screen_context_t context;screen_window_t window;screen_event_t event;unsigned size[2]={800,480},p[2],vs,fs,program,position=0;int a,c,pressed=0;unsigned long long end;
 REQUIRE(!screen_create_context(&context,0)&&!screen_create_window(&window,context)&&!screen_create_window_buffers(window,1)&&!screen_create_event(&event),10);
 REQUIRE(scalar(SS_GL_INIT,size,2)==1,11);
#ifdef SS_GL_REFUSAL
 command(65535,0,0,0,0);return 99; /* Host must stop, never acknowledge success. */
#endif
 vs=shader(0x8b31,"#version 100\nattribute vec2 position;void main(){gl_Position=vec4(position,0.0,1.0);}");fs=shader(0x8b30,"#version 100\nprecision mediump float;uniform vec4 colour;void main(){gl_FragColor=colour;}");REQUIRE(vs&&fs,12);
 program=scalar(SS_GL_PROGRAM,0,0);REQUIRE(program&&program!=0xffffffffu,13);p[0]=program;p[1]=vs;REQUIRE(command(SS_GL_ATTACH,p,8,0,0),14);p[1]=fs;REQUIRE(command(SS_GL_ATTACH,p,8,0,0)&&command(SS_GL_LINK,&program,4,0,0),15);p[1]=0x8b82;REQUIRE(scalar(SS_GL_PROGRAM_QUERY,p,2)==1&&command(SS_GL_USE,&program,4,0,0),16);
 a=named(program,0,"position");c=named(program,1,"colour");REQUIRE(a>=0&&c>=0&&draw(a,c,0,window),17);SAY("SS_GUEST_MESA_ACTUAL_SHADER_PIXELS\n");
 end=ss_compat_milliseconds()+10000;
 while(ss_compat_milliseconds()<end){int type,point[2],buttons;REQUIRE(!screen_get_event(context,event,0)&&!screen_get_event_property_iv(event,SCREEN_PROPERTY_TYPE,&type),18);
  if(type==SCREEN_EVENT_POINTER){REQUIRE(!screen_get_event_property_iv(event,SCREEN_PROPERTY_POSITION,point)&&!screen_get_event_property_iv(event,SCREEN_PROPERTY_BUTTONS,&buttons),19);
   if(point[0]>=398&&point[0]<=402&&point[1]>=238&&point[1]<=242){if(buttons&1)pressed=1;else if(pressed){position=1;break;}}}delay(1);}
 REQUIRE(position&&draw(a,c,1,window),20);SAY("SS_GUEST_MESA_ACTUAL_TOUCH_REPAINT\n");delay(500);
 REQUIRE(command(SS_GL_DELETE_PROGRAM,&program,4,0,0)&&command(SS_GL_DELETE_SHADER,&vs,4,0,0)&&command(SS_GL_DELETE_SHADER,&fs,4,0,0)&&command(SS_GL_DESTROY,0,0,0,0),21);
 REQUIRE(!screen_destroy_event(event)&&!screen_destroy_window(window)&&!screen_destroy_context(context),22);SAY("SS_GUEST_MESA_LIFECYCLE_PASS\n");return 0;
}
