/* Own bounded Linux reference input qualification, never QNX/APIM evidence. */
#include <linux/input.h>
#include <fcntl.h>
#include <sys/ioctl.h>
#include <poll.h>
#include <stdio.h>
#include <string.h>
#include <time.h>
#include <unistd.h>
int main(void){int fd=-1,i,down=0,up=0,x=-1,y=-1;char path[64],name[128];struct timespec start,now;
 for(i=0;i<8;i++){snprintf(path,sizeof(path),"/dev/input/event%d",i);fd=open(path,O_RDONLY|O_NONBLOCK);if(fd<0)continue;memset(name,0,sizeof(name));if(ioctl(fd,EVIOCGNAME(sizeof(name)),name)>=0&&strstr(name,"QEMU USB Tablet"))break;close(fd);fd=-1;}
 if(fd<0){puts("SS_INPUT_UNAVAILABLE");return 1;}
 puts("SS_INPUT_READY");fflush(stdout);clock_gettime(CLOCK_MONOTONIC,&start);
 for(;;){struct input_event e[16];struct pollfd p={fd,POLLIN,0};ssize_t n;clock_gettime(CLOCK_MONOTONIC,&now);if(now.tv_sec-start.tv_sec>6)break;
  if(poll(&p,1,100)<=0)continue;n=read(fd,e,sizeof(e));if(n<0)continue;
  for(i=0;i<n/(ssize_t)sizeof(e[0]);i++){if(e[i].type==EV_ABS&&e[i].code==ABS_X)x=e[i].value;if(e[i].type==EV_ABS&&e[i].code==ABS_Y)y=e[i].value;
   if(e[i].type==EV_KEY&&(e[i].code==BTN_LEFT||e[i].code==BTN_TOUCH)){if(e[i].value==1&&!down){down=1;puts("SS_INPUT_DOWN");fflush(stdout);}if(e[i].value==0&&down)up=1;}}
  if(down&&up&&x>=16000&&x<=17000&&y>=16000&&y<=17000){printf("SS_INPUT_PASS x=%d y=%d down=1 up=1\n",x,y);close(fd);return 0;}}
 printf("SS_INPUT_FAILED x=%d y=%d down=%d up=%d\n",x,y,down,up);close(fd);return 2;
}
