/* ISO C last-character search, including the terminating NUL. No vendor code. */
static char *ss_component_strrchr(const char *s,int c){const char *last=0;unsigned char target=(unsigned char)c;do{if((unsigned char)*s==target)last=s;}while(*s++);return (char *)last;}
/* Independent messages for the actually supported reference errno subset.
 * Unknown values stay explicitly unknown; no success code is synthesized. */
static char *ss_component_strerror(int error){switch(error){case 0:return "No error";case 1:return "Operation not permitted";case 2:return "No such file or directory";case 9:return "Bad file descriptor";case 12:return "Out of memory";case 14:return "Bad address";case 22:return "Invalid argument";case 34:return "Result out of range";case 48:return "Operation not supported";case 89:return "Function not implemented";default:return "Unknown error";}}
/* ISO C fixed-count copy: copy through NUL then pad, without adding an extra
 * byte when the source consumes the entire count. Overlap is not supported. */
static char *ss_component_strncpy(char *destination,const char *source,size_t count){char *result=destination;while(count&&*source){*destination++=*source++;count--;}while(count--)*destination++=0;return result;}
/* ISO C byte substring search, including the required empty-needle result. */
static char *ss_component_strstr(const char *haystack,const char *needle){const char *start=haystack;if(!*needle)return (char *)haystack;for(;*start;start++){const char *a=start,*b=needle;while(*a&&*b&&*a==*b){a++;b++;}if(!*b)return (char *)start;}return 0;}
