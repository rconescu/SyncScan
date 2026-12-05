/* Independent reference descriptor ABI, not a vendor SDK/header. The bitmap
 * uses32-bit words; timeval has two32-bit signed fields. Numeric fcntl flags
 * match the existing private filesystem profile, not asserted native QNX. */
#ifndef SS_PIPES_API_H
#define SS_PIPES_API_H
enum {SS_F_GETFL=1,SS_F_SETFL=2,SS_F_GETFD=4,SS_F_SETFD=5,
 SS_O_NONBLOCK=128,SS_FD_CLOEXEC=1};
struct ss_timeval {int seconds,microseconds;};
int pipe(int *);
int select(int,unsigned *,unsigned *,unsigned *,struct ss_timeval *);
#endif
