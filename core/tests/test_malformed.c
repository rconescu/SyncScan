#include "syncscan/protocol.h"
#include "syncscan/transport.h"
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#define CHECK(x) do { if (!(x)) { fprintf(stderr,"%s:%d %s\n",__FILE__,__LINE__,#x);exit(1); } } while(0)
int main(void) {
    ss_isotp state;
    ss_elm_rx elm;
    uint8_t frame[9], expected[SS_ISOTP_MAX];
    uint32_t seed=0x5123;
    size_t i, j, offset;
    unsigned sequence=1;
    int result;
    ss_isotp_reset(&state);
    for(i=0;i<sizeof(expected);i++)expected[i]=(uint8_t)i;
    frame[0]=0x1f;frame[1]=0xff;memcpy(frame+2,expected,6);
    CHECK(ss_isotp_feed(&state,frame,8,0)==SS_MORE);
    offset=6;
    while(offset<sizeof(expected)) {
        size_t count=sizeof(expected)-offset;
        if(count>7)count=7;
        frame[0]=(uint8_t)(0x20 | (sequence++ & 15));
        memset(frame+1,0,7);memcpy(frame+1,expected+offset,count);
        result=ss_isotp_feed(&state,frame,8,sequence);
        offset+=count;
        CHECK(result==(offset==sizeof(expected)?SS_COMPLETE:SS_MORE));
    }
    CHECK(state.received==SS_ISOTP_MAX && memcmp(state.data,expected,sizeof(expected))==0);
    /* Deterministic malformed stream corpus exercises bounds under ASan/UBSan. */
    ss_isotp_reset(&state);
    for(i=0;i<100000;i++) {
        size_t count;
        for(j=0;j<sizeof(frame);j++){seed=seed*1664525u+1013904223u;frame[j]=(uint8_t)(seed>>24);}
        count=seed%10;
        result=ss_isotp_feed(&state,frame,count,i);
        CHECK(result==SS_ERROR || result==SS_MORE || result==SS_COMPLETE || result==SS_EXPIRED);
        CHECK(state.received<=SS_ISOTP_MAX && state.expected<=SS_ISOTP_MAX);
        ss_elm_rx_reset(&elm);
        (void)ss_elm_rx_feed(&elm,(const char *)frame,count>9?9:count);
    }
    puts("Maximum ISO-TP payload, sequence rollover and 100000 malformed frames passed");
    return 0;
}
