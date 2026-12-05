/* Owned ARM C++ initialization, guard and destructor caller. No exceptions,
 * RTTI, C++ library or proprietary target headers; not Qt execution. */
extern "C" {
int printf(const char *,...);int atexit(void (*)(void));
void _exit(int) __attribute__((noreturn));
int __cxa_atexit(void (*)(void *),void *,void *);void __cxa_finalize(void *);
int __cxa_guard_acquire(unsigned *);void __cxa_guard_release(unsigned *);void __cxa_guard_abort(unsigned *);
void __cxa_pure_virtual(void);
void *__dso_handle=&__dso_handle;
}
static unsigned events[32],count;
static void event(unsigned n){if(count>=32)_exit(40);events[count++]=n;}
static void final_check(void){const unsigned expected[]={1,7,2,102,9,8,101};if(count!=7)_exit(41);for(unsigned i=0;i<7;i++)if(events[i]!=expected[i])_exit(42);printf("SS_ARM_CXX_CONSTRUCT_GUARD_DSO_FINALIZE_AND_EXIT_ORDER_PASS\n");}
struct Verify {Verify(){if(atexit(final_check))_exit(43);}};
static Verify verifier;
struct Object {unsigned id;Object(unsigned n):id(n){event(n);}~Object(){event(id+100);}};
static Object global(1);
static Object &local(void){static Object value(2);return value;}
static void c_callback(void){event(9);}
static void cpp_callback(void *p){event(*(unsigned *)p);}
int main(void){
#ifdef SS_CXX_RECURSIVE
 unsigned guard=0;__cxa_guard_acquire(&guard);__cxa_guard_acquire(&guard);return 50;
#elif defined(SS_CXX_PURE_VIRTUAL)
 __cxa_pure_virtual();return 51;
#else
 static unsigned a=7,b=8,dso_a,dso_b;
 if(__cxa_atexit(cpp_callback,&a,&dso_a)||__cxa_atexit(cpp_callback,&b,&dso_b))return 1;
 __cxa_finalize(&dso_a);__cxa_finalize(&dso_a);
 if(count!=2||events[0]!=1||events[1]!=7||atexit(c_callback))return 2;
 if(local().id!=2||local().id!=2||count!=3)return 3;
 struct {unsigned before,guard,after;} value={0x12345678,0,0x87654321};
 if(__cxa_guard_acquire(&value.guard)!=1)return 4;__cxa_guard_abort(&value.guard);
 if(__cxa_guard_acquire(&value.guard)!=1)return 5;__cxa_guard_release(&value.guard);
 if(__cxa_guard_acquire(&value.guard)!=0||value.before!=0x12345678||value.after!=0x87654321)return 6;
 return 0;
#endif
}
