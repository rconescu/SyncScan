/* Native QNX link experiment, NOT a deployable application entry point.
 * Public libc interfaces: QNX Library Reference write() and _exit().
 * No SDK headers, imported startup code or firmware implementation is copied.
 * The nonstandard entry deliberately does not pretend to replace crt1/libc
 * initialization. Execution must wait for an authorized matching runtime/CRT.
 */
#if !defined(__QNXNTO__) || !defined(__arm__) || !defined(__ARMEL__)
#error Requires the real little-endian ARM/QNX target compiler
#endif
typedef __SIZE_TYPE__ ss_probe_size;
typedef __PTRDIFF_TYPE__ ss_probe_signed_size;
typedef char ss_probe_pointer_width[sizeof(void *) == 4 ? 1 : -1];
extern ss_probe_signed_size write(int, const void *, ss_probe_size);
extern void _exit(int) __attribute__((noreturn));

void syncscan_link_entry(void)
{
    static const char message[] = "SyncScan native QNX link probe\n";
    ss_probe_signed_size n = write(1, message, sizeof(message) - 1);
    _exit(n == (ss_probe_signed_size)(sizeof(message) - 1) ? 0 : 1);
}
