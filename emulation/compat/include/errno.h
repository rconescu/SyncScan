#ifndef SS_COMPAT_ERRNO_H
#define SS_COMPAT_ERRNO_H
int *__get_errno_ptr(void);
#define errno (*__get_errno_ptr())
#define EINTR 4
#define EAGAIN 11
#define EEXIST 17
#define ENOENT 2
#define ENOSYS 89
#define EBADF 9
#define EINVAL 22
#define ENOSPC 28
#define EIO 5
#define EACCES 13
#define ENOTDIR 20
#define EISDIR 21
#define EBUSY 16
#define ENAMETOOLONG 36
#endif
