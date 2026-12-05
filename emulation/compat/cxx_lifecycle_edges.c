/* Internal direct ABI edge tests, not ordinary application API usage. */
extern int printf(const char *,...);extern void _exit(int) __attribute__((noreturn));
extern int atexit(void (*)(void));extern int __cxa_atexit(void (*)(void *),void *,void *);extern void __cxa_finalize(void *);
extern void __cxa_guard_release(unsigned *);
static unsigned remaining,calls,token,events[8],count;
static void ordered(void *value){if(!remaining||*(unsigned *)value!=remaining-1)_exit(51);remaining--;calls++;}
static void reentrant(void *value){unsigned id=*(unsigned *)value;static unsigned third=3;
 if(count==8)_exit(52);events[count++]=id;
 if(id==2){if(__cxa_atexit(reentrant,&third,&token))_exit(53);__cxa_finalize(&token);}
}
static void c_callback(void){events[count++]=4;}
int main(void){
#ifdef SS_CXX_CAPACITY
 unsigned values[64],n;for(n=0;n<64;n++){values[n]=n;if(__cxa_atexit(ordered,values+n,&token))break;}
 if(!n||n==64||calls)return 1;remaining=n;__cxa_finalize(&token);__cxa_finalize(&token);
 if(remaining||calls!=n)return 2;remaining=1;values[0]=0;
 if(__cxa_atexit(ordered,values,&token))return 3;__cxa_finalize(&token);
 if(remaining||calls!=n+1)return 4;printf("SS_CXX_CAPACITY_REAL_CALLBACKS_REUSE_PASS\n");return 0;
#elif defined(SS_CXX_INVALID_GUARD)
 unsigned guard=0;__cxa_guard_release(&guard);return 5;
#else
 static unsigned first=1,second=2;if(__cxa_atexit(reentrant,&first,&token)||__cxa_atexit(reentrant,&second,&token))return 6;
 __cxa_finalize(&token);__cxa_finalize(&token);if(count!=3||events[0]!=2||events[1]!=3||events[2]!=1)return 7;
 if(atexit(c_callback))return 8;__cxa_finalize(0);__cxa_finalize(0);
 if(count!=4||events[3]!=4)return 9;printf("SS_CXX_REENTRANT_FINALIZE_ONCE_AND_C_ATEXIT_PASS\n");return 0;
#endif
}
