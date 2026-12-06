/* Independently implemented native timezone boundary. Observed libc metadata
 * sizes: timezone4, daylight4, tzname8; public POSIX interfaces define meanings.
 * Actual free newlib tzset performs initialization in its private empty guest
 * environment. This reference is GMT, never the Mac/APIM's geographical zone.
 */
static long ss_native_timezone;
static int ss_native_daylight;
static char ss_native_gmt[]="GMT";
static const char *ss_native_tzname[2]={ss_native_gmt,ss_native_gmt};
static void ss_native_tzset(void);
/* Public QNX6.5 SP1 tm declaration includes the two documented extensions.
 * Primitive-value conversion below deliberately avoids newlib's tm layout. */
struct ss_native_tm {int sec,min,hour,mday,mon,year,wday,yday,isdst;long gmtoff;const char *zone;};
typedef char ss_native_tm_size[(sizeof(struct ss_native_tm)==44)?1:-1];
static struct ss_native_tm *ss_native_calendar(const u32 *,struct ss_native_tm *,int);
static struct ss_native_tm *ss_native_localtime_r(const u32 *,struct ss_native_tm *);
static struct ss_native_tm *ss_native_gmtime_r(const u32 *,struct ss_native_tm *);
static long ss_native_mktime(struct ss_native_tm *);
