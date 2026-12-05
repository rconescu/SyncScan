/* Existing independently implemented non-cryptographic PRNG, shared by
 * isolated libxml2 and Qt fallback seeding. Never security entropy. */
int rand_r(unsigned *seed){unsigned x;if(!seed||!ss_user_writable((u32)seed,4))fail("component PRNG seed pointer");x=*seed;x=x*1664525u+1013904223u;*seed=x;return (int)(x>>1);}
