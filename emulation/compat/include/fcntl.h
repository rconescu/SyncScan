#ifndef SS_COMPAT_FCNTL_H
#define SS_COMPAT_FCNTL_H
#include <sys/types.h>
/* Private flag layout, no claim of vendor ABI equivalence. */
#define O_RDONLY 0
#define O_WRONLY 1
#define O_RDWR 2
#define O_CREAT 4
#define O_EXCL 8
#define O_DIRECTORY 16
#define O_NOFOLLOW 32
#define O_APPEND 64
#define O_NONBLOCK 128
#define O_TRUNC 256
#define F_GETFL 1
#define F_SETFL 2
#define F_SETLK 3
#define F_WRLCK 1
#define AT_SYMLINK_NOFOLLOW 1
#define SEEK_SET 0
struct flock {int l_type,l_whence;off_t l_start,l_len;};
int open(const char *,int,...);
int openat(int,const char *,int,...);
int fcntl(int,int,...);
#endif
