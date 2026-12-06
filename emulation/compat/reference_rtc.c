/* Independent reference UTC clock. Host supplies actual UTC at launch in a
 * versioned16-byte seed descriptor; the ARM architectural counter advances it.
 * This is not an APIM RTC device, secure time, host clock adjustment service or
 * physical time measurement. No network, writable host clock or fake epoch.
 * The retained Qt5.6.3 QDateTime code actually reads32-bit sec/usec at0/+4. */
static unsigned ss_rtc_available;static uint64_t ss_rtc_epoch_ns,ss_rtc_counter_ns;
static void ss_reference_rtc_initialize(void){const volatile u32 *p=(const volatile u32 *)0x81fff400;
 if(!p[0])return;
 if(p[0]!=0x31544352u||p[1]!=1||p[2]<946684800u||p[2]>2147483647u||p[3]>=1000000u)fail("invalid reference UTC clock descriptor");
 ss_rtc_epoch_ns=(uint64_t)p[2]*1000000000u+(uint64_t)p[3]*1000u;ss_rtc_counter_ns=clock_nanoseconds();ss_rtc_available=1;
 text("SS_REFERENCE_HOST_SEEDED_UTC_ARCH_COUNTER_CLOCK\n");
}
int gettimeofday(void *value,void *timezone){uint64_t ns,sec;u32 *p=value;
 if(timezone)return service_fail(48);
 if(!ss_rtc_available)return service_fail(89);
 if(!p||((u32)p&3)||!ss_user_writable((u32)p,8))return service_fail(14);
 ns=ss_rtc_epoch_ns+(clock_nanoseconds()-ss_rtc_counter_ns);sec=ss_udivrem(ns,1000000000u,0);
 if(sec>2147483647u)return service_fail(79);
 p[0]=(u32)sec;p[1]=(u32)ss_udivrem(ns-sec*1000000000u,1000,0);return 0;
}
#ifdef SS_COMPAT_QML_API
/* Native ARM32 time storage is checked independently of newlib's time_t.
 * Same actual UTC seed/counter as gettimeofday, no monotonic-as-epoch shortcut. */
static long ss_reference_time(void *value){uint64_t seconds;
 if(!ss_rtc_available){service_fail(89);return -1;}
 seconds=ss_udivrem(ss_rtc_epoch_ns+clock_nanoseconds()-ss_rtc_counter_ns,1000000000u,0);
 if(seconds>2147483647u){service_fail(79);return -1;}
 if(value){if(((u32)value&3)||!ss_user_writable((u32)value,4)){service_fail(14);return -1;}*(u32 *)value=(u32)seconds;}
 return (long)seconds;
}
#endif
