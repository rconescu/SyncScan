/* Independent private filesystem ABI, never a vendor sysroot. */
#include <sys/stat.h>
#include <unistd.h>
#include <fcntl.h>
#include <errno.h>
#include <stdio.h>
#include <time.h>
static ptrdiff_t fs_write(int,const void *,size_t);
int ss_fs_format_owned(void);
int ss_fs_shutdown(void);
unsigned ss_fs_programmed_sectors(void);
