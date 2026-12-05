/* Cancellation-control subset. No cancellation-request API, asynchronous
 * interruption, pending-request injection or unwinder is exposed. Each actual
 * cooperative context has its own state, reset on generation reuse. Therefore
 * the only reachable pending-request state is empty, and a test point returns.
 * This does not claim pthread_cancel or cancellation delivery support. */
static struct {unsigned generation;int state;} ss_cancel_controls[SS_THREAD_LIMIT];
static int *ss_cancel_state(void){unsigned slot=ss_thread_slot();if(ss_cancel_controls[slot].generation!=ss_threads[slot].generation){ss_cancel_controls[slot].generation=ss_threads[slot].generation;ss_cancel_controls[slot].state=0;}return &ss_cancel_controls[slot].state;}
int pthread_setcancelstate(int state,int *old){int *current;
 if(state!=0&&state!=1)return 22;
 if(old&&(((u32)old&3)||!ss_user_writable((u32)old,4)))return 14;
 current=ss_cancel_state();if(old)*old=*current;*current=state;return 0;
}
void pthread_testcancel(void){(void)ss_cancel_state(); /* No request producer exists in this scoped profile. */}
