#ifndef SYNCSCAN_VIRTUAL_VEHICLE_H
#define SYNCSCAN_VIRTUAL_VEHICLE_H
#include "syncscan/application.h"
typedef struct {
    unsigned tick, exchanges;
    int scenario;
    unsigned modules, pids;
    size_t selected_module;
    unsigned network_exchanges[4];
} ss_virtual_vehicle;
int ss_virtual_route(ss_virtual_vehicle *, size_t module, int network);
int ss_virtual_exchange(void *, const uint8_t *, size_t, uint8_t *, size_t, size_t *);
#endif
