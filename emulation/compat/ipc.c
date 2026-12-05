/* Independent local message passing, driven by documented Neutrino behavior.
 * One process, equal-priority cooperative contexts,16channels/32connections,
 * one outstanding send per context,4096-byte payload. No remote connections,
 * pulses, kernel priority inheritance, cancellation or _msg_info ABI claimed.
 * Real transfer/blocking/reply/error state, no fabricated resource-manager I/O.
 * https://www.qnx.com/developers/docs/6.6.0.update/com.qnx.doc.neutrino.lib_ref/topic/m/msgsend.html
 */
enum {SS_IPC_FREE,SS_IPC_SEND,SS_IPC_REPLY,SS_IPC_DONE};
static struct {unsigned generation,used;} ss_channels[16];
static struct {unsigned generation,used;int channel;} ss_connections[32];
static struct ss_message {unsigned generation,state,sequence;int channel,connection,status,error;unsigned size,reply_size;
#ifdef SS_COMPAT_IPC_VECTORS
 unsigned transferred;
#endif
 void *reply;unsigned char payload[4096];} ss_messages[SS_THREAD_LIMIT];
static unsigned ss_ipc_sequence;
static int ss_ipc_channel(int id){unsigned slot=(unsigned)id&15;return id>0&&ss_channels[slot].used&&ss_channels[slot].generation==((unsigned)id>>4)?(int)slot:-1;}
static int ss_ipc_connection(int id){unsigned slot=(unsigned)id&31;return id>0&&ss_connections[slot].used&&ss_connections[slot].generation==((unsigned)id>>5)?(int)slot:-1;}
static struct ss_message *ss_ipc_message(int id){unsigned slot=(unsigned)id&7;struct ss_message *m=ss_messages+slot;return id>0&&m->state==SS_IPC_REPLY&&m->generation==((unsigned)id>>3)?m:0;}
static int ss_ipc_result(int result){if(result<0){*ss_thread_errno()=-result;return -1;}return result;}
static int ss_ipc_readable(const void *p,unsigned n){return !n||(p&&ss_user_access((u32)p,n,4));}
static int ss_ipc_writable(void *p,unsigned n){return !n||(p&&ss_user_access((u32)p,n,2));}
int ChannelCreate_r(unsigned flags){unsigned i;if(flags)return -48;
 for(i=0;i<16;i++)if(!ss_channels[i].used&&ss_channels[i].generation<0x07ffffffu){ss_channels[i].used=1;return (int)((++ss_channels[i].generation<<4)|i);}return -11;}
int ChannelCreate(unsigned flags){return ss_ipc_result(ChannelCreate_r(flags));}
int ChannelDestroy_r(int id){int slot=ss_ipc_channel(id);unsigned i;if(slot<0)return -22;ss_channels[slot].used=0;
 for(i=0;i<SS_THREAD_LIMIT;i++)if(ss_messages[i].channel==id&&(ss_messages[i].state==SS_IPC_SEND||ss_messages[i].state==SS_IPC_REPLY)){ss_messages[i].error=3;ss_messages[i].state=SS_IPC_DONE;}return 0;}
int ChannelDestroy(int id){return ss_ipc_result(ChannelDestroy_r(id));}
int ConnectAttach_r(unsigned node,int pid,int channel,unsigned index,int flags){unsigned i;if(node||pid||index||flags)return -48;if(ss_ipc_channel(channel)<0)return -3;
 for(i=0;i<32;i++)if(!ss_connections[i].used&&ss_connections[i].generation<0x03ffffffu){ss_connections[i].used=1;ss_connections[i].channel=channel;return (int)((++ss_connections[i].generation<<5)|i);}return -24;}
int ConnectAttach(unsigned node,int pid,int channel,unsigned index,int flags){return ss_ipc_result(ConnectAttach_r(node,pid,channel,index,flags));}
int ConnectDetach_r(int id){unsigned i;int slot=ss_ipc_connection(id);if(slot<0)return -9;
 for(i=0;i<SS_THREAD_LIMIT;i++)if(ss_messages[i].connection==id&&(ss_messages[i].state==SS_IPC_SEND||ss_messages[i].state==SS_IPC_REPLY)){ss_messages[i].error=9;ss_messages[i].state=SS_IPC_DONE;}
 ss_connections[slot].used=0;return 0;}
