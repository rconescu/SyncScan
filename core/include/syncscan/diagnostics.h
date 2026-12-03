#ifndef SYNCSCAN_DIAGNOSTICS_H
#define SYNCSCAN_DIAGNOSTICS_H
#include "syncscan/protocol.h"
#include "syncscan/assurance.h"
#include "syncscan/safety.h"
#include <stddef.h>
#include <stdint.h>

/* Portable wire data, never an operating-system CAN socket or transmit API.
 * Classical CAN only. A record is our canonical 14-byte storage representation,
 * not CAN electrical framing, arbitration, bit stuffing or a bus CRC. */
#define SS_CAN_RECORD_BYTES 14u
typedef struct { uint32_t id; uint8_t extended, remote, length, data[8]; } ss_can_frame;
int ss_can_frame_valid(const ss_can_frame *);
int ss_can_record_encode(const ss_can_frame *, uint8_t record[SS_CAN_RECORD_BYTES]);
int ss_can_record_decode(const uint8_t *, size_t, ss_can_frame *);
int ss_can_frame_matches(const ss_can_frame *, uint32_t id, int extended);

/* Classical CAN normal-addressing ISO-TP transmitter. It produces caller-owned
 * byte buffers only. It cannot access a device. Existing RX remains protocol.h.
 * Time is monotonic microseconds; N_Bs/reference silence is 1s, total <=120s.
 * These conservative lab limits are not physical Ford timing qualification. */
#define SS_ISOTP_FRAME_READY 2
#define SS_ISOTP_TX_TIMEOUT_US UINT64_C(1000000)
#define SS_ISOTP_TX_TOTAL_US UINT64_C(120000000)
enum ss_isotp_tx_phase { SS_TP_IDLE, SS_TP_FIRST, SS_TP_WAIT_FC, SS_TP_CONSECUTIVE, SS_TP_DONE, SS_TP_FAILED };
typedef struct {
    uint8_t data[SS_ISOTP_MAX]; size_t length, sent;
    uint8_t sequence, block_size, block_sent, waits;
    uint32_t stmin_us; int phase;
    uint64_t started_us, last_clock_us, last_frame_us, wait_started_us, due_us;
} ss_isotp_tx;
void ss_isotp_tx_reset(ss_isotp_tx *);
int ss_isotp_tx_begin(ss_isotp_tx *, const uint8_t *, size_t, uint64_t now_us);
int ss_isotp_tx_next(ss_isotp_tx *, uint64_t now_us, uint8_t frame[8], size_t *size);
int ss_isotp_tx_flow(ss_isotp_tx *, const uint8_t *frame, size_t, uint64_t now_us);
int ss_isotp_flow_control(unsigned flow_status, unsigned block_size, unsigned stmin, uint8_t frame[3]);
void ss_isotp_tx_disconnect(ss_isotp_tx *);

#define SS_DIAG_MAX_DTCS 64u
#define SS_DIAG_MAX_MODULES 16u
#define SS_DIAG_RATE_SLOTS 32u
#define SS_DIAG_REQUEST_BYTES 3u
#define SS_DIAG_REPLY_BYTES 1024u
#define SS_DIAG_NEGATIVE (-3)
#define SS_DIAG_UNSUPPORTED (-4)
#define SS_DIAG_DISCONNECTED (-5)

/* Only read requests from a fixed reviewed protocol subset. A valid encoded
 * request is not a physical operation registration or transport qualification.
 * Service10/11/14/27/28/2E/2F/31/34..38 and OBD04/08 never pass. */
typedef struct { uint8_t data[SS_DIAG_REQUEST_BYTES]; size_t size; } ss_diag_request;
int ss_diag_request_build(unsigned service, unsigned parameter, unsigned freeze_frame, ss_diag_request *);
int ss_diag_request_valid(const ss_diag_request *);
int ss_obd_pid_supported(const uint8_t *response, size_t, unsigned pid);
int ss_obd_value(const uint8_t *response, size_t, unsigned service,
    unsigned expected_pid, unsigned expected_frame, double *value);
