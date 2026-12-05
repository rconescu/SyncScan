/* Independent opaque PPS client-object lifecycle. Public6.6 function contracts;
 * no vendor struct layout, libpps, PPS service, keyboard or parser is supplied.
 * Only an empty decoder and empty encoder/buffer lifecycle are implemented.
 * Unimplemented encode/parse/service operations remain import traps. */
static struct ss_pps_client {void *object;unsigned token,type,mode;char *buffer;unsigned used;} ss_pps_clients[8];
static unsigned ss_pps_generation;
static int ss_pps_address(void *object){return object&&!((u32)object&3)&&ss_user_writable((u32)object,4);}
static struct ss_pps_client *ss_pps_find(void *object,unsigned type){unsigned i;
 if(!ss_pps_address(object))fail("PPS client object address");
 for(i=0;i<8;i++)if(ss_pps_clients[i].object==object&&ss_pps_clients[i].type==type&&ss_pps_clients[i].token==*(u32 *)object)return ss_pps_clients+i;
 fail("PPS stale or uninitialized client object");return 0;
}
static void ss_pps_initialize(void *object,unsigned type,unsigned mode){unsigned i;struct ss_pps_client *p;
 if(!ss_pps_address(object)||mode>1)fail("PPS initialize arguments");
 for(i=0;i<8;i++)if(ss_pps_clients[i].object==object)fail("PPS client already initialized");
 if(ss_pps_generation>=0xfffffff)fail("PPS client generation limit");
 for(i=0;i<8;i++)if(!ss_pps_clients[i].object)break;if(i==8)fail("PPS client budget");
 p=ss_pps_clients+i;p->buffer=calloc(1,64);if(!p->buffer)fail("PPS empty client allocation");
 p->object=object;p->type=type;p->mode=mode;p->used=0;p->token=0xc0000000u|++ss_pps_generation;*(u32 *)object=p->token;
}
void pps_encoder_initialize(void *object,int json){ss_pps_initialize(object,1,(unsigned)json);}
int pps_decoder_initialize(void *object,char *initial){if(initial)fail("PPS initial parsing unavailable");ss_pps_initialize(object,2,0);return 0;}
static void ss_pps_cleanup(void *object,unsigned type){struct ss_pps_client *p=ss_pps_find(object,type);memset(p->buffer,0,64);free(p->buffer);memset(p,0,sizeof(*p));*(u32 *)object=0;}
void pps_encoder_cleanup(void *object){ss_pps_cleanup(object,1);}
void pps_decoder_cleanup(void *object){ss_pps_cleanup(object,2);}
void pps_encoder_reset(void *object){struct ss_pps_client *p=ss_pps_find(object,1);memset(p->buffer,0,64);p->used=0;}
const char *pps_encoder_buffer(void *object){return ss_pps_find(object,1)->buffer;}
int pps_encoder_length(void *object){return (int)ss_pps_find(object,1)->used;}