int ConnectDetach(int id){return ss_ipc_result(ConnectDetach_r(id));}
int MsgSend_r(int connection,const void *input,int bytes,void *reply,int reply_bytes){int slot=ss_ipc_connection(connection),result;unsigned current=ss_thread_slot();struct ss_message *m=ss_messages+current;
 if(slot<0)return -9;if(ss_ipc_channel(ss_connections[slot].channel)<0)return -9;if(bytes<0||reply_bytes<0)return -22;if(bytes>4096||reply_bytes>4096)return -48;
 if(!ss_ipc_readable(input,(unsigned)bytes)||!ss_ipc_writable(reply,(unsigned)reply_bytes))return -14;
 if(m->state!=SS_IPC_FREE)return -16;if(m->generation==0x0fffffffu||ss_ipc_sequence==~0u)return -79;
 m->generation++;m->sequence=++ss_ipc_sequence;m->connection=connection;m->channel=ss_connections[slot].channel;m->size=(unsigned)bytes;m->reply=reply;m->reply_size=(unsigned)reply_bytes;m->error=m->status=0;
#ifdef SS_COMPAT_IPC_VECTORS
 m->transferred=0;
#endif
 memcpy(m->payload,input,(unsigned)bytes);m->state=SS_IPC_SEND;
 while(m->state!=SS_IPC_DONE)sched_yield();result=m->error?-m->error:m->status;m->state=SS_IPC_FREE;m->reply=0;return result;
}
int MsgSend(int connection,const void *input,int bytes,void *reply,int reply_bytes){return ss_ipc_result(MsgSend_r(connection,input,bytes,reply,reply_bytes));}
/* Cancellation is unavailable throughout this reference runtime; the nc
 * entry points perform the same real transfer with no cancellation point. */
int MsgSendnc_r(int connection,const void *input,int bytes,void *reply,int reply_bytes){return MsgSend_r(connection,input,bytes,reply,reply_bytes);}
int MsgSendnc(int connection,const void *input,int bytes,void *reply,int reply_bytes){return ss_ipc_result(MsgSendnc_r(connection,input,bytes,reply,reply_bytes));}
int MsgReceive_r(int channel,void *out,int bytes,void *info){unsigned i,first,sequence,n;struct ss_message *m;
 if(info)return -48;if(bytes<16)return -14;if(bytes>4096)return -48;if(!ss_ipc_writable(out,(unsigned)bytes))return -14;
 for(;;){if(ss_ipc_channel(channel)<0)return -3;first=SS_THREAD_LIMIT;sequence=~0u;
  for(i=0;i<SS_THREAD_LIMIT;i++)if(ss_messages[i].state==SS_IPC_SEND&&ss_messages[i].channel==channel&&ss_messages[i].sequence<sequence){first=i;sequence=ss_messages[i].sequence;}
  if(first<SS_THREAD_LIMIT){m=ss_messages+first;n=m->size<(unsigned)bytes?m->size:(unsigned)bytes;if(!ss_ipc_writable(out,n))return -14;memcpy(out,m->payload,n);m->state=SS_IPC_REPLY;return (int)((m->generation<<3)|first);}sched_yield();
 }
}
int MsgReceive(int channel,void *out,int bytes,void *info){return ss_ipc_result(MsgReceive_r(channel,out,bytes,info));}
int MsgRead_r(int id,void *out,int bytes,int offset){struct ss_message *m=ss_ipc_message(id);unsigned n;if(!m)return -3;if(bytes<0||offset<0)return -22;if(bytes>4096)return -48;
 n=(unsigned)offset>=m->size?0:m->size-(unsigned)offset;if(n>(unsigned)bytes)n=(unsigned)bytes;if(!ss_ipc_writable(out,n))return -14;if(n)memcpy(out,m->payload+(unsigned)offset,n);return (int)n;}
int MsgRead(int id,void *out,int bytes,int offset){return ss_ipc_result(MsgRead_r(id,out,bytes,offset));}
int MsgReply_r(int id,int status,const void *input,int bytes){struct ss_message *m=ss_ipc_message(id);unsigned n;if(!m)return -3;if(bytes<0||status<0)return -22;if(bytes>4096)return -48;
 n=(unsigned)bytes<m->reply_size?(unsigned)bytes:m->reply_size;if(!ss_ipc_readable(input,n)||!ss_ipc_writable(m->reply,n))return -14;if(n)memcpy(m->reply,input,n);
#ifdef SS_COMPAT_IPC_VECTORS
 m->transferred=n;
#endif
 m->status=status;m->state=SS_IPC_DONE;return 0;}
int MsgReply(int id,int status,const void *input,int bytes){return ss_ipc_result(MsgReply_r(id,status,input,bytes));}
int MsgError_r(int id,int error){struct ss_message *m=ss_ipc_message(id);if(!m)return -3;if(error<1||error>4095)return -22;m->error=error;m->state=SS_IPC_DONE;return 0;}
int MsgError(int id,int error){return ss_ipc_result(MsgError_r(id,error));}
#ifdef SS_COMPAT_IPC_VECTORS
#include "ipc_vectors.c"
#endif
