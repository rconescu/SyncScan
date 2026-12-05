/* Independent caller: target error numbers are part of the binary interface.
 * No original libc execution and no privileged Screen operation is accepted. */
#include "services.h"
extern int printf(const char *,...);
int main(void){screen_context_t context=(void *)1;screen_event_t event;
 if(screen_create_context(&context,1)!=-1||context)return 30;
 printf("SS_COMPAT_UNSUPPORTED_ERRNO=%d\n",*__get_errno_ptr());
 if(*__get_errno_ptr()!=48)return 31;
 if(screen_create_context(&context,0)||screen_create_event(&event))return 32;
 if(screen_get_event(context,event,1)!=-1||*__get_errno_ptr()!=48)return 33;
 if(screen_destroy_event(event)||screen_destroy_context(context))return 34;
 return 0;
}
