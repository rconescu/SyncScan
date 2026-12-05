#ifndef SS_COMPAT_STAT_H
#define SS_COMPAT_STAT_H
#include <sys/types.h>
struct stat {unsigned st_mode,st_nlink;uid_t st_uid;off_t st_size;};
#define S_IFREG 0100000
#define S_IFDIR 0040000
#define S_ISREG(m) (((m)&0170000)==S_IFREG)
#define S_ISDIR(m) (((m)&0170000)==S_IFDIR)
int fstat(int,struct stat *);
int fstatat(int,const char *,struct stat *,int);
int mkdirat(int,const char *,unsigned);
#endif
