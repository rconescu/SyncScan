/* Private free-newlib formatter. Only compiler C values and va_list cross this
 * owned boundary; no native or newlib FILE object/layout crosses it. */
#include <stdio.h>
#include <stdarg.h>
#include <errno.h>
int ss_free_console_format(char *out,unsigned capacity,const char *format,va_list args,int *error){
 int result;errno=0;result=vsnprintf(out,capacity,format,args);*error=errno;return result;
}
