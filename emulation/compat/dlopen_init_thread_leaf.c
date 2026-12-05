/* Own DSO, not a factory library. */
int printf(const char *,...);int sched_yield(void);void pthread_exit(void *) __attribute__((noreturn));
static unsigned count;static int value;
static void start(void) __attribute__((constructor));static void stop(void) __attribute__((destructor));
static void start(void){count++;printf("THREAD_LEAF_INIT_BEGIN\n");
#ifdef SS_DL_INIT_ABANDON
 pthread_exit((void *)73);
#endif
 sched_yield();value=9;printf("THREAD_LEAF_INIT_COMPLETE\n");}
static void stop(void){printf("THREAD_LEAF_FINI\n");}
int ss_leaf_get(void){return count==1?value:-1;}
