/* Exact documented legacy mode payload, real model fields and memory bounds. */
#include "services.h"
extern int *__get_errno_ptr(void),puts(const char *);
int main(void){screen_context_t context;screen_display_t display;unsigned payload[16],i;const unsigned expected[14]={800,480,60,0,5,3,1,0,0,0,0,0,0,0};
 for(i=0;i<16;i++)payload[i]=0xfedcba98u;
 if(screen_create_context(&context,0)||screen_get_context_property_pv(context,SCREEN_PROPERTY_DISPLAYS,(void **)&display)||screen_get_display_property_pv(display,SCREEN_PROPERTY_MODE,(void **)(payload+1)))return 1;
 for(i=0;i<14;i++)if(payload[1+i]!=expected[i])return 2;if(payload[0]!=0xfedcba98u||payload[15]!=0xfedcba98u)return 3;
 if(screen_get_display_property_pv(display,999,(void **)(payload+1))!=-1||*__get_errno_ptr()!=48||payload[1]!=800)return 4;
 if(screen_get_display_property_pv(display,SCREEN_PROPERTY_MODE,(void *)0x60000000)!=-1||*__get_errno_ptr()!=14||screen_get_display_property_pv(display,SCREEN_PROPERTY_MODE,(void *)((char *)payload+1))!=-1||*__get_errno_ptr()!=14)return 5;
 if(screen_destroy_context(context)||screen_get_display_property_pv(display,SCREEN_PROPERTY_MODE,(void **)(payload+1))!=-1||*__get_errno_ptr()!=22)return 6;
 puts("SS_ARM_ACTUAL_DISPLAY_MODE_LEGACY_LAYOUT_TIMING_BOUNDS_LIFETIME_PASS");return 0;
}
