/* Independently declared ISO C99 interface subset, not a QNX SDK.
 * Only for inert link analysis. No proprietary headers/implementations copied.
 * Types and varargs come from the verified GNU target compiler.
 */
#ifndef SYNCSCAN_INERT_LINK_ANALYSIS
#error This subset is not a deployable target sysroot
#endif
#ifndef SYNCSCAN_ANALYSIS_STDLIB_H
#define SYNCSCAN_ANALYSIS_STDLIB_H
#include <stddef.h>
void *calloc(size_t, size_t);
void free(void *);
#endif
