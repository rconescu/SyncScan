#define _GNU_SOURCE
#include <linux/filter.h>
#include <linux/seccomp.h>
#include <linux/audit.h>
#include <sys/prctl.h>
#include <sys/syscall.h>
#include <sys/socket.h>
#include <sys/wait.h>
#include <sys/resource.h>
#include <sys/stat.h>
#include <errno.h>
#include <signal.h>
#include <stddef.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <unistd.h>
/* Reference Linux qualification only. SIGSYS makes an attempted network syscall
 * a failing test, rather than quietly returning plausible offline data. */
static int restrict_network(void){
 struct sock_filter filter[]={
  BPF_STMT(BPF_LD|BPF_W|BPF_ABS,offsetof(struct seccomp_data,arch)),
  BPF_JUMP(BPF_JMP|BPF_JEQ|BPF_K,AUDIT_ARCH_ARM,1,0),BPF_STMT(BPF_RET|BPF_K,SECCOMP_RET_KILL_PROCESS),
  BPF_STMT(BPF_LD|BPF_W|BPF_ABS,offsetof(struct seccomp_data,nr)),
#define DENY(n) BPF_JUMP(BPF_JMP|BPF_JEQ|BPF_K,n,0,1),BPF_STMT(BPF_RET|BPF_K,SECCOMP_RET_KILL_PROCESS)
  DENY(__NR_socket),DENY(__NR_connect),DENY(__NR_sendto),DENY(__NR_sendmsg),
#ifdef __NR_socketcall
  DENY(__NR_socketcall),
#endif
#ifdef __NR_sendmmsg
  DENY(__NR_sendmmsg),
#endif
  DENY(__NR_ptrace),
  BPF_STMT(BPF_RET|BPF_K,SECCOMP_RET_ALLOW)
 };
 struct sock_fprog p={(unsigned short)(sizeof(filter)/sizeof(filter[0])),filter};
 return prctl(PR_SET_NO_NEW_PRIVS,1,0,0,0)||prctl(PR_SET_SECCOMP,SECCOMP_MODE_FILTER,&p);
}
static volatile sig_atomic_t owned_child=0,deadline_fired=0;
static void deadline(int signal_number){(void)signal_number;deadline_fired=1;if(owned_child>0)kill(-(pid_t)owned_child,SIGKILL);}
int main(int argc,char **argv){
 pid_t child;int status,first=1,control;unsigned budget=100;struct rlimit memory={64*1024*1024,64*1024*1024},files={32,32},core={0,0};
 if(argc>3&&!strcmp(argv[1],"--budget")){char *end;unsigned long value;errno=0;value=strtoul(argv[2],&end,10);if(errno||!*argv[2]||*end||value<1||value>900)return 64;budget=(unsigned)value;first=3;}
 if(argc<=first)return 64;
 control=argc-first==1&&!strcmp(argv[first],"--control");
 child=fork();if(child<0)return 65;
 if(child==0){unsigned descriptor;struct stat info;
  (void)setpgid(0,0);if(prctl(PR_SET_PDEATHSIG,SIGKILL)||getppid()==1)_exit(70);
  for(descriptor=0;descriptor<3;descriptor++)if(fstat((int)descriptor,&info)||S_ISSOCK(info.st_mode))_exit(70);
#ifdef __NR_close_range
  if(syscall(__NR_close_range,3U,~0U,0U))_exit(70);
#else
  for(descriptor=3;descriptor<65536;descriptor++)close((int)descriptor);
#endif
  if(setrlimit(RLIMIT_AS,&memory)||setrlimit(RLIMIT_NOFILE,&files)||setrlimit(RLIMIT_CORE,&core)||restrict_network())_exit(70);
  if(control){(void)socket(AF_INET,SOCK_STREAM,0);_exit(71);}execv(argv[first],argv+first);_exit(72);
 }
 (void)setpgid(child,child);owned_child=(sig_atomic_t)child;
 {struct sigaction action;memset(&action,0,sizeof(action));action.sa_handler=deadline;sigemptyset(&action.sa_mask);if(sigaction(SIGALRM,&action,NULL)){kill(-child,SIGKILL);waitpid(child,&status,0);return 73;}}
 alarm(budget);while(waitpid(child,&status,0)!=child){if(errno!=EINTR){kill(-child,SIGKILL);return 73;}}
 alarm(0);owned_child=0;
 if(deadline_fired&&WIFSIGNALED(status)&&WTERMSIG(status)==SIGKILL)fprintf(stderr,"SSLAB_DEADLINE_VERIFIED\n");
 if(control){if(!WIFSIGNALED(status)||WTERMSIG(status)!=SIGSYS)return 74;puts("SSLAB_OFFLINE_GUARD_VERIFIED");return 0;}
 if(!WIFEXITED(status)||WEXITSTATUS(status))return 75;
 return 0;
}
