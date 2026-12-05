/* Independently authored bounded renderer execution contexts. Each cooperative
 * ARM context is routed to an actual host pthread so stock Mesa owns real EGL
 * and GL thread-local/current/error state and cross-thread context exclusion.
 * Requests remain serialized; no guest pointers or paths cross this interface.
 * This is a host rendering adapter, not QNX ThreadCreate or an APIM GPU driver. */
#include <pthread.h>
static pthread_mutex_t execution_lock=PTHREAD_MUTEX_INITIALIZER;
static pthread_cond_t execution_changed=PTHREAD_COND_INITIALIZER;
static struct execution_worker {pthread_t thread;unsigned id,live,pending,done,stop,reset,operation,bytes,*size;const unsigned char *input;unsigned char *output;int result;} execution_workers[8];
static int execution_selected=-1;
static unsigned execution_state_traces;
static void *execution_run(void *argument){struct execution_worker *w=argument;pthread_mutex_lock(&execution_lock);
 for(;;){while(!w->pending&&!w->stop)pthread_cond_wait(&execution_changed,&execution_lock);
  if(w->stop)break;w->pending=0;pthread_mutex_unlock(&execution_lock);
  if(w->reset){w->result=eglReleaseThread()?0:-1;*w->size=0;}
  else w->result=process(w->operation,w->input,w->bytes,w->output,w->size);
  if((w->operation==SS_EGL_CURRENT_CONTEXT||w->operation==SS_EGL_CURRENT_DISPLAY||w->operation==SS_EGL_ERROR||w->operation==SS_EGL_QUERY_API)&&execution_state_traces++<64)
   fprintf(stderr,"SS_HOST_EGL_CONTEXT_STATE id=%u op=%u result=%d value=%u\n",w->id,w->operation,w->result,*w->size==4?get(w->output,0):0);
  pthread_mutex_lock(&execution_lock);w->done=1;pthread_cond_broadcast(&execution_changed);
 }
 pthread_mutex_unlock(&execution_lock);eglReleaseThread();return NULL;
}
static int execution_request(struct execution_worker *w,unsigned op,const unsigned char *p,unsigned n,unsigned char *out,unsigned *size,int reset){int result;
 pthread_mutex_lock(&execution_lock);w->operation=op;w->input=p;w->bytes=n;w->output=out;w->size=size;w->reset=(unsigned)reset;w->done=0;w->pending=1;pthread_cond_broadcast(&execution_changed);
 while(!w->done)pthread_cond_wait(&execution_changed,&execution_lock);result=w->result;pthread_mutex_unlock(&execution_lock);return result;
}
static int execution_select(unsigned id){unsigned slot=id&7u,size=0;unsigned char unused[4];struct execution_worker *w=execution_workers+slot;
 if(!(id>>3))return -1;
 if(!w->live){w->id=id;w->live=1;if(pthread_create(&w->thread,NULL,execution_run,w)){w->live=0;return -1;}}
 else if(w->id!=id){if(execution_request(w,0,NULL,0,unused,&size,1))return -1;w->id=id;}
 execution_selected=(int)slot;return 0;
}
static int execution_dispatch(unsigned op,const unsigned char *p,unsigned n,unsigned char *out,unsigned *size){
 if(op==SS_GL_EXECUTION_CONTEXT){if(!words(p,n,1)||execution_select(get(p,0)))return -1;put(out,get(p,0));*size=4;return 0;}
 if(execution_selected<0)return process(op,p,n,out,size); /* unchanged single-context recipe */
 if(op<SS_EGL_DISPLAY&&op!=SS_GL_CLEAR_COLOR&&op!=SS_GL_CLEAR_MASK&&op!=SS_GL_ERROR)return -1;
 return execution_request(execution_workers+execution_selected,op,p,n,out,size,0);
}
static int execution_cleanup(void){unsigned count=0,contexts=0,surfaces=0;int code=0;
 /* Capture application-owned resources BEFORE global terminate can hide them. */
 if(egl_display&&ss_egl_resource_counts(egl_display,&contexts,&surfaces))fprintf(stderr,"SS_HOST_EGL_BEFORE_POOL_CLEANUP contexts=%u surfaces=%u\n",contexts,surfaces);
 pthread_mutex_lock(&execution_lock);for(unsigned i=0;i<8;i++)if(execution_workers[i].live)execution_workers[i].stop=1;pthread_cond_broadcast(&execution_changed);pthread_mutex_unlock(&execution_lock);
 for(unsigned i=0;i<8;i++)if(execution_workers[i].live){if(pthread_join(execution_workers[i].thread,NULL))code=-1;execution_workers[i].live=0;count++;}
 fprintf(stderr,"SS_HOST_EXECUTION_THREADS_JOINED count=%u\n",count);return code;
}
