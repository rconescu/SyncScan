/* Independently authored renderer/client, no factory art or sample vehicle UI.
 * Tests actual guest buffers, clipping, visibility and underlay restoration. */
#include "services.h"
#include <stdint.h>
#include <unistd.h>
#define REQUIRE(x,c) do{if(!(x)){write(1,"SS_COMPOSITOR_STEP_FAILED\n",26);return c;}}while(0)
static int fill(screen_window_t w,uint32_t pixel,screen_buffer_t *buffer){void *p[2],*memory;int stride,size[2],x,y;
 if(screen_create_window_buffers(w,1)||screen_get_window_property_pv(w,SCREEN_PROPERTY_RENDER_BUFFERS,p))return 0;*buffer=p[0];
 if(screen_get_buffer_property_pv(*buffer,SCREEN_PROPERTY_POINTER,&memory)||screen_get_buffer_property_iv(*buffer,SCREEN_PROPERTY_STRIDE,&stride)||screen_get_window_property_iv(w,SCREEN_PROPERTY_SIZE,size))return 0;
 for(y=0;y<size[1];y++)for(x=0;x<size[0];x++)*(uint32_t *)((unsigned char *)memory+y*stride+x*4)=pixel;return 1;}
int main(void){screen_context_t context;screen_window_t back,front;screen_buffer_t a,b;int size[2]={120,80},position[2]={350,200},hidden=0,shown=1;volatile uint32_t *pixels=(volatile uint32_t *)0x83000000;
 REQUIRE(!screen_create_context(&context,0),10);REQUIRE(!screen_create_window(&back,context),11);REQUIRE(fill(back,0x00112233,&a),12);REQUIRE(!screen_post_window(back,a,0,0,0),13);
 REQUIRE(!screen_create_window(&front,context),14);REQUIRE(!screen_set_window_property_iv(front,SCREEN_PROPERTY_SIZE,size),15);REQUIRE(!screen_set_window_property_iv(front,SCREEN_PROPERTY_POSITION,position),16);
 REQUIRE(fill(front,0x00778899,&b),17);REQUIRE(!screen_post_window(front,b,0,0,0),18);
 REQUIRE(pixels[0]==0x00112233&&pixels[200*800+350]==0x00778899&&pixels[279*800+469]==0x00778899&&pixels[280*800+470]==0x00112233,19);
 REQUIRE(!screen_set_window_property_iv(front,SCREEN_PROPERTY_VISIBLE,&hidden),20);REQUIRE(pixels[200*800+350]==0x00112233,21);
 REQUIRE(!screen_set_window_property_iv(front,SCREEN_PROPERTY_VISIBLE,&shown),22);REQUIRE(pixels[200*800+350]==0x00778899,23);
 position[0]=-20;position[1]=-10;REQUIRE(!screen_set_window_property_iv(front,SCREEN_PROPERTY_POSITION,position),24);REQUIRE(pixels[0]==0x00778899&&pixels[69*800+99]==0x00778899&&pixels[70*800+100]==0x00112233,25);
 size[0]=0;REQUIRE(screen_set_window_property_iv(front,SCREEN_PROPERTY_SIZE,size)==-1,26);position[0]=10000;REQUIRE(screen_set_window_property_iv(front,SCREEN_PROPERTY_POSITION,position)==-1,27);
 REQUIRE(!screen_destroy_window(front),28);REQUIRE(pixels[0]==0x00112233,29);REQUIRE(!screen_destroy_window(back)&&!screen_destroy_context(context),30);
 write(1,"SS_SCREEN_ACTUAL_SOFTWARE_COMPOSITION_PASS\n",43);return 0;}
