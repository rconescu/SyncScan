/* Independently declared ISO C99 interface subset, not a QNX SDK.
 * Only for inert link analysis. No proprietary headers/implementations copied.
 * Types and varargs come from the verified GNU target compiler.
 */
#ifndef SYNCSCAN_INERT_LINK_ANALYSIS
#error This subset is not a deployable target sysroot
#endif
#ifndef SYNCSCAN_ANALYSIS_STDIO_H
#define SYNCSCAN_ANALYSIS_STDIO_H
#include <stddef.h>
#include <stdarg.h>
int snprintf(char *restrict, size_t, const char *restrict, ...);
int vsnprintf(char *restrict, size_t, const char *restrict, va_list);
#endif
