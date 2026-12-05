/* Virtual device identity is actual model data, never a private APIM identifier. */
#include "services.h"
#include <stddef.h>
extern int *__get_errno_ptr(void),strcmp(const char *,const char *),puts(const char *);
extern void *memset(void *,int,size_t);
int main(void){screen_context_t context,next;screen_display_t display,replacement;char name[64],short_name[2]={77,88},again[64];int rotation=777;
 if(screen_create_context(&context,0)||screen_get_context_property_pv(context,SCREEN_PROPERTY_DISPLAYS,(void **)&display))return 1;
 memset(name,0x7b,sizeof(name));if(screen_get_display_property_cv(display,SCREEN_PROPERTY_ID_STRING,64,name)||strcmp(name,"syncscan-omap5-dispc-0")||name[sizeof("syncscan-omap5-dispc-0")]!=0x7b)return 2;
 if(screen_get_display_property_iv(display,SCREEN_PROPERTY_ROTATION,&rotation)||rotation!=0)return 3;
 if(screen_get_display_property_cv(display,SCREEN_PROPERTY_ID_STRING,2,short_name)!=-1||*__get_errno_ptr()!=34||short_name[0]!=77||short_name[1]!=88)return 4;
 if(screen_get_display_property_cv(display,SCREEN_PROPERTY_ID_STRING,0,name)!=-1||*__get_errno_ptr()!=22||screen_get_display_property_cv(display,999,64,name)!=-1||*__get_errno_ptr()!=48)return 5;
 if(screen_get_display_property_cv(display,SCREEN_PROPERTY_ID_STRING,64,(void *)0x60000000)!=-1||*__get_errno_ptr()!=14)return 6;
 if(screen_destroy_context(context)||screen_get_display_property_cv(display,SCREEN_PROPERTY_ID_STRING,64,name)!=-1||*__get_errno_ptr()!=22)return 7;
 if(screen_create_context(&next,0)||screen_get_context_property_pv(next,SCREEN_PROPERTY_DISPLAYS,(void **)&replacement)||display==replacement||screen_get_display_property_cv(replacement,SCREEN_PROPERTY_ID_STRING,64,again)||strcmp(again,name)||screen_destroy_context(next))return 8;
 puts("SS_ARM_VIRTUAL_DISPLAY_IDENTITY_ROTATION_BOUNDS_GENERATION_PASS");return 0;
}
