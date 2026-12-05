#include "services.h"
extern int puts(const char *),strcmp(const char *,const char *);
int main(void){screen_context_t context;screen_window_t a,b,stale;char out[70],large[65];unsigned i;
 if(screen_create_context(&context,0)||screen_create_window(&a,context)||screen_create_window(&b,context))return 1;
 if(screen_get_window_property_cv(a,SCREEN_PROPERTY_GROUP,64,out)!=-1||*__get_errno_ptr()!=2||screen_create_window_group(a,0)!=-1||*__get_errno_ptr()!=48)return 2;
 if(screen_create_window_group(a,"own-group")||screen_get_window_property_cv(a,SCREEN_PROPERTY_GROUP,64,out)||strcmp(out,"own-group"))return 3;
 if(screen_create_window_group(a,"second")!=-1||*__get_errno_ptr()!=17||screen_create_window_group(b,"own-group")!=-1||*__get_errno_ptr()!=17||screen_get_window_property_cv(a,SCREEN_PROPERTY_GROUP,4,out)!=-1||*__get_errno_ptr()!=34)return 4;
 if(screen_create_window_group(b,(void *)0x60000000)!=-1||*__get_errno_ptr()!=14||screen_get_window_property_cv(a,SCREEN_PROPERTY_GROUP,64,(void *)0x60000000)!=-1||*__get_errno_ptr()!=14||screen_get_window_property_cv(a,999,64,out)!=-1||*__get_errno_ptr()!=48)return 5;
 for(i=0;i<64;i++)large[i]='x';large[64]=0;if(screen_create_window_group(b,large)!=-1||*__get_errno_ptr()!=7)return 6;
 stale=a;if(screen_destroy_window(a)||screen_create_window_group(stale,"stale")!=-1||*__get_errno_ptr()!=22||screen_create_window_group(b,"own-group"))return 7;
 if(screen_create_window(&a,context)||screen_create_window_group(a,"new-generation")||screen_get_window_property_cv(a,SCREEN_PROPERTY_GROUP,64,out)||strcmp(out,"new-generation"))return 8;
 if(screen_destroy_window(a)||screen_destroy_window(b)||screen_destroy_context(context))return 9;
 puts("SS_ARM_NAMED_WINDOW_GROUP_REAL_RESERVATION_UNIQUENESS_LIFETIME_BOUNDS_PASS");return 0;
}
