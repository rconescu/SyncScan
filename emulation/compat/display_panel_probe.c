/* Reference panel definition, not measured physical Owner hardware. */
#include "services.h"
extern int *__get_errno_ptr(void),puts(const char *);
int main(void){screen_context_t context;screen_display_t display;int millimeters[2]={0,0},pixels[2];
 if(screen_create_context(&context,0)||screen_get_context_property_pv(context,SCREEN_PROPERTY_DISPLAYS,(void **)&display)||screen_get_display_property_iv(display,SCREEN_PROPERTY_PHYSICAL_SIZE,millimeters)||millimeters[0]!=174||millimeters[1]!=104)return 1;
 if(screen_get_display_property_iv(display,SCREEN_PROPERTY_SIZE,pixels)||pixels[0]!=800||pixels[1]!=480)return 2;
 if(millimeters[0]*millimeters[0]+millimeters[1]*millimeters[1]<40000||millimeters[0]*millimeters[0]+millimeters[1]*millimeters[1]>42436)return 3;
 if(screen_get_display_property_iv(display,SCREEN_PROPERTY_PHYSICAL_SIZE,(void *)0x60000000)!=-1||*__get_errno_ptr()!=14)return 4;
 if(screen_destroy_context(context)||screen_get_display_property_iv(display,SCREEN_PROPERTY_PHYSICAL_SIZE,millimeters)!=-1||*__get_errno_ptr()!=22)return 5;
 puts("SS_ARM_DEFINED_REFERENCE_PANEL_PHYSICAL_SIZE_BOUNDS_LIFETIME_PASS");return 0;
}
