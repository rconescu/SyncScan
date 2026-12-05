/* Independent positive-count32-bit scatter/gather subset. Eight descriptors,
 *4096bytes. Real gather/reply/scatter; snapshot descriptors before yielding.
 * No negative-parts extensions, remote IPC or proprietary iov_t header copied.
 */
struct ss_iov {void *base;unsigned size;};
static int ss_ipc_vectors(const struct ss_iov *input,int count,struct ss_iov out[8],int writable){unsigned i,total=0;
 if(count<0||count>8)return -48;if(count&&((u32)input&3))return -14;if(!ss_ipc_readable(input,(unsigned)count*sizeof(*input)))return -14;
 for(i=0;i<(unsigned)count;i++){out[i]=input[i];if(out[i].size>4096-total)return -48;if(!(writable?ss_ipc_writable(out[i].base,out[i].size):ss_ipc_readable(out[i].base,out[i].size)))return -14;total+=out[i].size;}return (int)total;
}
static int ss_ipc_scatter(const struct ss_iov *list,unsigned count,const unsigned char *data,unsigned size){unsigned i,n,offset=0;
 /* Preflight all target extents before the first byte is changed. */
 for(i=0;i<count;i++)if(!ss_ipc_writable(list[i].base,list[i].size))return -14;
 for(i=0;i<count&&offset<size;i++){n=list[i].size;if(n>size-offset)n=size-offset;if(n)memcpy(list[i].base,data+offset,n);offset+=n;}return 0;
}
static void ss_ipc_gather(unsigned char *data,const struct ss_iov *list,unsigned count){unsigned i,offset=0;for(i=0;i<count;i++){if(list[i].size)memcpy(data+offset,list[i].base,list[i].size);offset+=list[i].size;}}
int MsgSendv_r(int connection,const struct ss_iov *send,int send_count,const struct ss_iov *reply,int reply_count){struct ss_iov sending[8],receiving[8];unsigned char input[4096],output[4096];int size,capacity,result,error;unsigned transferred;
 size=ss_ipc_vectors(send,send_count,sending,0);if(size<0)return size;capacity=ss_ipc_vectors(reply,reply_count,receiving,1);if(capacity<0)return capacity;
 ss_ipc_gather(input,sending,(unsigned)send_count);result=MsgSend_r(connection,input,size,output,capacity);if(result<0)return result;
 transferred=ss_messages[ss_thread_slot()].transferred;if(transferred>(unsigned)capacity)fail("IPC reply accounting");error=ss_ipc_scatter(receiving,(unsigned)reply_count,output,transferred);return error?error:result;
}
int MsgSendv(int c,const struct ss_iov *s,int sn,const struct ss_iov *r,int rn){return ss_ipc_result(MsgSendv_r(c,s,sn,r,rn));}
int MsgSendvnc_r(int c,const struct ss_iov *s,int sn,const struct ss_iov *r,int rn){return MsgSendv_r(c,s,sn,r,rn);}
int MsgSendvnc(int c,const struct ss_iov *s,int sn,const struct ss_iov *r,int rn){return ss_ipc_result(MsgSendvnc_r(c,s,sn,r,rn));}
int MsgReceivev_r(int channel,const struct ss_iov *receive,int count,void *info){struct ss_iov list[8];unsigned char data[4096];int size,id,error;unsigned actual;struct ss_message *m;
 if(info)return -48;size=ss_ipc_vectors(receive,count,list,1);if(size<0)return size;if(!count||list[0].size<16)return -14;
 id=MsgReceive_r(channel,data,size,0);if(id<0)return id;m=ss_ipc_message(id);if(!m)fail("IPC received message lifetime");actual=m->size;if(actual>(unsigned)size)actual=(unsigned)size;
 error=ss_ipc_scatter(list,(unsigned)count,data,actual);if(error){if(MsgError_r(id,312))fail("IPC server-fault delivery");return error;}return id;
}
int MsgReceivev(int c,const struct ss_iov *r,int rn,void *info){return ss_ipc_result(MsgReceivev_r(c,r,rn,info));}
int MsgReplyv_r(int id,int status,const struct ss_iov *reply,int count){struct ss_iov list[8];unsigned char data[4096];int size;if(!ss_ipc_message(id))return -3;
 size=ss_ipc_vectors(reply,count,list,0);if(size<0)return size;ss_ipc_gather(data,list,(unsigned)count);return MsgReply_r(id,status,data,size);}
int MsgReplyv(int id,int status,const struct ss_iov *r,int rn){return ss_ipc_result(MsgReplyv_r(id,status,r,rn));}
