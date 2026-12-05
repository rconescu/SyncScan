extern unsigned long long __gnu_uldivmod_helper(unsigned long long,unsigned long long,unsigned long long *);
extern int puts(const char *);
int main(void){static const unsigned long long vectors[][4]={{0,1,0,0},{1,3,0,1},{17,3,5,2},{0xffffffffffffffffULL,2,0x7fffffffffffffffULL,1},{0xffffffffffffffffULL,0xffffffffULL,0x100000001ULL,0},{0x8000000000000000ULL,0x100000000ULL,0x80000000ULL,0}};unsigned i;unsigned long long q,r;
 for(i=0;i<sizeof(vectors)/sizeof(vectors[0]);i++){q=__gnu_uldivmod_helper(vectors[i][0],vectors[i][1],&r);if(q!=vectors[i][2]||r!=vectors[i][3])return 1;}
 puts("SS_ARM_REAL_GNU_UNSIGNED_64BIT_DIVMOD_HELPER_QUOTIENT_REMAINDER_PASS");return 0;
}
