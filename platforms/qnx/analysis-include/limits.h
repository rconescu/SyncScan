/* Independently declared ISO C99 interface subset, not a QNX SDK.
 * Only for inert link analysis. No proprietary headers/implementations copied.
 * Types and varargs come from the verified GNU target compiler.
 */
#ifndef SYNCSCAN_INERT_LINK_ANALYSIS
#error This subset is not a deployable target sysroot
#endif
#ifndef SYNCSCAN_ANALYSIS_LIMITS_H
#define SYNCSCAN_ANALYSIS_LIMITS_H
#define CHAR_BIT __CHAR_BIT__
#define INT_MAX __INT_MAX__
#define INT_MIN (-INT_MAX - 1)
#define UINT_MAX (2U * __INT_MAX__ + 1U)
#endif
