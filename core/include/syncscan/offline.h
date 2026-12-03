#ifndef SYNCSCAN_OFFLINE_H
#define SYNCSCAN_OFFLINE_H
#include <stddef.h>
#include <stdint.h>

#define SS_OFFLINE_HEADER_BYTES 128u
#define SS_OFFLINE_RECORD_BYTES 104u
#define SS_OFFLINE_MAX_FILES 32u
#define SS_OFFLINE_MAX_PAYLOAD (32u * 1024u * 1024u)
#define SS_OFFLINE_SCHEMA 1u
#define SS_OFFLINE_INCREMENTAL 1u

/* SSPK070 is data, never an execution hook. The independent trust key must not
 * come from the container being checked. Generation/base identify the exact
 * previously activated state; verification itself performs no activation. */
typedef struct {
    uint8_t key[32];
    uint8_t vehicle[32];
    uint8_t hardware[32];
    uint8_t base[32];
    uint32_t generation;
    uint64_t maximum_payload;
} ss_offline_trust;
typedef struct {
    uint16_t schema, category;
    uint32_t files, generation, flags;
    uint64_t payload_bytes;
    uint8_t package_sha256[32];
} ss_offline_result;
typedef size_t (*ss_offline_read_fn)(void *context, uint8_t *output, size_t length);
typedef enum {
    SS_OFFLINE_OK = 0,
    SS_OFFLINE_FORMAT = 1,
    SS_OFFLINE_TRUNCATED = 2,
    SS_OFFLINE_AUTHENTICATION = 3,
    SS_OFFLINE_IDENTITY = 4,
    SS_OFFLINE_REPLAY = 5,
    SS_OFFLINE_CONTENT_HASH = 6,
    SS_OFFLINE_POLICY = 7,
    SS_OFFLINE_LIMIT = 8
} ss_offline_error;

/* Hash helpers return 1 on valid arguments, 0 on invalid pointers. */
int ss_sha256_hash(const void *data, size_t length, uint8_t output[32]);
int ss_hmac_sha256(const uint8_t *key, size_t key_length, const void *data,
                   size_t length, uint8_t output[32]);
/* Reads at most 32MiB + bounded metadata, uses bounded RAM, exposes no payload
 * callbacks and requires EOF. Partial output results are cleared on failure. */
ss_offline_error ss_offline_verify(ss_offline_read_fn reader, void *context,
                                    const ss_offline_trust *trust,
                                    ss_offline_result *result);
const char *ss_offline_error_string(ss_offline_error error);
#endif
