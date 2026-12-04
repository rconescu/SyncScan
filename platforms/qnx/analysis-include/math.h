/* Independently declared ISO C99 interface subset, not a QNX SDK.
 * Only for inert link analysis. No proprietary headers/implementations copied.
 * Types and varargs come from the verified GNU target compiler.
 */
#ifndef SYNCSCAN_INERT_LINK_ANALYSIS
#error This subset is not a deployable target sysroot
#endif
#ifndef SYNCSCAN_ANALYSIS_MATH_H
#define SYNCSCAN_ANALYSIS_MATH_H
#define isfinite(value) __builtin_isfinite(value)
#define fabs(value) __builtin_fabs(value)
#endif
