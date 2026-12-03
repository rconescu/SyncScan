#include "syncscan/platform.h"
ss_platform ss_qnx_platform(void) {
    ss_platform p=ss_portable_platform(0);
    /* uname is observation only. A discovered shared object is not a renderer,
     * touchscreen implementation, diagnostic provider or qualification receipt. */
    p.environment.graphics_adapter="unqualified-QNX-renderer";
    return p;
}
