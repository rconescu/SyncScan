/* Actual display-handle state/lifetime, not a vendor object layout. */
#include "services.h"
#include <stddef.h>
extern int *__get_errno_ptr(void);
extern ptrdiff_t write(int,const void *,size_t);
int main(void){screen_context_t context,next;screen_display_t display,again,replacement;int size[2]={77,88};
 if(screen_create_context(&context,0)||screen_get_context_property_pv(context,SCREEN_PROPERTY_DISPLAYS,(void **)&display)||!display||screen_get_context_property_pv(context,SCREEN_PROPERTY_DISPLAYS,(void **)&again)||again!=display)return 1;
 if(screen_get_display_property_iv(display,SCREEN_PROPERTY_SIZE,size)||size[0]!=800||size[1]!=480)return 2;
 size[0]=77;size[1]=88;if(screen_get_display_property_iv(display,999,size)!=-1||*__get_errno_ptr()!=48||size[0]!=77||size[1]!=88)return 3;
 if(screen_get_display_property_iv(display,SCREEN_PROPERTY_SIZE,0)!=-1||*__get_errno_ptr()!=14||screen_get_display_property_iv((void *)context,SCREEN_PROPERTY_SIZE,size)!=-1||*__get_errno_ptr()!=22)return 4;
 if(screen_get_context_property_pv(context,999,(void **)&again)!=-1||*__get_errno_ptr()!=48||again!=display)return 5;
 if(screen_get_context_property_pv(context,SCREEN_PROPERTY_DISPLAYS,(void *)0x60000000)!=-1||*__get_errno_ptr()!=14)return 6;
 if(screen_destroy_context(context)||screen_get_display_property_iv(display,SCREEN_PROPERTY_SIZE,size)!=-1||*__get_errno_ptr()!=22||size[0]!=77||size[1]!=88)return 7;
 if(screen_create_context(&next,0)||screen_get_context_property_pv(next,SCREEN_PROPERTY_DISPLAYS,(void **)&replacement)||replacement==display||screen_get_display_property_iv(replacement,SCREEN_PROPERTY_SIZE,size)||size[0]!=800||size[1]!=480||screen_destroy_context(next))return 8;
 {const char marker[]="SS_ARM_ACTUAL_DISPLAY_HANDLES_GEOMETRY_GENERATION_REFUSALS_PASS\n";write(1,marker,sizeof(marker)-1);}return 0;
}
