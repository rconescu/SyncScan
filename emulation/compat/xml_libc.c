/* Narrow independently implemented services required by retained libxml2.
 * Empty reference environment is explicit, never the Mac environment. No
 * fabricated wall clock: dictionary seeding sees actual time(NULL) failure.
 * rand_r is a real reproducible non-cryptographic PRNG, not security entropy. */
long time(void *out){if(out)fail("unqualified component time storage ABI");*__get_errno_ptr()=89;text("SS_COMPONENT_WALL_CLOCK_UNAVAILABLE\n");return -1;}
int rand_r(unsigned *seed){unsigned x;if(!seed||!ss_user_writable((u32)seed,4))fail("component PRNG seed pointer");x=*seed;x=x*1664525u+1013904223u;*seed=x;return (int)(x>>1);}
/* Retained xmlNewCharEncodingHandler actually loads a pointer then indexes
 * signed characters at two-byte stride. Independent C-locale upper mapping;
 * no vendor table copied and no unsupported locale advertised. */
static unsigned short ss_upper_values[384];
static const unsigned short *ss_component_upper=ss_upper_values+128;
static void ss_xml_libc_initialize(void){int i;for(i=-128;i<256;i++){unsigned value=i<0?(unsigned)(i+256):(unsigned)i;if(value>='a'&&value<='z')value-=32;ss_upper_values[i+128]=i==-1?0xffffu:(unsigned short)value;}}
