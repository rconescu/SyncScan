/* Owned scatter/gather caller; actual validation/byte movement is required. */
struct iov {void *base;unsigned bytes;};
extern int puts(const char *),ChannelCreate(unsigned),ChannelDestroy(int),ConnectAttach(unsigned,int,int,unsigned,int),ConnectDetach(int);
extern int MsgSendv(int,const struct iov *,int,const struct iov *,int),MsgSendv_r(int,const struct iov *,int,const struct iov *,int),MsgSendnc(int,const void *,int,void *,int),MsgReceivev(int,const struct iov *,int,void *),MsgReplyv(int,int,const struct iov *,int),*__get_errno_ptr(void);
extern int pthread_create(unsigned *,const void *,void *(*)(void *),void *),pthread_join(unsigned,void **);
extern void exit(int) __attribute__((noreturn));
static int channel,connection;static struct iov reply_iov[2];static const unsigned char readonly_data[8]={0};
static void *server_failure(int code){puts("SS_IPC_VECTOR_SERVER_FAILURE");exit(40+code);}
static void *server(void *arg){unsigned char head[16],tail[8],response[12];struct iov receive[2]={{head,16},{tail,8}},reply[2]={{response,5},{response+5,7}};unsigned i,j;int id;(void)arg;
 for(i=0;i<3;i++){for(j=0;j<8;j++)tail[j]=0xaa;id=MsgReceivev(channel,receive,2,0);if(id<=0)return server_failure(1);
  for(j=0;j<16;j++)if(head[j]!=j)return server_failure(2);for(j=0;j<4;j++)if(tail[j]!=j+16)return server_failure(3);for(j=4;j<8;j++)if(tail[j]!=0xaa)return server_failure(4);
  for(j=0;j<12;j++)response[j]=(unsigned char)(j+90);
  /* Sender must use its descriptor snapshot, not this changed live list. */
  reply_iov[1].base=(void *)0x48020000;
  if(!i){reply[0].bytes=3;if(MsgReplyv(id,6,reply,1))return server_failure(5);reply[0].bytes=5;}
  else if(MsgReplyv(id,(int)i+6,reply,2))return server_failure(6);
 }return 0;
}
int main(void){unsigned char input[20],a[3],b[5];unsigned i,j,thread;void *result;struct iov send[3]={{input,3},{input+3,7},{input+10,10}},bad[9];
 channel=ChannelCreate(0);connection=ConnectAttach(0,0,channel,0,0);if(channel<0||connection<0)return 1;
 for(i=0;i<20;i++)input[i]=(unsigned char)i;
 if(pthread_create(&thread,0,server,0))return 2;
 for(i=0;i<2;i++){reply_iov[0].base=a;reply_iov[0].bytes=3;reply_iov[1].base=b;reply_iov[1].bytes=5;for(j=0;j<3;j++)a[j]=0xcc;for(j=0;j<5;j++)b[j]=0xcc;
  if(MsgSendv(connection,send,3,reply_iov,2)!=(int)i+6)return 3;
  for(j=0;j<3;j++)if(a[j]!=90+j)return 4;for(j=0;j<5;j++)if(b[j]!=(i?93+j:0xcc))return 5;
 }
 {unsigned char single_reply[8];if(MsgSendnc(connection,input,20,single_reply,8)!=8)return 11;for(j=0;j<8;j++)if(single_reply[j]!=90+j)return 12;}
 if(pthread_join(thread,&result)||result)return 6;
 for(i=0;i<9;i++){bad[i].base=input;bad[i].bytes=1;}
 if(MsgSendv_r(connection,bad,9,0,0)!=-48||MsgSendv_r(connection,(void *)0x48020000,1,0,0)!=-14||MsgSendv_r(connection,(void *)((char *)bad+1),1,0,0)!=-14)return 7;
 bad[0].bytes=4097;if(MsgSendv_r(connection,bad,1,0,0)!=-48)return 8;
 bad[0].bytes=4;bad[0].base=(void *)readonly_data;if(MsgSendv_r(connection,send,3,bad,1)!=-14)return 9;
 if(ConnectDetach(connection)||ChannelDestroy(channel))return 10;
 puts("SS_ARM_IPC_VECTOR_GATHER_SCATTER_SHORT_REPLY_SNAPSHOT_BOUNDS_PASS");return 0;
}
