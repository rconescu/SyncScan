#ifndef SYNCSCAN_OBDLINK_H
#define SYNCSCAN_OBDLINK_H
#include <stddef.h>
#include <stdint.h>
#include "syncscan/safety.h"
/* Portable original-MX contract only. This module owns no Bluetooth, serial,
 * sockets or physical provider. Every byte-producing entry rejects live modes. */
#define SS_MX_BUFFER 2048u
#define SS_MX_PAYLOAD 256u
#define SS_MX_FORMAT_READY 31u
#define SS_MX_MIN_INTERVAL_MS 200u
#define SS_MX_PID_INTERVAL_MS 500u

enum ss_mx_command {
    SS_MX_HARDWARE=1, SS_MX_FIRMWARE, SS_MX_ELM_VERSION,
    SS_MX_ECHO_OFF, SS_MX_LINEFEEDS_OFF, SS_MX_SPACES_ON,
    SS_MX_HEADERS_OFF, SS_MX_BOUND_TIMEOUT,
    SS_MX_HS11, SS_MX_HS29, SS_MX_MS11, SS_MX_MS29,
    SS_MX_REPORT_NETWORK, SS_MX_READ_PID, SS_MX_READ_VIN
};
enum ss_mx_status {
    SS_MX_ERROR=-1, SS_MX_MORE=0, SS_MX_COMPLETE=1,
    SS_MX_RATE_LIMIT=-2, SS_MX_TIMEOUT=-3, SS_MX_DISCONNECTED=-4,
    SS_MX_NO_DATA=-5, SS_MX_UNSUPPORTED=-6, SS_MX_BUFFER_FULL=-7,
    SS_MX_BUS_ERROR=-8, SS_MX_NOT_READY=-9, SS_MX_MALFORMED=-10
};
typedef struct {
    int status, command;
    uint8_t payload[SS_MX_PAYLOAD];
    size_t payload_size;
    char hardware[64], firmware[64];
    unsigned reported_network;
} ss_mx_result;
typedef struct {
    int mode, connected, prompt_seen, busy, failed, original_mx;
    unsigned format_ready, selected_network, confirmed_network, observed_presets;
    int pending;
    uint8_t pending_pid, seen_pid[256];
    uint64_t last_pid_ms[256], last_start_ms, last_event_ms, deadline_ms;
    int command_seen;
    char command_text[24], buffer[SS_MX_BUFFER+1];
    size_t size;
    ss_mx_result result;
} ss_mx;
/* Fresh virtual connection always discards previous identity/protocol evidence.
 * A startup prompt must be received before the first command. */
int ss_mx_connect(ss_mx *, int mode, uint64_t now_ms);
void ss_mx_disconnect(ss_mx *);
/* Exactly one pending command. No string command, arbitrary header, firmware,
 * write routine, automatic scan or empty-CR repeat facility is exposed.
 * READ_PID arguments use the existing shared read allowlist. */
int ss_mx_begin(ss_mx *, int command, uint8_t pid, uint64_t now_ms,
                unsigned timeout_ms, char *, size_t, size_t *written);
/* Incremental ASCII response. Accepts CR/LF split boundaries and optional exact
 * command echo, rejects ambiguous multi-ECU/headered output and trailing data. */
int ss_mx_feed(ss_mx *, const char *, size_t, uint64_t now_ms);
int ss_mx_tick(ss_mx *, uint64_t now_ms);
/* Nonzero only for observed successful preset selection, not physical support. */
int ss_mx_observed_preset(const ss_mx *, unsigned preset);
/* FFI helpers preserve the opaque state boundary; no arbitrary I/O callback. */
size_t ss_mx_state_size(void);
int ss_mx_result_copy(const ss_mx *, ss_mx_result *);
#endif
