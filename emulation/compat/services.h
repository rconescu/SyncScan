/* Independently declared interface subset. Not a vendor header or SDK.
 * Opaque handles and prototypes from public Screen documentation. Numeric
 * interfaces are publicly documented; used numeric selectors are corroborated
 * against the retained reference Qt binaries. The thread/process
 * ABI and real /dev/screen wire protocol are not claimed compatible here. */
#ifndef SS_COMPAT_SERVICES_H
#define SS_COMPAT_SERVICES_H
typedef void *screen_context_t;
int screen_create_context(screen_context_t *, int);
int screen_destroy_context(screen_context_t);
typedef void *screen_display_t;
enum {SCREEN_PROPERTY_DISPLAY_COUNT=59,SCREEN_PROPERTY_DISPLAYS=60,SCREEN_PROPERTY_ROTATION=38,SCREEN_PROPERTY_ID_STRING=20,SCREEN_PROPERTY_PHYSICAL_SIZE=69,SCREEN_PROPERTY_MODE=90};
int screen_get_context_property_iv(screen_context_t,int,int *);
int screen_get_context_property_pv(screen_context_t,int,void **);
int screen_get_display_property_iv(screen_display_t,int,int *);
int screen_get_display_property_cv(screen_display_t,int,int,char *);
int screen_get_display_property_pv(screen_display_t,int,void **);
typedef void *screen_window_t;
typedef void *screen_buffer_t;
typedef void *screen_event_t;
enum {SCREEN_PROPERTY_TYPE=47,SCREEN_PROPERTY_POSITION=35,SCREEN_PROPERTY_BUTTONS=6,
 SCREEN_EVENT_NONE=0,SCREEN_EVENT_POINTER=6,SCREEN_EVENT_KEYBOARD=7,SCREEN_EVENT_USER=8};
int screen_create_event(screen_event_t *);
int screen_destroy_event(screen_event_t);
int screen_get_event(screen_context_t,screen_event_t,__UINT64_TYPE__);
int screen_get_event_property_iv(screen_event_t,int,int *);
int screen_get_event_property_pv(screen_event_t,int,void **);
enum {SCREEN_PROPERTY_SOURCE_POSITION=41,SCREEN_PROPERTY_MOUSE_WHEEL=94,SCREEN_PROPERTY_WINDOW=52};
int screen_set_event_property_iv(screen_event_t,int,const int *);
int screen_send_event(screen_context_t,screen_event_t,int);
int getpid(void);
__UINT64_TYPE__ ss_compat_milliseconds(void);
enum {SCREEN_PROPERTY_BUFFER_SIZE=5,SCREEN_PROPERTY_FORMAT=14,SCREEN_PROPERTY_POINTER=34,
 SCREEN_PROPERTY_RENDER_BUFFERS=37,SCREEN_PROPERTY_SIZE=40,SCREEN_PROPERTY_SOURCE_SIZE=42,
 SCREEN_PROPERTY_STRIDE=44,SCREEN_PROPERTY_USAGE=48,SCREEN_PROPERTY_VISIBLE=51};
enum {SCREEN_FORMAT_RGBX8888=9,SCREEN_USAGE_READ=2,SCREEN_USAGE_WRITE=4};
int screen_create_window(screen_window_t *,screen_context_t);
int screen_create_window_group(screen_window_t,const char *);
int screen_get_window_property_cv(screen_window_t,int,int,char *);
enum {SCREEN_PROPERTY_GROUP=18,SCREEN_PROPERTY_ALPHA_MODE=1,SCREEN_PROPERTY_GLOBAL_ALPHA=16,SCREEN_PROPERTY_SWAP_INTERVAL=45,SCREEN_PROPERTY_DISPLAY=11,SCREEN_PROPERTY_ZORDER=54,SCREEN_PROPERTY_RENDER_BUFFER_COUNT=53,SCREEN_PROPERTY_TRANSPARENCY=46};
int screen_set_window_property_pv(screen_window_t,int,void **);
int screen_destroy_window(screen_window_t);
int screen_set_window_property_iv(screen_window_t,int,const int *);
int screen_get_window_property_iv(screen_window_t,int,int *);
int screen_create_window_buffers(screen_window_t,int);
int screen_get_window_property_pv(screen_window_t,int,void **);
int screen_get_buffer_property_pv(screen_buffer_t,int,void **);
int screen_get_buffer_property_iv(screen_buffer_t,int,int *);
int screen_post_window(screen_window_t,screen_buffer_t,int,const int *,int);
int screen_flush_context(screen_context_t,int);
int screen_fill(screen_context_t,screen_buffer_t,const int *);
int screen_blit(screen_context_t,screen_buffer_t,screen_buffer_t,const int *);
int screen_flush_blits(screen_context_t,int);
unsigned delay(unsigned);
int *__get_errno_ptr(void);
/* Independently declared ARM32 timing subset. Retained Qt's QElapsedTimer
 * uses id2 and two32-bit fields. No vendor header or full process ABI claim. */
struct ss_timespec {__UINT32_TYPE__ tv_sec;__INT32_TYPE__ tv_nsec;};
int clock_gettime(int,struct ss_timespec *);
int clock_getres(int,struct ss_timespec *);
int nanosleep(const struct ss_timespec *,struct ss_timespec *);
#endif
