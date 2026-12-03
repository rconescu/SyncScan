#ifndef SYNCSCAN_TRANSPORT_H
#define SYNCSCAN_TRANSPORT_H
#include "syncscan/safety.h"
#include <stddef.h>
#include <stdint.h>
/* Simulator provider now. Live modes rejected before calling any provider.
 * No APIM, Bluetooth or vehicle transmit implementation is linked. No retry. */
typedef int (*ss_exchange_fn)(void *, const uint8_t *, size_t, uint8_t *, size_t, size_t *);
typedef struct { int mode; void *context; ss_exchange_fn exchange; } ss_transport;
typedef struct {
    uint64_t last_global_ms, last_pid_ms[256];
    uint8_t global_seen, pid_seen[256];
} ss_poll_budget;
void ss_poll_reset(ss_poll_budget *budget);
/* <=5 total requests/sec and <=2 per PID/sec; failed requests consume a slot. */
int ss_read_pid(ss_transport *, ss_poll_budget *, uint8_t pid, uint64_t now_ms, double *value);
#define SS_ELM_MAX 2048
typedef struct { char text[SS_ELM_MAX + 1]; size_t size; int failed, complete; } ss_elm_rx;
void ss_elm_rx_reset(ss_elm_rx *rx);
/* Incremental ASCII to prompt; error remains latched until reset. */
int ss_elm_rx_feed(ss_elm_rx *, const char *, size_t);
/* One header-free ECU payload. No ambiguous echo/header guessing. */
int ss_hex_payload(const char *, uint8_t *, size_t capacity, size_t *written);
#endif