int ss_obd_freeze_dtc(const uint8_t *, size_t, unsigned expected_frame, char code[6], int *present);
/* Explicit format: CAN adds a count byte; legacy pairs do not. No guessing. */
typedef struct { char code[SS_DIAG_MAX_DTCS][6]; size_t count; } ss_obd_dtcs;
int ss_obd_dtc_response(const uint8_t *, size_t, unsigned requested_service,
    int can_count_format, ss_obd_dtcs *);
typedef struct { uint32_t code; uint8_t status; } ss_uds_dtc;
typedef struct { ss_uds_dtc dtcs[SS_DIAG_MAX_DTCS]; size_t count; uint8_t available_status; } ss_uds_dtcs;
int ss_uds_dtc_response(const uint8_t *, size_t, ss_uds_dtcs *);
int ss_obd_vin(const uint8_t *, size_t, char out[18]);
int ss_uds_identifier(const uint8_t *, size_t, unsigned expected_did,
    const uint8_t **value, size_t *value_size);
int ss_diag_response_matches(const ss_diag_request *, const uint8_t *, size_t);
int ss_diag_unit_convert(double value, int quantity, int imperial, double *out);
enum ss_quantity { SS_QUANTITY_SPEED, SS_QUANTITY_TEMPERATURE, SS_QUANTITY_PRESSURE, SS_QUANTITY_VOLUME };

enum ss_diag_capability { SS_DIAG_OBD=1, SS_DIAG_UDS=2, SS_DIAG_CLASSICAL_CAN=4 };
typedef struct { uint32_t request_id, response_id; unsigned capabilities; uint8_t extended, network; } ss_diag_endpoint;
enum ss_diag_phase { SS_DIAG_IDLE, SS_DIAG_QUEUED, SS_DIAG_WAITING, SS_DIAG_DONE, SS_DIAG_FAILED };
typedef struct {
    int mode, phase, result, session_observed; ss_diag_endpoint endpoint;
    ss_diag_request request; uint64_t last_clock_ms, deadline_ms, overall_ms;
    uint32_t p2_ms, p2_star_ms; uint8_t pending_count, rate_seen;
    uint64_t last_request_ms, last_parameter_ms[SS_DIAG_RATE_SLOTS];
    uint32_t parameter_key[SS_DIAG_RATE_SLOTS]; uint8_t parameter_seen[SS_DIAG_RATE_SLOTS];
} ss_diag_client;
int ss_diag_client_init(ss_diag_client *, int mode, const ss_diag_endpoint *);
/* Session observation only: accepts a default-session50 01 timing response or
 * a62 F1 86 01 readback. No session-changing request is generated or allowed. */
int ss_diag_client_observe_default_session(ss_diag_client *, const uint8_t *, size_t);
int ss_diag_client_begin(ss_diag_client *, const ss_diag_request *, uint64_t now_ms, const ss_motion *);
/* Fresh Park/stationary safety checked again at the one-time buffer handoff. */
int ss_diag_client_take(ss_diag_client *, uint64_t now_ms, const ss_motion *, uint8_t *, size_t capacity, size_t *written);
int ss_diag_client_response(ss_diag_client *, const ss_can_frame *source,
    const uint8_t *reassembled, size_t, uint64_t now_ms);
int ss_diag_client_poll(ss_diag_client *, uint64_t now_ms);
void ss_diag_client_disconnect(ss_diag_client *);

/* Only explicitly configured endpoints can be observed. No ranges, address
 * probing, physical discovery or invented module family/firmware identification. */
typedef struct { ss_diag_endpoint endpoints[SS_DIAG_MAX_MODULES]; uint8_t observed[SS_DIAG_MAX_MODULES]; size_t count; } ss_diag_inventory;
void ss_diag_inventory_reset(ss_diag_inventory *);
int ss_diag_inventory_add(ss_diag_inventory *, const ss_diag_endpoint *);
int ss_diag_inventory_observe(ss_diag_inventory *, const ss_can_frame *,
    unsigned network, const ss_diag_request *, const uint8_t *, size_t);
#endif
