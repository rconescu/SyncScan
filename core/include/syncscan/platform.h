#ifndef SYNCSCAN_PLATFORM_H
#define SYNCSCAN_PLATFORM_H
#include "syncscan/application.h"
/* Rendering/input adapters must preserve factory display preemption. The current
 * portable renderer emits a view model; no target graphics adapter is qualified. */
typedef struct {
    ss_environment environment;
    void *context;
    int (*render)(void *, const ss_app *);
    int (*release_display)(void *);
} ss_platform;
ss_platform ss_portable_platform(int simulation);
int ss_product_main(int argc, char **argv, int simulator_product);
/* QNX adapter descriptor. Deliberately has no graphics or live transport hooks. */
ss_platform ss_qnx_platform(void);
#endif
