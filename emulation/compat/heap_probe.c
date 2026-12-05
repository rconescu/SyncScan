/* Own allocator workload from the actual SDL repaint bottleneck. */
#include <stdint.h>
#include <stddef.h>
extern void *malloc(size_t);extern void *calloc(size_t,size_t);extern void *realloc(void *,size_t);extern void free(void *);extern int printf(const char *,...);extern uint64_t ss_compat_milliseconds(void);
static void *objects[8192];
int main(void){uint64_t start=ss_compat_milliseconds();unsigned i;unsigned char *p,*q;
#ifdef SS_HEAP_DOUBLE_FREE
 p=malloc(32);if(!p)return 1;free(p);free(p);return 2;
#elif defined(SS_HEAP_INTERIOR_FREE)
 p=malloc(64);if(!p)return 1;free(p+8);return 2;
#elif defined(SS_HEAP_FOREIGN_FREE)
 free((void *)0xdeadbeef);return 2;
#else
 for(i=0;i<8192;i++){objects[i]=calloc(1,32+(i%4)*8);if(!objects[i]||((uintptr_t)objects[i]&7))return 3;for(unsigned j=0;j<32;j++)if(((unsigned char *)objects[i])[j])return 4;((unsigned char *)objects[i])[0]=(unsigned char)i;}
 for(i=0;i<8192;i+=2){free(objects[i]);objects[i]=0;}
 for(i=0;i<8192;i+=2){objects[i]=malloc(32);if(!objects[i])return 5;}
 for(i=0;i<8192;i++)free(objects[8191-i]);
 p=calloc(1,8387000);if(!p||calloc((size_t)-1,2)||malloc(16384))return 6;p[0]=17;p[8386999]=23;
 q=realloc(p,(size_t)-1);if(q||p[0]!=17||p[8386999]!=23)return 7;free(p);
 p=malloc(512);if(!p)return 8;for(i=0;i<512;i++)p[i]=(unsigned char)i;q=realloc(p,1024);if(!q)return 9;for(i=0;i<512;i++)if(q[i]!=(unsigned char)i)return 10;free(q);
 printf("SS_HEAP_WORKLOAD_PASS milliseconds=%llu\n",(unsigned long long)(ss_compat_milliseconds()-start));return 0;
#endif
}
