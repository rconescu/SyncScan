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
/* Narrow observed Dinkum-family float/selector ABI. Reuse real free sinf/cosf;
 * no vendor implementation, approximated return or complete xmath ABI claim. */
static float ss_native_fsin(float value,unsigned selector){
 float (*calculate)(float,int *);int error=0;float result;
 if(selector>1){printf("SS_NATIVE_FSIN_UNSUPPORTED_SELECTOR:%u\n",selector);fail("Native float trig selector");}
 calculate=(void *)module_symbol(selector?"ss_free_cosf":"ss_free_sinf");if(!calculate)fail("Actual free float trig provider absent");
 result=calculate(value,&error);if(error){if(error!=33&&error!=34)fail("Unqualified float trig error mapping");*__get_errno_ptr()=error;}return result;
}
static void ss_native_trig_probe(void){float sine,cosine;unsigned bits;
 *__get_errno_ptr()=17;sine=ss_native_fsin(0,0);cosine=ss_native_fsin(0,1);if(sine!=0||cosine!=1||*__get_errno_ptr()!=17)fail("Native float trig origin/errno");
 sine=ss_native_fsin(-0.0f,0);memcpy(&bits,&sine,4);if(bits!=0x80000000u)fail("Native float sine negative zero");
 sine=ss_native_fsin(0.6435011087932844f,0);cosine=ss_native_fsin(0.6435011087932844f,1);
 if(sine<0.599999f||sine>0.600001f||cosine<0.799999f||cosine>0.800001f)fail("Native float sine cosine known angle");
 {const float angles[]={-10.0f,-1.0f,0.5f,1.0f,10.0f,1e10f};unsigned i;for(i=0;i<6;i++){float norm;sine=ss_native_fsin(angles[i],0);cosine=ss_native_fsin(angles[i],1);norm=sine*sine+cosine*cosine;if(norm<0.999998f||norm>1.000002f)fail("Actual float trig unit-circle values");}}
 sine=ss_native_fsin(__builtin_nanf(""),0);if(sine==sine)fail("Actual float sine NaN");
 *__get_errno_ptr()=0;sine=ss_native_fsin(__builtin_inff(),0);if(sine==sine||*__get_errno_ptr()!=33)fail("Actual float sine infinity/domain");
 text("SS_ACTUAL_FREE_FLOAT_TRIG_VALUES_SPECIALS_ERRNO_PASS\n");
}
