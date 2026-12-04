#ifndef SYNCSCAN_RUNTIME_H
#define SYNCSCAN_RUNTIME_H
#include "syncscan/platform.h"
/* Radio networking is absent, not a user preference. No automatic fallback. */
#ifndef SYNCSCAN_RADIO_INTERNET
#define SYNCSCAN_RADIO_INTERNET 0
#endif
#if SYNCSCAN_RADIO_INTERNET != 0
#error Radio internet requires a separately reviewed architecture/build boundary
#endif
#define SS_RUNTIME_NOTICE 160
#define SS_RUNTIME_STATE 24
struct ss_runtime;
typedef struct {
 void *context;
 int (*startup)(void *);
 int (*registration)(void *);
 int (*notification)(void *,const char *);
 int (*save)(void *,const uint8_t *,size_t);
 int (*shutdown)(void *);
} ss_runtime_hooks;
typedef struct ss_runtime {
 ss_app *app; ss_platform platform; ss_runtime_hooks hooks;
 unsigned width,height,profile_tag,menu,dashboard,night;
 unsigned renders,releases,notifications; uint64_t last_notice;
 int started,registered,faulted,stopped,noticed;
} ss_runtime;
int ss_runtime_boot(ss_runtime *,ss_app *,ss_platform,ss_runtime_hooks,unsigned,unsigned,unsigned);
int ss_runtime_render(ss_runtime *);
int ss_runtime_menu(ss_runtime *,unsigned);
int ss_runtime_touch(ss_runtime *,unsigned,unsigned);
int ss_runtime_notify(ss_runtime *,const char *,uint64_t);
int ss_runtime_save(ss_runtime *);
/* UI callers cannot bypass the shared vehicle-state guard by setting a layout
 * or changing presentation preferences through a direct backend call. */
int ss_runtime_preferences(ss_runtime *,unsigned dashboard,unsigned night);
int ss_runtime_restore(ss_runtime *,const uint8_t *,size_t);
int ss_runtime_stop(ss_runtime *);
int ss_runtime_internet_enabled(void);
int ss_endurance_run(ss_app *,unsigned);
#endif
