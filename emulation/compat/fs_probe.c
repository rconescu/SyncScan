/* Actual private-ABI file operations on owned virtual storage. Not QNX or
 * APIM filesystem qualification. No stock paths or owner vehicle data. */
#include <unistd.h>
#include <fcntl.h>
#include <sys/stat.h>
#include <errno.h>
#include <stdint.h>
#include <string.h>
#include <stdio.h>
#define SAY(s) write(1,s,sizeof(s)-1)
int main(void){
 int root,dir,file,readonly;uint32_t counter=0,readback=0;struct stat st;
 root=open("/",O_RDONLY|O_DIRECTORY);if(root<0){SAY("SS_FS_ROOT_UNAVAILABLE\n");return 9;}
 if(mkdirat(root,"state",0700)<0&&errno!=EEXIST)return 10;
 dir=openat(root,"state",O_RDONLY|O_DIRECTORY|O_NOFOLLOW);if(dir<0)return 11;
 file=openat(dir,"count.bin",O_CREAT|O_RDWR|O_NOFOLLOW,0600);if(file<0)return 12;
 {ssize_t n=read(file,&counter,sizeof(counter));if(n<0||(n&&n!=sizeof(counter))||counter>1000)return 13;}
 counter++;if(lseek(file,0,SEEK_SET)!=0||write(file,&counter,sizeof(counter))!=sizeof(counter)||fsync(file)||fstat(file,&st)||!S_ISREG(st.st_mode)||st.st_size!=4||st.st_uid!=getuid()||st.st_nlink!=1)return 14;
 if(lseek(file,0,SEEK_SET)||read(file,&readback,4)!=4||readback!=counter||close(file))return 15;
 if(openat(dir,"count.bin",O_CREAT|O_EXCL|O_WRONLY,0600)!=-1||errno!=EEXIST)return 16;
 readonly=openat(dir,"count.bin",O_RDONLY|O_NOFOLLOW);if(readonly<0||write(readonly,&counter,4)!=-1||errno!=EBADF)return 17;
 if(openat(dir,"../escape",O_RDONLY)!=-1)return 18;
 if(close(readonly)||fsync(dir)||close(dir)||close(root))return 19;
 SAY("SS_FS_ACTUAL_WRITE_SYNC_READBACK_AND_REFUSALS_PASS\n");
 {char line[64];int n=snprintf(line,sizeof(line),"SS_FS_BOOT_COUNTER=%u\n",(unsigned)counter);if(n>0&&(size_t)n<sizeof(line))write(1,line,n);}
 return 0;
}
