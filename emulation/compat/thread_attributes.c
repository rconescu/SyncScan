/* Independent opaque-address profile, not QNX pthread_attr_t or enum ABI.
 * Only stack size and detach state affect real cooperative context creation.
 * No fabricated protected guards or scheduling: nonzero guards refuse ENOTSUP.
 * Sizes/alignment are conservative reference limits, not PTHREAD_STACK_MIN.
 * Public behavior: QNX6.6 pthread_attr_{init,setstacksize,setdetachstate} docs. */
#define SS_THREAD_STACK_MAX 1048576u
static struct ss_thread_attr {void *object;unsigned token,bytes,detached;} ss_thread_attrs[16];
static unsigned ss_thread_attr_generation;
static int ss_attr_address(const void *p){return p&&!((uintptr_t)p&3)&&ss_user_writable((u32)(uintptr_t)p,4);}
static struct ss_thread_attr *ss_attr_find(const void *p){unsigned i;if(!ss_attr_address(p))return 0;
 for(i=0;i<16;i++)if(ss_thread_attrs[i].object==p&&*(const u32 *)p==ss_thread_attrs[i].token)return ss_thread_attrs+i;return 0;
}
int pthread_attr_init(void *p){unsigned i;if(!ss_attr_address(p))return 22;if(ss_attr_find(p))return 16;
 if(ss_thread_attr_generation==0xfffffff)return 79;
 for(i=0;i<16;i++)if(!ss_thread_attrs[i].object){struct ss_thread_attr *a=ss_thread_attrs+i;a->object=p;a->token=0xa0000000u|++ss_thread_attr_generation;a->bytes=SS_THREAD_STACK_BYTES;a->detached=0;*(u32 *)p=a->token;return 0;}return 12;
}
int pthread_attr_destroy(void *p){struct ss_thread_attr *a=ss_attr_find(p);if(!a)return 22;*(u32 *)p=0;a->object=0;return 0;}
int pthread_attr_setstacksize(void *p,size_t bytes){struct ss_thread_attr *a=ss_attr_find(p);if(!a)return 22;if(bytes<SS_THREAD_STACK_BYTES||bytes>SS_THREAD_STACK_MAX||(bytes&7))return 22;a->bytes=bytes;return 0;}
int pthread_attr_getstacksize(const void *p,size_t *bytes){struct ss_thread_attr *a=ss_attr_find(p);if(!a)return 22;if(!ss_attr_address(bytes))return 14;*bytes=a->bytes;return 0;}
int pthread_attr_setdetachstate(void *p,int detached){struct ss_thread_attr *a=ss_attr_find(p);if(!a||detached<0||detached>1)return 22;a->detached=(unsigned)detached;return 0;}
int pthread_attr_getdetachstate(const void *p,int *detached){struct ss_thread_attr *a=ss_attr_find(p);if(!a)return 22;if(!ss_attr_address(detached))return 14;*detached=(int)a->detached;return 0;}
int pthread_attr_setguardsize(void *p,size_t bytes){if(!ss_attr_find(p))return 22;return bytes?48:0;}
int pthread_attr_getguardsize(const void *p,size_t *bytes){if(!ss_attr_find(p))return 22;if(!ss_attr_address(bytes))return 14;*bytes=0;return 0;}
