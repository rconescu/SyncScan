/* Exact scalar C ABI adapter to the actual free newlib math implementation. */
static void ss_native_math_error(int error){if(!error)return;if(error!=33&&error!=34)fail("unqualified free math error mapping");*__get_errno_ptr()=error;}
static double ss_native_floor(double value){int error=0;double result;uintptr_t entry=module_symbol("ss_free_floor");double (*convert)(double,int *)=(void *)entry;if(!entry)fail("reviewed free floor provider absent");result=convert(value,&error);ss_native_math_error(error);return result;}
static double ss_native_fmod(double left,double right){int error=0;double result;uintptr_t entry=module_symbol("ss_free_fmod");double (*convert)(double,double,int *)=(void *)entry;if(!entry)fail("reviewed free fmod provider absent");result=convert(left,right,&error);ss_native_math_error(error);return result;}
static double ss_native_fabs(double value){int error=0;double result;uintptr_t entry=module_symbol("ss_free_fabs");double (*convert)(double,int *)=(void *)entry;if(!entry)fail("reviewed free fabs provider absent");result=convert(value,&error);ss_native_math_error(error);return result;}
/* Independently implemented binary64 classification. Public Dinkum-family
 * codes/signature are documented in Microsoft's floating-point primitives
 * reference and published __msvc_math.hpp. No MS/QNX implementation is copied.
 * Actual original Qt calls remain the target-specific acceptance evidence.
 */
static short ss_native_dtest(const double *value){uint64_t bits,fraction;unsigned exponent;
 if(!value||!ss_user_readable((u32)value,8))fail("native double classification pointer");
 memcpy(&bits,value,8);exponent=(unsigned)((bits>>52)&0x7ffu);fraction=bits&(((uint64_t)1<<52)-1);
 if(exponent==0x7ff)return fraction?2:1;
 if(!exponent)return fraction?-2:0;
 return -1;
}
/* Public legacy sign interface takes binary64 by value; only zero/nonzero is
 * promised. A sign-word mask preserves the documented negative-zero behavior. */
static int ss_native_dsign(double value){uint64_t bits;memcpy(&bits,&value,8);return (int)((bits>>48)&0x8000u);}
