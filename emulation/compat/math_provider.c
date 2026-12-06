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
/* Public C FLT_ROUNDS values from QNX's published float.h documentation and
 * ARM AArch32 FPSCR RMode[23:22]. Read the actual per-context hardware state;
 * never assume round-to-nearest or modify cumulative exception/control bits. */
static int ss_native_fltrounds(void){unsigned state;static const unsigned char modes[4]={1,2,3,0};__asm__ volatile("vmrs %0,fpscr":"=r"(state));return modes[(state>>22)&3];}
static void ss_native_rounding_probe(void){unsigned original,mode,readback;static const unsigned char codes[4]={1,2,3,0};
 __asm__ volatile("vmrs %0,fpscr":"=r"(original));
 for(mode=0;mode<4;mode++){unsigned requested=(original&~(3u<<22))|(mode<<22);double one=1,half=0x1p-53,result;uint64_t bits;
  __asm__ volatile("vmsr fpscr,%0"::"r"(requested):"memory");
  if(ss_native_fltrounds()!=codes[mode])fail("Native rounding mode mapping");
  __asm__ volatile("vmrs %0,fpscr":"=r"(readback));if(readback!=requested)fail("Rounding query changed FPSCR");
  __asm__ volatile("vldr d0,%1;vldr d1,%2;vadd.f64 d2,d0,d1;vstr d2,%0":"=m"(result):"m"(one),"m"(half):"d0","d1","d2","memory");
  memcpy(&bits,&result,8);if(bits!=0x3ff0000000000000ULL+(mode==1))fail("Actual ARM positive directed rounding");
  one=-1;half=-0x1p-53;
  __asm__ volatile("vldr d0,%1;vldr d1,%2;vadd.f64 d2,d0,d1;vstr d2,%0":"=m"(result):"m"(one),"m"(half):"d0","d1","d2","memory");
  memcpy(&bits,&result,8);if(bits!=0xbff0000000000000ULL+(mode==2))fail("Actual ARM negative directed rounding");
 }
 __asm__ volatile("vmsr fpscr,%0"::"r"(original):"memory");if(ss_native_fltrounds()!=codes[(original>>22)&3])fail("Original ARM rounding restoration");
 text("SS_NATIVE_FOUR_ROUNDING_MODES_REAL_VFP_VALUES_PRESERVATION_PASS\n");
}
