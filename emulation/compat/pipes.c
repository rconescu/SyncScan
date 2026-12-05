/* Independent bounded local FIFO and readiness implementation. One process,
 * cooperative contexts,8pipes,1024-byte rings,512-byte atomic writes. Real
 * byte movement/EOF/backpressure; no pipe resource-manager wire protocol,
 * subprocess inheritance, SIGPIPE or native QNX flag/layout claim.
 */
#include "pipes_api.h"
enum {SS_PIPE_LIMIT=8,SS_PIPE_FDS=29,SS_PIPE_CAPACITY=1024,SS_PIPE_ATOMIC=512};
static struct ss_pipe {unsigned used,reader,writer,head,count;unsigned char bytes[SS_PIPE_CAPACITY];} ss_pipes[SS_PIPE_LIMIT];
static struct ss_pipe_fd {unsigned used,generation,pipe,writer,flags,cloexec;} ss_pipe_fds[SS_PIPE_FDS];
#ifdef SS_COMPAT_FS
static int fs_descriptor_mode(int);
#endif
static int ss_pipe_error(int code){*__get_errno_ptr()=code;return -1;}
static struct ss_pipe_fd *ss_pipe_descriptor(int fd){return fd>=3&&fd<3+SS_PIPE_FDS&&ss_pipe_fds[fd-3].used?ss_pipe_fds+fd-3:0;}
static int ss_pipe_available_fd(unsigned n){if(ss_pipe_fds[n].used||ss_pipe_fds[n].generation==~0u)return 0;
#ifdef SS_COMPAT_FS
 if(fs_descriptor_mode((int)n+3)!=-1)return 0;
#endif
 return 1;
}
int pipe(int *pair){unsigned i,first=SS_PIPE_FDS,second=SS_PIPE_FDS,index=SS_PIPE_LIMIT;
 if(!pair||((u32)pair&3)||!ss_user_writable((u32)pair,8))return ss_pipe_error(14);
 for(i=0;i<SS_PIPE_LIMIT;i++)if(!ss_pipes[i].used){index=i;break;}if(index==SS_PIPE_LIMIT)return ss_pipe_error(23);
 for(i=0;i<SS_PIPE_FDS;i++)if(ss_pipe_available_fd(i)){if(first==SS_PIPE_FDS)first=i;else{second=i;break;}}if(second==SS_PIPE_FDS)return ss_pipe_error(24);
 memset(ss_pipes+index,0,sizeof(ss_pipes[index]));ss_pipes[index].used=ss_pipes[index].reader=ss_pipes[index].writer=1;
 for(i=0;i<2;i++){struct ss_pipe_fd *f=ss_pipe_fds+(i?second:first);unsigned generation=f->generation+1;memset(f,0,sizeof(*f));f->used=1;f->generation=generation;f->pipe=index;f->writer=i;f->flags=i;}
 pair[0]=(int)first+3;pair[1]=(int)second+3;return 0;
}
static ptrdiff_t ss_pipe_read(int fd,void *out,size_t bytes){struct ss_pipe_fd *f=ss_pipe_descriptor(fd);struct ss_pipe *p;unsigned generation,i,n;
 if(!f||f->writer)return ss_pipe_error(9);if(bytes>4096)return ss_pipe_error(48);if(bytes&&!ss_user_writable((u32)out,bytes))return ss_pipe_error(14);if(!bytes)return 0;generation=f->generation;p=ss_pipes+f->pipe;
 for(;;){if(!f->used||f->generation!=generation)return ss_pipe_error(9);if(p->count)break;if(!p->writer)return 0;if(f->flags&SS_O_NONBLOCK)return ss_pipe_error(11);sched_yield();}
 if(!ss_user_writable((u32)out,bytes))return ss_pipe_error(14);n=bytes<p->count?(unsigned)bytes:p->count;
 for(i=0;i<n;i++)((unsigned char *)out)[i]=p->bytes[(p->head+i)%SS_PIPE_CAPACITY];p->head=(p->head+n)%SS_PIPE_CAPACITY;p->count-=n;return (ptrdiff_t)n;
}
static ptrdiff_t ss_pipe_write(int fd,const void *in,size_t bytes){struct ss_pipe_fd *f=ss_pipe_descriptor(fd);struct ss_pipe *p;unsigned generation,room,i,n;
 if(!f||!f->writer)return ss_pipe_error(9);if(bytes>4096)return ss_pipe_error(48);if(bytes&&!ss_user_access((u32)in,bytes,4))return ss_pipe_error(14);if(!bytes)return 0;generation=f->generation;p=ss_pipes+f->pipe;
 for(;;){if(!f->used||f->generation!=generation)return ss_pipe_error(9);if(!p->reader)return ss_pipe_error(32);room=SS_PIPE_CAPACITY-p->count;
  if(room&&(bytes>SS_PIPE_ATOMIC||room>=bytes))break;if(f->flags&SS_O_NONBLOCK)return ss_pipe_error(11);sched_yield();}
 if(!ss_user_access((u32)in,bytes,4))return ss_pipe_error(14);n=bytes<room?(unsigned)bytes:room;
 for(i=0;i<n;i++)p->bytes[(p->head+p->count+i)%SS_PIPE_CAPACITY]=((const unsigned char *)in)[i];p->count+=n;return (ptrdiff_t)n;
}
static int ss_pipe_close(int fd){struct ss_pipe_fd *f=ss_pipe_descriptor(fd);struct ss_pipe *p;if(!f)return ss_pipe_error(9);p=ss_pipes+f->pipe;
 if(f->writer)p->writer=0;else p->reader=0;f->used=0;if(!p->reader&&!p->writer){p->used=0;p->count=0;}return 0;
}
static int ss_pipe_fcntl(int fd,int command,int value){struct ss_pipe_fd *f=ss_pipe_descriptor(fd);if(!f)return ss_pipe_error(9);
 if(command==SS_F_GETFL)return (int)f->flags;if(command==SS_F_GETFD)return (int)f->cloexec;
 if(command==SS_F_SETFL){if(value&~(SS_O_NONBLOCK|3))return ss_pipe_error(48);f->flags=f->writer|((unsigned)value&SS_O_NONBLOCK);return 0;}
 if(command==SS_F_SETFD){if(value&~SS_FD_CLOEXEC)return ss_pipe_error(22);f->cloexec=(unsigned)value;return 0;}return ss_pipe_error(48);
}
#ifndef SS_COMPAT_FS
ptrdiff_t read(int fd,void *out,size_t bytes){return ss_pipe_read(fd,out,bytes);}
int close(int fd){return ss_pipe_close(fd);}
int fcntl(int fd,int command,...){int value=0;va_list args;if(command==SS_F_SETFL||command==SS_F_SETFD){va_start(args,command);value=va_arg(args,int);va_end(args);}return ss_pipe_fcntl(fd,command,value);}
#endif
int select(int width,unsigned *reads,unsigned *writes,unsigned *excepts,struct ss_timeval *timeout){unsigned desired[3][32]={{0}},ready[3][32]={{0}},generations[SS_PIPE_FDS]={0},*sets[3]={reads,writes,excepts};unsigned words,i,j,count,fd;uint64_t start=clock_nanoseconds(),duration=0;
 if(width<0||width>1024)return ss_pipe_error(22);words=((unsigned)width+31)/32;
 for(i=0;i<3;i++)if(sets[i]&&words){if(((u32)sets[i]&3)||!ss_user_writable((u32)sets[i],words*4))return ss_pipe_error(14);for(j=0;j<i;j++)if(sets[j]&&(u32)sets[i]<(u32)sets[j]+words*4&&(u32)sets[j]<(u32)sets[i]+words*4)return ss_pipe_error(22);memcpy(desired[i],sets[i],words*4);if(width&31)desired[i][words-1]&=(1u<<(width&31))-1;}
 if(timeout){if(((u32)timeout&3)||!ss_user_access((u32)timeout,8,4))return ss_pipe_error(14);if(timeout->seconds<0||timeout->microseconds<0||timeout->microseconds>=1000000)return ss_pipe_error(22);if(timeout->seconds>1||(timeout->seconds==1&&timeout->microseconds))return ss_pipe_error(48);duration=(uint64_t)(unsigned)timeout->seconds*1000000000u+(unsigned)timeout->microseconds*1000u;}
 else if(!width)return ss_pipe_error(48); /* No signal-only wake mechanism. */
 for(fd=0;fd<(unsigned)width;fd++)if((desired[0][fd>>5]|desired[1][fd>>5]|desired[2][fd>>5])&(1u<<(fd&31))){struct ss_pipe_fd *f=ss_pipe_descriptor((int)fd);
  if(f)generations[fd-3]=f->generation;
  else if(fd==1||fd==2){if((desired[0][0]|desired[2][0])&(1u<<fd))return ss_pipe_error(48);}
#ifdef SS_COMPAT_FS
  else if(fs_descriptor_mode((int)fd)>=0){if(desired[2][fd>>5]&(1u<<(fd&31)))return ss_pipe_error(48);}
#endif
  else return ss_pipe_error(9);
 }
 for(;;){count=0;memset(ready,0,sizeof(ready));
  for(fd=0;fd<(unsigned)width;fd++)if((desired[0][fd>>5]|desired[1][fd>>5]|desired[2][fd>>5])&(1u<<(fd&31))){unsigned readable=0,writable=0;struct ss_pipe_fd *f=ss_pipe_descriptor((int)fd);
   if(fd>=3&&fd<3+SS_PIPE_FDS&&generations[fd-3]){struct ss_pipe *p;if(!f||f->generation!=generations[fd-3])return ss_pipe_error(9);p=ss_pipes+f->pipe;readable=!f->writer&&(p->count||!p->writer);writable=f->writer&&(!p->reader||p->count<SS_PIPE_CAPACITY);}
   else if(fd==1||fd==2)writable=1;
#ifdef SS_COMPAT_FS
   else{int mode=fs_descriptor_mode((int)fd);if(mode<0)return ss_pipe_error(9);readable=mode!=1;writable=mode!=0;}
#endif
   if(readable&&(desired[0][fd>>5]&(1u<<(fd&31)))){ready[0][fd>>5]|=1u<<(fd&31);count++;}if(writable&&(desired[1][fd>>5]&(1u<<(fd&31)))){ready[1][fd>>5]|=1u<<(fd&31);count++;}
  }
  if(count||(timeout&&clock_nanoseconds()-start>=duration))break;sched_yield();
 }
 for(i=0;i<3;i++)if(sets[i]&&words){if(!ss_user_writable((u32)sets[i],words*4))return ss_pipe_error(14);memcpy(sets[i],ready[i],words*4);}return (int)count;
}
