#include "syncscan/protocol.h"
#include "syncscan/transport.h"
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#define CHECK(x) do { if (!(x)) { fprintf(stderr, "%s:%d: %s\n", __FILE__, __LINE__, #x); exit(1); } } while (0)
static int calls;
static int exchange(void *context, const uint8_t *request, size_t n, uint8_t *out, size_t cap, size_t *size) {
    int failure = *(int *)context;
    calls++;
    CHECK(n==2 && cap>=4);
    if(failure) return SS_EXPIRED;
    out[0]=0x41;out[1]=request[1];out[2]=0x1a;out[3]=0xf8;*size=4;
    return SS_COMPLETE;
}
int main(void) {
    ss_poll_budget budget;
    ss_elm_rx rx;
    uint8_t raw[8];
    size_t written;
    int failure=0;
    double value;
    char oversized[SS_ELM_MAX+2];
    ss_transport transport={SS_SIMULATED,&failure,exchange};
    ss_poll_reset(&budget);
    CHECK(ss_read_pid(&transport,&budget,12,0,&value)==SS_COMPLETE && value==1726);
    CHECK(ss_read_pid(&transport,&budget,12,199,&value)==SS_MORE && calls==1);
    CHECK(ss_read_pid(&transport,&budget,12,200,&value)==SS_MORE && calls==1);
    CHECK(ss_read_pid(&transport,&budget,12,500,&value)==SS_COMPLETE && calls==2);
    transport.mode=SS_LIVE_QUALIFIED;
    CHECK(ss_read_pid(&transport,&budget,12,1000,&value)==SS_ERROR && calls==2);
    transport.mode=SS_SIMULATED;
    failure=1;
    CHECK(ss_read_pid(&transport,&budget,12,1000,&value)==SS_EXPIRED && calls==3);
    CHECK(ss_read_pid(&transport,&budget,12,1100,&value)==SS_MORE && calls==3);
    ss_elm_rx_reset(&rx);
    CHECK(ss_elm_rx_feed(&rx,"41 0",4)==SS_MORE);
    CHECK(ss_elm_rx_feed(&rx,"C 1A F8\r>",9)==SS_COMPLETE);
    CHECK(ss_hex_payload(rx.text,raw,sizeof(raw),&written)==SS_COMPLETE && written==4 && raw[1]==12);
    CHECK(ss_elm_rx_feed(&rx,">",1)==SS_ERROR);
    CHECK(ss_hex_payload("7E8 04 41 0C 1A F8",raw,sizeof(raw),&written)==SS_ERROR);
    CHECK(ss_hex_payload("NO DATA",raw,sizeof(raw),&written)==SS_ERROR);
    CHECK(ss_hex_payload("41 0C 1A F8",raw,3,&written)==SS_ERROR);
    ss_elm_rx_reset(&rx);
    memset(oversized,'A',sizeof(oversized));
    CHECK(ss_elm_rx_feed(&rx,oversized,sizeof(oversized))==SS_ERROR);
    CHECK(ss_elm_rx_feed(&rx,">",1)==SS_ERROR);
    ss_elm_rx_reset(&rx);
    CHECK(ss_elm_rx_feed(&rx,">garbage",8)==SS_ERROR);
    puts("Transport boundary, polling and ELM parser checks passed");
    return 0;
}
