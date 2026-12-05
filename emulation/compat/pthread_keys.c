/* Independently implemented POSIX key values for the ONE existing execution
 * context. Required imports observed in retained QtCore; not a QNX scheduler,
 * __tls layout, ELF TLS or multi-thread implementation. ThreadCreate/create/join
 * stay unsupported. Public behavior references (no SDK headers copied):
 * https://www.qnx.com/developers/docs/6.6.0.update/com.qnx.doc.neutrino.lib_ref/topic/p/pthread_key_create.html
 * https://www.qnx.com/developers/docs/6.6.0.update/com.qnx.doc.neutrino.lib_ref/topic/p/pthread_exit.html
 */
#define SS_KEY_SLOTS 128u
static struct ss_thread_key {unsigned generation,used;const void *value;void (*destructor)(void *);} ss_keys[SS_KEY_SLOTS];
static unsigned ss_keys_exiting;
static struct ss_thread_key *ss_key(unsigned id){struct ss_thread_key *key=ss_keys+(id&127u);return key->used&&key->generation==(id>>7)?key:0;}
int pthread_key_create(unsigned *id,void (*destructor)(void *)){unsigned i;if(!id)return 22;
 for(i=0;i<SS_KEY_SLOTS;i++)if(!ss_keys[i].used&&ss_keys[i].generation<(~0u>>7)){
  struct ss_thread_key *key=ss_keys+i;key->generation++;key->used=1;key->value=0;key->destructor=destructor;*id=(key->generation<<7)|i;return 0;
 }return 11; /* EAGAIN, actual bounded reference capacity; no errno mutation. */
}
int pthread_key_delete(unsigned id){struct ss_thread_key *key=ss_key(id);if(!key)return 22;key->used=0;key->value=0;key->destructor=0;return 0;}
int pthread_setspecific(unsigned id,const void *value){struct ss_thread_key *key=ss_key(id);if(!key)return 22;key->value=value;return 0;}
void *pthread_getspecific(unsigned id){struct ss_thread_key *key=ss_key(id);return key?(void *)key->value:0;}
void pthread_exit(void *value) __attribute__((noreturn));
void pthread_exit(void *value){unsigned iteration,i;(void)value;if(ss_keys_exiting)fail("recursive pthread_exit");ss_keys_exiting=1;
 for(iteration=0;iteration<4;iteration++){unsigned called=0;for(i=0;i<SS_KEY_SLOTS;i++){
  struct ss_thread_key *key=ss_keys+i;if(key->used&&key->value&&key->destructor){void *stored=(void *)key->value;void (*callback)(void *)=key->destructor;key->value=0;called=1;callback(stored);}
 }if(!called)break;}
 /* There is exactly one context and thread creation is unimplemented. QNX's
  * documented last-thread rule is exit(0), after its key destructors. */
 exit(0);__builtin_unreachable();
}
