/* Own DSO whose constructor re-enters lookup of its in-progress group. */
int printf(const char *,...);int sched_yield(void);int ss_leaf_get(void);void *dlopen(const char *,int);char *dlerror(void);
static unsigned count;static int adjustment;
static void start(void) __attribute__((constructor));static void stop(void) __attribute__((destructor));
static void start(void){count++;printf("THREAD_MIDDLE_INIT_BEGIN\n");
 if(dlopen("libssmiddle.so.1",2)||!dlerror()){adjustment=-90;return;}
 sched_yield();adjustment=3;printf("THREAD_MIDDLE_INIT_COMPLETE\n");}
static void stop(void){printf("THREAD_MIDDLE_FINI\n");}
int ss_middle_get(void){return ss_leaf_get()+adjustment;}
int ss_middle_initializations(void){return (int)count;}
