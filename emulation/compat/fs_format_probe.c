/* Separate explicit formatter for OWN blank disposable virtual media only. */
#include <unistd.h>
#include <errno.h>
extern int ss_fs_format_owned(void);
int main(void){
 int result=ss_fs_format_owned();
 if(!result){const char s[]="SS_FS_EXPLICIT_FORMAT_PASS\n";write(1,s,sizeof(s)-1);return 0;}
 if(errno==EACCES){const char s[]="SS_FS_FORMAT_REFUSAL_PASS\n";write(1,s,sizeof(s)-1);return 21;}
 return 22;
}
