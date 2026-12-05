/* Actual compiler-generated shared-static guards across cooperative contexts.
 * No exceptions, RTTI or C++ thread_local destructor support is implied. */
extern "C" {
int printf(const char *,...);int atexit(void (*)(void));void _exit(int) __attribute__((noreturn));
int pthread_create(unsigned *,const void *,void *(*)(void *),void *);int pthread_join(unsigned,void **);int sched_yield(void);void pthread_exit(void *) __attribute__((noreturn));
void *__dso_handle=&__dso_handle;
}
static volatile unsigned constructors,destructors,ready;
struct Shared {unsigned value;Shared();~Shared();};
static Shared &shared(void){static Shared object;return object;}
Shared::Shared():value(0){constructors++;
#ifdef SS_CXX_THREAD_RECURSIVE
 shared();
#elif defined(SS_CXX_THREAD_ABANDONED)
 pthread_exit((void *)77);
#else
 sched_yield();value=73;sched_yield();ready=1;
#endif
}
Shared::~Shared(){destructors++;ready=0;}
static void *worker(void *argument){(void)argument;for(unsigned i=0;i<4;i++){if(shared().value!=73||!ready)return 0;sched_yield();}return &shared();}
static void final_check(void){if(constructors!=1||destructors!=1||ready)_exit(50);printf("SS_ARM_CXX_THREADS_ONE_SHARED_CONSTRUCTOR_AND_DESTRUCTOR_PASS\n");}
int main(void){unsigned threads[2];void *first,*second;if(atexit(final_check)||pthread_create(threads,0,worker,0)||pthread_create(threads+1,0,worker,0))return 1;
 if(pthread_join(threads[0],&first)||pthread_join(threads[1],&second)||!first||first!=second||constructors!=1||destructors||!ready)return 2;
 printf("SS_ARM_CXX_THREADS_SHARED_STATIC_CALLS_PASS\n");return 0;}
