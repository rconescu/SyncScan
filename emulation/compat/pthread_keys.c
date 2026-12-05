/* Independently implemented POSIX key values. One context by default, or the
 * opt-in cooperative ARM contexts. Not a QNX scheduler, __tls layout or ELF TLS.
 * Public behavior references (no SDK headers copied):
 * https://www.qnx.com/developers/docs/6.6.0.update/com.qnx.doc.neutrino.lib_ref/topic/p/pthread_key_create.html
 * https://www.qnx.com/developers/docs/6.6.0.update/com.qnx.doc.neutrino.lib_ref/topic/p/pthread_exit.html
 */
#define SS_KEY_SLOTS 128u
#ifdef SS_COMPAT_THREADS
#define SS_KEY_CONTEXTS SS_THREAD_LIMIT
#define SS_KEY_CONTEXT ss_thread_slot()
#else
#define SS_KEY_CONTEXTS 1u
#define SS_KEY_CONTEXT 0u
#endif
#define SS_KEY_VALUE(key) ((key)->values[SS_KEY_CONTEXT])
static struct ss_thread_key {unsigned generation,used;const void *values[SS_KEY_CONTEXTS];void (*destructor)(void *);} ss_keys[SS_KEY_SLOTS];
static unsigned ss_keys_exiting;
#ifdef SS_COMPAT_THREADS
static void ss_keys_reset_context(unsigned slot){unsigned i;for(i=0;i<SS_KEY_SLOTS;i++)ss_keys[i].values[slot]=0;ss_keys_exiting&=~(1u<<slot);}
#endif
static struct ss_thread_key *ss_key(unsigned id){struct ss_thread_key *key=ss_keys+(id&127u);return key->used&&key->generation==(id>>7)?key:0;}
int pthread_key_create(unsigned *id,void (*destructor)(void *)){unsigned i;if(!id)return 22;
 for(i=0;i<SS_KEY_SLOTS;i++)if(!ss_keys[i].used&&ss_keys[i].generation<(~0u>>7)){
  struct ss_thread_key *key=ss_keys+i;key->generation++;key->used=1;memset(key->values,0,sizeof(key->values));key->destructor=destructor;*id=(key->generation<<7)|i;return 0;
 }return 11; /* EAGAIN, actual bounded reference capacity; no errno mutation. */
}
int pthread_key_delete(unsigned id){struct ss_thread_key *key=ss_key(id);if(!key)return 22;key->used=0;memset(key->values,0,sizeof(key->values));key->destructor=0;return 0;}
int pthread_setspecific(unsigned id,const void *value){struct ss_thread_key *key=ss_key(id);if(!key)return 22;SS_KEY_VALUE(key)=value;return 0;}
void *pthread_getspecific(unsigned id){struct ss_thread_key *key=ss_key(id);return key?(void *)SS_KEY_VALUE(key):0;}
void pthread_exit(void *value) __attribute__((noreturn));
void pthread_exit(void *value){unsigned iteration,i,mask=1u<<SS_KEY_CONTEXT;(void)value;if(ss_keys_exiting&mask)fail("recursive pthread_exit");ss_keys_exiting|=mask;
 for(iteration=0;iteration<4;iteration++){unsigned called=0;for(i=0;i<SS_KEY_SLOTS;i++){
  struct ss_thread_key *key=ss_keys+i;if(key->used&&SS_KEY_VALUE(key)&&key->destructor){void *stored=(void *)SS_KEY_VALUE(key);void (*callback)(void *)=key->destructor;SS_KEY_VALUE(key)=0;called=1;callback(stored);}
 }if(!called)break;}
#ifdef SS_COMPAT_THREADS
 ss_thread_finish(value);
#else
 /* There is exactly one context in the default profile. QNX's
  * documented last-thread rule is exit(0), after its key destructors. */
 exit(0);__builtin_unreachable();
#endif
}
