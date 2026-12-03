#include "virtual_vehicle.h"
#include "syncscan/protocol.h"
#include <string.h>

int ss_virtual_route(ss_virtual_vehicle *v, size_t module, int network) {
    if (!v || module>=ss_definitions.modules_count || !(v->modules & (1u<<module)) ||
        network<0 || network>3 || ss_definitions.modules[module].network_index!=network) return SS_ERROR;
    v->selected_module=module; return SS_COMPLETE;
}

int ss_virtual_exchange(void *context, const uint8_t *request, size_t size,
                        uint8_t *response, size_t capacity, size_t *written) {
    ss_virtual_vehicle *v = (ss_virtual_vehicle *)context;
    uint8_t frame[8] = {0};
    ss_isotp receive;
    unsigned value, pid; size_t i, length;
    if (!v || !request || !response || !written || size != 2 || request[0] != 1) return SS_ERROR;
    v->exchanges++;
    if (v->selected_module>=ss_definitions.modules_count || !(v->modules & (1u<<v->selected_module))) return SS_ERROR;
    v->network_exchanges[ss_definitions.modules[v->selected_module].network_index]++;
    if (v->scenario == SS_TIMEOUT) return SS_EXPIRED;
    if (v->scenario == SS_DISCONNECT || v->scenario == SS_IGNITION_OFF) return SS_ERROR;
    pid = request[1];
    for (i=0; i<ss_definitions.pids_count; i++)
        if (ss_definitions.pids[i].pid == pid && (v->pids & (1u<<i)) && ss_definitions.pids[i].module==v->selected_module) break;
    if (i == ss_definitions.pids_count) return SS_ERROR;
    frame[1] = 0x41; frame[2] = (uint8_t)pid; length = 3;
    switch (pid) {
    case 12:
        value = (v->scenario == SS_DRIVING ? 1600 + v->tick%20*50 : 780 + v->tick%10*12)*4;
        frame[3]=(uint8_t)(value>>8); frame[4]=(uint8_t)value; length=4; break;
    case 13: frame[3]=(uint8_t)(v->scenario == SS_DRIVING ? 50+v->tick%15 : 0); break;
    case 5: frame[3]=(uint8_t)(128+v->tick%4); break;
    case 66: value=v->scenario == SS_LOW_VOLTAGE ? 11500 : 13800;
        frame[3]=(uint8_t)(value>>8); frame[4]=(uint8_t)value; length=4; break;
    default: return SS_ERROR;
    }
    frame[0]=(uint8_t)length;
    if (v->scenario == SS_MALFORMED) frame[0]=7;
    ss_isotp_reset(&receive);
    if (ss_isotp_feed(&receive, frame, length+1, (uint64_t)v->tick*1000) != SS_COMPLETE || receive.received>capacity) return SS_ERROR;
    memcpy(response, receive.data, receive.received); *written=receive.received;
    return SS_COMPLETE;
}
