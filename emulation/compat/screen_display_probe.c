/* Actual virtual display existence/lifetime; no hardcoded factory screen. */
#include "services.h"
#include <stddef.h>
extern int *__get_errno_ptr(void);
extern ptrdiff_t write(int,const void *,size_t);
int main(void){screen_context_t first,second;int count=777;
 if(screen_create_context(&first,0)||screen_get_context_property_iv(first,SCREEN_PROPERTY_DISPLAY_COUNT,&count)||count!=1)return 1;
 count=777;if(screen_get_context_property_iv(first,999,&count)!=-1||*__get_errno_ptr()!=48||count!=777)return 2;
 if(screen_get_context_property_iv(first,SCREEN_PROPERTY_DISPLAY_COUNT,0)!=-1||*__get_errno_ptr()!=14)return 3;
 if(screen_get_context_property_iv(first,SCREEN_PROPERTY_DISPLAY_COUNT,(void *)0x60000000)!=-1||*__get_errno_ptr()!=14)return 4;
 if(screen_destroy_context(first))return 5;
 if(screen_get_context_property_iv(first,SCREEN_PROPERTY_DISPLAY_COUNT,&count)!=-1||*__get_errno_ptr()!=22||count!=777)return 6;
 if(screen_create_context(&second,0)||second==first||screen_get_context_property_iv(second,SCREEN_PROPERTY_DISPLAY_COUNT,&count)||count!=1||screen_destroy_context(second))return 7;
 {const char marker[]="SS_ARM_ACTUAL_DISPLAY_COUNT_CONTEXT_LIFETIME_POINTER_REFUSAL_PASS\n";write(1,marker,sizeof(marker)-1);}return 0;
}
