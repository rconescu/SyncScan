/* Independent compatibility-lab configuration, not a target SDK. */
#ifndef SDL_config_h_
#define SDL_config_h_
#include "SDL_platform.h"
#define HAVE_STDARG_H 1
#define HAVE_STDDEF_H 1
#define HAVE_STDINT_H 1
#define HAVE_MALLOC 1
#define HAVE_CALLOC 1
#define HAVE_REALLOC 1
#define HAVE_FREE 1
#define HAVE_GCC_SYNC_LOCK_TEST_AND_SET 1
#define SDL_AUDIO_DISABLED 1
#define SDL_JOYSTICK_DISABLED 1
#define SDL_HAPTIC_DISABLED 1
#define SDL_HIDAPI_DISABLED 1
#define SDL_SENSOR_DISABLED 1
#define SDL_LOADSO_DISABLED 1
#define SDL_THREADS_DISABLED 1
#define SDL_TIMERS_DISABLED 1
#define SDL_FILESYSTEM_DUMMY 1
#define SDL_VIDEO_DRIVER_QNX 1
#define SDL_VIDEO_RENDER_SW 1
#define SDL_POWER_DISABLED 1
#define SDL_DYNAPI_DISABLED 1
#define SDL_ASSEMBLY_DISABLED 1
#endif
