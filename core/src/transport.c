#include "syncscan/transport.h"
#include "syncscan/protocol.h"
#include <string.h>
void ss_poll_reset(ss_poll_budget *b) { if (b) memset(b, 0, sizeof(*b)); }
int ss_read_pid(ss_transport *t, ss_poll_budget *b, uint8_t pid, uint64_t now, double *value) {
    uint8_t request[2] = {1, pid}, response[64];
    size_t size = 0;
    int result;
    if (!t || !b || !value || !t->exchange || t->mode != SS_SIMULATED || !ss_request_allowed(request, 2)) return SS_ERROR;
    if (b->global_seen && (now < b->last_global_ms || now - b->last_global_ms < 200)) return SS_MORE;
    if (b->pid_seen[pid] && (now < b->last_pid_ms[pid] || now - b->last_pid_ms[pid] < 500)) return SS_MORE;
    b->last_global_ms = b->last_pid_ms[pid] = now;
    b->global_seen = b->pid_seen[pid] = 1;
    result = t->exchange(t->context, request, 2, response, sizeof(response), &size);
    if (result != SS_COMPLETE) return result == SS_EXPIRED ? SS_EXPIRED : SS_ERROR;
    if (size < 2 || size > sizeof(response) || response[1] != pid) return SS_ERROR;
    return ss_pid_decode(response, size, value);
}
void ss_elm_rx_reset(ss_elm_rx *r) { if (r) memset(r, 0, sizeof(*r)); }
int ss_elm_rx_feed(ss_elm_rx *r, const char *data, size_t n) {
    size_t i;
    if (!r || (!data && n) || r->failed || r->complete) return SS_ERROR;
    if (n > SS_ELM_MAX - r->size) { r->failed = 1; return SS_ERROR; }
    for (i = 0; i < n; ++i) {
        unsigned char c = (unsigned char)data[i];
        if (c == '>') {
            if (i != n - 1) { r->failed = 1; return SS_ERROR; }
            r->text[r->size] = '\0';
            r->complete = 1;
            return SS_COMPLETE;
        }
        if ((c < 32 && c != '\r' && c != '\n' && c != '\t') || c > 126) {
            r->failed = 1; return SS_ERROR;
        }
        r->text[r->size++] = (char)c;
    }
    r->text[r->size] = '\0';
    return SS_MORE;
}
static int hex(char c) {
    if (c >= '0' && c <= '9') return c - '0';
    if (c >= 'a' && c <= 'f') return c - 'a' + 10;
    if (c >= 'A' && c <= 'F') return c - 'A' + 10;
    return -1;
}
int ss_hex_payload(const char *s, uint8_t *out, size_t capacity, size_t *written) {
    int upper = -1, digit;
    size_t count = 0;
    if (!s || !out || !written) return SS_ERROR;
    *written = 0;
    for (; *s; ++s) {
        if (*s == ' ' || *s == '\r' || *s == '\n' || *s == '\t') {
            if (upper >= 0) return SS_ERROR;
            continue;
        }
        digit = hex(*s);
        if (digit < 0) return SS_ERROR;
        if (upper < 0) upper = digit;
        else {
            if (count == capacity) return SS_ERROR;
            out[count++] = (uint8_t)((upper << 4) | digit);
            upper = -1;
        }
    }
    if (upper >= 0 || !count) return SS_ERROR;
    *written = count;
    return SS_COMPLETE;
}
