#ifndef SYNCSCAN_PROTOCOL_H
#define SYNCSCAN_PROTOCOL_H
#include <stddef.h>
#include <stdint.h>

#define SS_ISOTP_MAX 4095u
/* Receive-side Classical CAN ISO-TP only. No flow-control transmission.
 * One state per (bus, source, destination); caller owns routing/time units. */
typedef struct {
    uint8_t data[SS_ISOTP_MAX];
    size_t expected, received;
    uint8_t next_sequence;
    int active;
    uint64_t last_ms;
} ss_isotp;
enum { SS_ERROR=-1, SS_MORE=0, SS_COMPLETE=1, SS_EXPIRED=-2 };
void ss_isotp_reset(ss_isotp *state);
int ss_isotp_feed(ss_isotp *state, const uint8_t *frame, size_t size, uint64_t now_ms);
/* Exact service/PID allowlist for future qualified live reads; does not grant
 * transport permission. Service 01 subset and 09 VIN only. */
int ss_request_allowed(const uint8_t *request, size_t size);
/* Raw single ECU payload, no ELM headers, no ISO-TP framing. */
int ss_pid_decode(const uint8_t *payload, size_t size, double *value);
int ss_dtc_format(uint8_t high, uint8_t low, char *out, size_t capacity);
/* Adapter-local identity/readback only. No ATZ, ATSP, STP, pairing or CAN TX. */
int ss_elm_metadata_allowed(const char *command);
/* Positive response, pending negative response, rejected, or malformed. */
int ss_uds_response(uint8_t requested_service, const uint8_t *payload, size_t size);
#endif
