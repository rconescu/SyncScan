/* Own actual ARM request/reply caller, no fabricated resource service. */
extern int puts(const char *),sched_yield(void),ChannelCreate(unsigned),ChannelDestroy(int),ConnectAttach(unsigned,int,int,unsigned,int),ConnectDetach(int);
extern int MsgSend(int,const void *,int,void *,int),MsgSend_r(int,const void *,int,void *,int),MsgReceive(int,void *,int,void *),MsgReply(int,int,const void *,int),MsgRead(int,void *,int,int),MsgError(int,int),*__get_errno_ptr(void);
extern int pthread_create(unsigned *,const void *,void *(*)(void *),void *),pthread_join(unsigned,void **);
static int channel,connection,errors,received;
static const unsigned readonly_reply[8]={0};
static void *server(void *arg){unsigned request[4],tail[2],reply[2],i;int id;(void)arg;
 for(i=0;i<40;i++){
  id=MsgReceive(channel,request,16,0);if(id<=0)return (void *)1;
  if(MsgRead(id,tail,8,8)!=8||tail[0]!=request[2]||tail[1]!=request[3])return (void *)2;
  reply[0]=request[0]+request[1]+request[2]+request[3];reply[1]=0x55667788;
  if(MsgReply(id,7,reply,8)||MsgReply(id,7,reply,8)!=-1||*__get_errno_ptr()!=3)return (void *)3;
  received++;sched_yield();
 }
 id=MsgReceive(channel,request,16,0);if(id<=0||MsgError(id,13))return (void *)4;
 return 0;
}
static void *client(void *arg){unsigned n=(unsigned)arg,i,request[4],reply[2];
 for(i=0;i<20;i++){request[0]=n;request[1]=i;request[2]=11;request[3]=19;reply[0]=0;reply[1]=0x11223344;
  if(MsgSend(connection,request,16,reply,4)!=7||reply[0]!=n+i+30||reply[1]!=0x11223344)return (void *)1;
  sched_yield();}return 0;
}
static void *failed_sender(void *arg){unsigned request=41,reply=0;int r=MsgSend_r(connection,&request,4,&reply,4);(void)arg;if(r!=-3)return (void *)1;errors++;return 0;}
static void *destroyer(void *arg){(void)arg;sched_yield();if(ChannelDestroy(channel))return (void *)1;return 0;}
int main(void){unsigned s,a,b,i,data[4]={1,2,3,4},reply;void *r;int old;
 channel=ChannelCreate(0);if(channel<0)return 1;connection=ConnectAttach(0,0,channel,0,0);if(connection<0)return 2;
 if(pthread_create(&s,0,server,0)||pthread_create(&a,0,client,(void *)3)||pthread_create(&b,0,client,(void *)7)||pthread_join(a,&r)||r||pthread_join(b,&r)||r)return 3;
 if(received!=40||MsgSend(connection,data,16,&reply,4)!=-1||*__get_errno_ptr()!=13||pthread_join(s,&r)||r)return 4;
 *__get_errno_ptr()=71;if(MsgSend_r(-1,data,16,&reply,4)!=-9||*__get_errno_ptr()!=71)return 5;
 if(MsgSend(connection,data,16,(void *)readonly_reply,4)!=-1||*__get_errno_ptr()!=14||MsgReceive(channel,data,16,(void *)readonly_reply)!=-1||*__get_errno_ptr()!=48)return 6;
 if(ConnectAttach(1,0,channel,0,0)!=-1||*__get_errno_ptr()!=48||ChannelCreate(1)!=-1||*__get_errno_ptr()!=48)return 7;
 /* Queued sender actually wakes with ESRCH when its channel disappears. */
 if(pthread_create(&a,0,failed_sender,0)||pthread_create(&b,0,destroyer,0)||pthread_join(a,&r)||r||pthread_join(b,&r)||r||errors!=1||ConnectDetach(connection))return 8;
 old=channel;channel=ChannelCreate(0);if(channel==old||ChannelDestroy(old)!=-1||*__get_errno_ptr()!=22||ChannelDestroy(channel))return 9;
 for(i=0;i<32;i++){channel=ChannelCreate(0);if(channel<0||ChannelDestroy(channel))return 10;}
 puts("SS_ARM_REAL_IPC_TWO_CLIENT_PAYLOAD_REPLY_TRUNCATION_ERROR_DESTROY_REUSE_PASS");return 0;
}
