#ifndef SS_COMPAT_STDIO_H
#define SS_COMPAT_STDIO_H
#include <stddef.h>
#include <stdarg.h>
typedef struct ss_compat_FILE FILE;
#define stderr ((FILE *)2)
int snprintf(char *,size_t,const char *,...);
int vsnprintf(char *,size_t,const char *,va_list);
int puts(const char *);
int printf(const char *,...);
FILE *fopen(const char *,const char *);
int fclose(FILE *);
int fprintf(FILE *,const char *,...);
#endif
