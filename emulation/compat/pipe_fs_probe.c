/* Actual private filesystem and FIFO descriptor ownership, not APIM writes. */
#include <fcntl.h>
#include <unistd.h>
#include <sys/stat.h>
#include <string.h>
#include <stdio.h>
#include <errno.h>
#include "pipes_api.h"
int main(void){int p[2],q[2],file,other,third;char text[16]={0},pipe_data[4]={0};struct stat st;unsigned ready[32]={0};struct ss_timeval poll={0,0};
 if(pipe(p)||p[0]!=3||p[1]!=4)return 1;
 file=open("/persistent",O_CREAT|O_RDWR,0600);if(file!=5)return 2;
 if(fstat(file,&st))return 3;if(!st.st_size){if(write(file,"persist1",8)!=8||fsync(file))return 4;}
 else if(st.st_size!=8)return 5;
 if(lseek(file,0,SEEK_SET)||read(file,text,8)!=8||memcmp(text,"persist1",8))return 6;
 if(write(p[1],"FIFO",4)!=4||read(p[0],pipe_data,4)!=4||memcmp(pipe_data,"FIFO",4))return 7;
 if(close(p[0]))return 8;other=open("/ephemeral",O_CREAT|O_RDWR,0600);if(other!=3)return 9;
 if(write(p[1],"X",1)!=-1||errno!=32||fstat(other,&st)||st.st_size)return 10;
 if(close(p[1])||pipe(q)||q[0]!=4||q[1]!=6)return 11;
 if(close(other)||close(file))return 12;third=open("/persistent",O_RDONLY);if(third!=3)return 13;
 ready[(unsigned)third>>5]=1u<<((unsigned)third&31);if(select(third+1,ready,0,0,&poll)!=1)return 14;
 if(close(q[1])||read(q[0],pipe_data,1)||close(q[0]))return 15;
 memset(text,0,sizeof(text));if(read(third,text,8)!=8||memcmp(text,"persist1",8)||close(third)||unlinkat(-2,"/ephemeral",0))return 16;
 puts("SS_ARM_PIPE_FILESYSTEM_DISTINCT_FDS_REUSE_REAL_STORAGE_COLD_BOOT_PASS");return 0;
}
