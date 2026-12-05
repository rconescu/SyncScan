/* Actual file publication and recovery over owned virtual media. Test contents
 * are explicitly authored fixtures, never vehicle configuration or factory UI. */
#include <unistd.h>
#include <fcntl.h>
#include <errno.h>
#include <stdio.h>
#include <string.h>
extern unsigned ss_fs_programmed_sectors(void);
#ifndef SS_FS_ATOMIC_ROLE
#error Select a fixed owned qualification workload
#endif
static int blob_equal(int dir,const char *name,unsigned char tag){
 unsigned char bytes[256];unsigned offset,i;int fd=openat(dir,name,O_RDONLY|O_NOFOLLOW);if(fd<0)return 0;
 for(offset=0;offset<4096;offset+=sizeof(bytes)){
  if(read(fd,bytes,sizeof(bytes))!=sizeof(bytes)){close(fd);return 0;}
  for(i=0;i<sizeof(bytes);i++)if(bytes[i]!=(unsigned char)(tag^((offset+i)*17u))){close(fd);return 0;}}
 {unsigned char extra;if(read(fd,&extra,1)!=0){close(fd);return 0;}}return close(fd)==0;
}
static int store_blob(int dir,const char *name,unsigned char tag){
 unsigned char bytes[256];unsigned offset,i;int fd=openat(dir,name,O_CREAT|O_EXCL|O_WRONLY|O_NOFOLLOW,0600);if(fd<0)return 0;
 for(offset=0;offset<4096;offset+=sizeof(bytes)){for(i=0;i<sizeof(bytes);i++)bytes[i]=(unsigned char)(tag^((offset+i)*17u));if(write(fd,bytes,sizeof(bytes))!=sizeof(bytes)){close(fd);return 0;}}
 if(fsync(fd)){close(fd);return 0;}return close(fd)==0;
}
static int current(int dir,unsigned char *tag){
 unsigned char extra;int fd=openat(dir,"current",O_RDONLY|O_NOFOLLOW);if(fd<0)return 0;
 if(read(fd,tag,1)!=1||read(fd,&extra,1)!=0){close(fd);return 0;}return close(fd)==0;
}
static int publish(int dir,unsigned char tag){
 int fd=openat(dir,".current.tmp",O_CREAT|O_EXCL|O_WRONLY|O_NOFOLLOW,0600);if(fd<0)return 0;
 if(write(fd,&tag,1)!=1||fsync(fd)){close(fd);return 0;}if(close(fd))return 0;
 return renameat(dir,".current.tmp",dir,"current")==0&&fsync(dir)==0;
}
int main(void){
 int root,dir;unsigned char tag=0;char report[128];int n;
 root=open("/",O_RDONLY|O_DIRECTORY);if(root<0)return 30;
#if SS_FS_ATOMIC_ROLE==1
 if(mkdirat(root,"activation",0700)<0&&errno!=EEXIST)return 31;
#endif
 dir=openat(root,"activation",O_RDONLY|O_DIRECTORY|O_NOFOLLOW);if(dir<0)return 32;
#if SS_FS_ATOMIC_ROLE==1
 if(!store_blob(dir,"slot-A.bin",'A')||!publish(dir,'A'))return 33;
#elif SS_FS_ATOMIC_ROLE==2
 if(!current(dir,&tag)||tag!='A'||!blob_equal(dir,"slot-A.bin",'A'))return 34;
 if(!store_blob(dir,".next-B.tmp",'B')||renameat(dir,".next-B.tmp",dir,"slot-B.bin")||fsync(dir)||!publish(dir,'B'))return 35;
#elif SS_FS_ATOMIC_ROLE==3
 /* Read-only activation validation; unknown or incomplete state is rejected. */
#elif SS_FS_ATOMIC_ROLE==4
 /* Deliberately corrupt fixture activation through real file writes. */
 {int fd=openat(dir,"current",O_WRONLY|O_NOFOLLOW);tag='Z';if(fd<0||write(fd,&tag,1)!=1||fsync(fd)||close(fd))return 36;}
 close(dir);close(root);return 0;
#elif SS_FS_ATOMIC_ROLE==5
 if(!blob_equal(dir,"slot-A.bin",'A')||!publish(dir,'A'))return 37;
#else
#error Unsupported owned workload
#endif
 if(!current(dir,&tag)||(tag!='A'&&tag!='B')||!blob_equal(dir,tag=='A'?"slot-A.bin":"slot-B.bin",tag))return 38;
 if(close(dir)||close(root))return 39;
 n=snprintf(report,sizeof(report),"SS_FS_ATOMIC_VALID=%c SS_FS_IO_SECTORS=%u\n",tag,ss_fs_programmed_sectors());if(n>0&&(unsigned)n<sizeof(report))write(1,report,n);
 return 0;
}
