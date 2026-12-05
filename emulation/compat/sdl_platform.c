/* Independently implemented SDL single-execution-context platform. Actual
 * architectural clocks and bounded delay; no QNX scheduler/thread claim. */
#include "SDL_internal.h"
#include "SDL.h"
#include "timer/SDL_timer_c.h"
extern unsigned delay(unsigned);
extern unsigned long long ss_compat_milliseconds(void);
static Uint64 epoch;static SDL_bool ticks_ready;
void SDL_TicksInit(void){if(!ticks_ready){epoch=ss_compat_milliseconds();ticks_ready=SDL_TRUE;}}
void SDL_TicksQuit(void){epoch=0;ticks_ready=SDL_FALSE;}
/* SDL_TIMERS_DISABLED skips SDL_InitMainThread's timer initialization. Ticks
 * still have to start lazily, relative to this application rather than the
 * previous process/VM uptime. No worker thread or manufactured clock needed. */
Uint64 SDL_GetTicks64(void){if(!ticks_ready)SDL_TicksInit();return ss_compat_milliseconds()-epoch;}
Uint32 SDL_GetTicks(void){return (Uint32)SDL_GetTicks64();}
Uint64 SDL_GetPerformanceCounter(void){return ss_compat_milliseconds();}
Uint64 SDL_GetPerformanceFrequency(void){return 1000;}
void SDL_Delay(Uint32 ms){while(ms){unsigned part=ms>1000?1000:ms;if(delay(part))break;ms-=part;}}
struct SDL_mutex {unsigned depth;};
SDL_mutex *SDL_CreateMutex(void){return SDL_calloc(1,sizeof(SDL_mutex));}
int SDL_LockMutex(SDL_mutex *m){if(!m||m->depth==~0u)return SDL_SetError("Invalid single-context lock");m->depth++;return 0;}
int SDL_TryLockMutex(SDL_mutex *m){return SDL_LockMutex(m);}
int SDL_UnlockMutex(SDL_mutex *m){if(!m||!m->depth)return SDL_SetError("Lock not held");m->depth--;return 0;}
void SDL_DestroyMutex(SDL_mutex *m){if(m&&m->depth){SDL_SetError("Lock still held");return;}SDL_free(m);}
