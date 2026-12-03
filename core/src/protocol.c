#include "syncscan/protocol.h"
#include <string.h>
#include <stdio.h>

void ss_isotp_reset(ss_isotp *s) { if (s) memset(s, 0, sizeof(*s)); }
static int invalid(ss_isotp *s, int code) { ss_isotp_reset(s); return code; }

int ss_isotp_feed(ss_isotp *s, const uint8_t *f, size_t n, uint64_t now) {
    size_t count, declared;
    uint8_t kind;
    if (!s) return SS_ERROR;
    if (!f || n < 1 || n > 8) return invalid(s, SS_ERROR);
    if (s->active && (now < s->last_ms || now - s->last_ms > 1000))
        return invalid(s, SS_EXPIRED);
    kind = f[0] >> 4;
    if (kind == 0) {
        declared = f[0] & 15;
        if (s->active || declared == 0 || declared > 7 || declared + 1 > n)
            return invalid(s, SS_ERROR);
        ss_isotp_reset(s);
        memcpy(s->data, f + 1, declared);
        s->received = s->expected = declared;
        s->last_ms = now;
        return SS_COMPLETE;
    }
    if (kind == 1) {
        if (s->active || n != 8) return invalid(s, SS_ERROR);
        declared = ((size_t)(f[0] & 15) << 8) | f[1];
        if (declared <= 7 || declared > SS_ISOTP_MAX) return invalid(s, SS_ERROR);
        ss_isotp_reset(s);
        s->expected = declared;
        s->received = 6;
        s->next_sequence = 1;
        s->active = 1;
        s->last_ms = now;
        memcpy(s->data, f + 2, 6);
        return SS_MORE;
    }
    if (kind != 2 || !s->active || n < 2 || (f[0] & 15) != s->next_sequence)
        return invalid(s, SS_ERROR);
    count = s->expected - s->received;
    if (count > 7) count = 7;
    if (n - 1 < count) return invalid(s, SS_ERROR);
    memcpy(s->data + s->received, f + 1, count);
    s->received += count;
    s->next_sequence = (uint8_t)((s->next_sequence + 1) & 15);
    s->last_ms = now;
    if (s->received == s->expected) { s->active = 0; return SS_COMPLETE; }
    return SS_MORE;
}

int ss_request_allowed(const uint8_t *r, size_t n) {
    if (!r || n != 2) return 0;
    if (r[0] == 9) return r[1] == 2;
    if (r[0] != 1) return 0;
    switch (r[1]) {
        case 0: case 4: case 5: case 11: case 12: case 13: case 15:
        case 17: case 32: case 64: case 66: case 92: return 1;
        default: return 0;
    }
}

int ss_pid_decode(const uint8_t *p, size_t n, double *v) {
    double a;
    if (!p || !v || n < 3 || p[0] != 0x41) return SS_ERROR;
    a = p[2];
    switch (p[1]) {
        case 4: case 17: if (n != 3) return SS_ERROR; *v = a * 100.0 / 255.0; break;
        case 5: case 15: case 92: if (n != 3) return SS_ERROR; *v = a - 40.0; break;
        case 11: case 13: if (n != 3) return SS_ERROR; *v = a; break;
        case 12: if (n != 4) return SS_ERROR; *v = (a * 256.0 + p[3]) / 4.0; break;
        case 66: if (n != 4) return SS_ERROR; *v = (a * 256.0 + p[3]) / 1000.0; break;
        default: return SS_ERROR;
    }
    return SS_COMPLETE;
}

int ss_dtc_format(uint8_t a, uint8_t b, char *out, size_t capacity) {
    static const char types[] = "PCBU";
    if (!out || capacity < 6) return SS_ERROR;
    (void)snprintf(out, capacity, "%c%01X%01X%02X", types[a >> 6], (a >> 4) & 3, a & 15, b);
    return SS_COMPLETE;
}

int ss_elm_metadata_allowed(const char *s) {
    static const char *const allowed[] = {"ATI", "STI", "STDI", "ATRV", "ATDP", "ATDPN"};
    size_t i;
    if (!s) return 0;
    for (i = 0; i < sizeof(allowed)/sizeof(allowed[0]); ++i)
        if (strcmp(s, allowed[i]) == 0) return 1;
    return 0;
}

int ss_uds_response(uint8_t service, const uint8_t *p, size_t n) {
    if (!p || !n || service > 0x3e) return SS_ERROR;
    if (p[0] == 0x7f) {
        if (n != 3 || p[1] != service) return SS_ERROR;
        return p[2] == 0x78 ? SS_MORE : -3;
    }
    return p[0] == (uint8_t)(service + 0x40) ? SS_COMPLETE : SS_ERROR;
}
