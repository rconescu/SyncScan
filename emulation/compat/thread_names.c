/* Same-process, self-only names. Bounded64-byte reference budget, not a claim
 * about vendor _NTO_THREAD_NAME_MAX. Other-thread naming requires authority not
 * exposed here and is refused. Names are real state, never host thread names. */
#define SS_THREAD_NAME_BYTES 64u
static struct {unsigned generation;char text[SS_THREAD_NAME_BYTES];} ss_thread_names[SS_THREAD_LIMIT];
static char *ss_thread_name(void){unsigned slot=ss_thread_slot();if(ss_thread_names[slot].generation!=ss_threads[slot].generation){ss_thread_names[slot].generation=ss_threads[slot].generation;memset(ss_thread_names[slot].text,0,SS_THREAD_NAME_BYTES);}return ss_thread_names[slot].text;}
int pthread_setname_np(unsigned id,const char *name){unsigned n=0;
 if(id&&id!=pthread_self())return 1;
 if(name){for(;n<SS_THREAD_NAME_BYTES;n++){if(!ss_user_readable((u32)(name+n),1))return 14;if(!name[n])break;}if(n==SS_THREAD_NAME_BYTES)return 7;}
 {char *out=ss_thread_name();if(name)memcpy(out,name,n);out[n]=0;}return 0;
}
int pthread_getname_np(unsigned id,char *out,int length){char *name;unsigned n;
 if(id&&id!=pthread_self())return 1;if(length<=0)return 22;
 name=ss_thread_name();n=strlen(name)+1;if((unsigned)length<n)return 22;
 if(!out||!ss_user_writable((u32)out,n))return 14;memcpy(out,name,n);return 0;
}
