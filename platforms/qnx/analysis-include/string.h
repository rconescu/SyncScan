/* Independently declared ISO C99 interface subset, not a QNX SDK.
 * Only for inert link analysis. No proprietary headers/implementations copied.
 * Types and varargs come from the verified GNU target compiler.
 */
#ifndef SYNCSCAN_INERT_LINK_ANALYSIS
#error This subset is not a deployable target sysroot
#endif
#ifndef SYNCSCAN_ANALYSIS_STRING_H
#define SYNCSCAN_ANALYSIS_STRING_H
#include <stddef.h>
void *memcpy(void *restrict, const void *restrict, size_t);
void *memset(void *, int, size_t);
int memcmp(const void *, const void *, size_t);
size_t strlen(const char *);
int strcmp(const char *, const char *);
int strncmp(const char *, const char *, size_t);
char *strcpy(char *restrict, const char *restrict);
#endif
