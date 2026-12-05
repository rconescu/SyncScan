/* Internal heap accounting/refusal controls; not a production raw-memory API. */
#include <stddef.h>
extern void *malloc(size_t);extern void free(void *);extern int printf(const char *,...);extern int ss_compat_heap_statistics(unsigned *,unsigned);
int main(void){unsigned before[12],live[12],after[12],guarded[14];void *p;
 if(ss_compat_heap_statistics(before,12)||before[0]||before[3])return 1;
 p=malloc(123);if(!p)return 2;
#ifdef SS_HEAP_CORRUPT
 /* Deliberate corruption of the owned reference allocator's free flag. */
 ((unsigned *)p)[-5]=2;ss_compat_heap_statistics(after,12);return 3;
#else
 for(unsigned i=0;i<14;i++)guarded[i]=0x12345678;
 if(ss_compat_heap_statistics(NULL,12)!=-1||ss_compat_heap_statistics(guarded+1,11)!=-1)return 4;
 for(unsigned i=0;i<14;i++)if(guarded[i]!=0x12345678)return 5;
 if(ss_compat_heap_statistics(guarded+1,12)||guarded[0]!=0x12345678||guarded[13]!=0x12345678)return 6;
 for(unsigned i=0;i<12;i++)live[i]=guarded[i+1];if(live[0]<123||live[3]!=1||live[4]!=live[0]||live[1]>=before[1])return 7;
 for(unsigned i=5;i<12;i++)if(live[i])return 8;
 free(p);if(ss_compat_heap_statistics(after,12))return 9;for(unsigned i=0;i<12;i++)if(after[i]!=before[i])return 10;
 printf("SS_HEAP_ACTUAL_COUNTS_CAPACITY_CANARIES_COALESCE_PASS\n");return 0;
#endif
}
