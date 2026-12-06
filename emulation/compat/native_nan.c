/* Independent IEEE754 quiet-NaN object for the actual observed binary64 read.
 * Available native export has16-byte storage; observed QtQml VLDR reads the
 * first8 bytes. The active union member is our compiler's standard quiet NaN.
 * No vendor initializer/header copied; other floating formats are unqualified.
 */
#if __DBL_MANT_DIG__ != 53 || __DBL_MAX_EXP__ != 1024
#error Native NaN subset requires IEEE754 binary64
#endif
static const union {double binary64;unsigned char storage[16];} ss_native_nan={.binary64=__builtin_nan("")};
typedef char ss_native_nan_size[(sizeof(ss_native_nan)==16)?1:-1];
