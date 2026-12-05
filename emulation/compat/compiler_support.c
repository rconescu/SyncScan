/* Independent arithmetic helpers for the existing freestanding GNU compiler.
 * No vendor runtime. These are real arithmetic operations, not import stubs. */
typedef __UINT64_TYPE__ u64;
unsigned __umodsi3(unsigned n,unsigned d){
 unsigned r=0,i;if(!d)__builtin_trap();
 for(i=32;i;i--){unsigned carry=r>>31;r=(r<<1)|((n>>(i-1))&1);if(carry||r>=d)r-=d;}return r;
}
u64 __umoddi3(u64 n,u64 d){
 u64 r=0;unsigned i;if(!d)__builtin_trap();
 for(i=64;i;i--){unsigned carry=(unsigned)(r>>63);r=(r<<1)|((n>>(i-1))&1);if(carry||r>=d)r-=d;}return r;
}
double __floatundidf(u64 n){return (double)(unsigned)(n>>32)*4294967296.0+(double)(unsigned)n;}
