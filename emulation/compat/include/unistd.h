#ifndef SS_COMPAT_UNISTD_H
#define SS_COMPAT_UNISTD_H
#include <sys/types.h>
#define STDIN_FILENO 0
void _exit(int) __attribute__((noreturn));
ssize_t read(int,void *,size_t);
ssize_t write(int,const void *,size_t);
int close(int);
int fsync(int);
off_t lseek(int,off_t,int);
int unlinkat(int,const char *,int);
int renameat(int,const char *,int,const char *);
uid_t getuid(void);
#endif
