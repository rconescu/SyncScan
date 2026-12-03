#include "syncscan/protocol.h"
#include "syncscan/safety.h"
#include <stdio.h>
#include <stdlib.h>
#include <math.h>
#include <string.h>
#define CHECK(x) do { if (!(x)) { fprintf(stderr, "%s:%d: %s\n", __FILE__, __LINE__, #x); exit(1); } } while (0)

int main(void) {
    ss_isotp s;
    double v;
    char dtc[6];
    uint8_t sf[] = {3,0x41,0x05,130};
    uint8_t ff[] = {0x10,0x0a,0x49,0x02,1,'S','I','M'};
    uint8_t cf[] = {0x21,'U','L','A','T',0,0,0};
    uint8_t rpm[] = {0x41,0x0c,0x1a,0xf8};
    uint8_t neg[] = {0x7f,0x22,0x78};
    uint8_t req[3];
    unsigned i, j;
    ss_isotp_reset(&s);
    CHECK(ss_isotp_feed(&s,sf,sizeof(sf),0)==SS_COMPLETE);
    CHECK(ss_pid_decode(s.data,s.received,&v)==SS_COMPLETE && v==90);
    CHECK(ss_isotp_feed(&s,ff,sizeof(ff),10)==SS_MORE);
    CHECK(ss_isotp_feed(&s,cf,sizeof(cf),20)==SS_COMPLETE && s.received==10);
    CHECK(memcmp(s.data+3,"SIMULAT",7)==0);
    CHECK(ss_isotp_feed(&s,ff,sizeof(ff),30)==SS_MORE);
    cf[0]=0x22;
    CHECK(ss_isotp_feed(&s,cf,sizeof(cf),40)==SS_ERROR && !s.active);
    CHECK(ss_isotp_feed(&s,ff,sizeof(ff),50)==SS_MORE);
    CHECK(ss_isotp_feed(&s,cf,sizeof(cf),1051)==SS_EXPIRED);
    CHECK(ss_isotp_feed(&s,ff,sizeof(ff),50)==SS_MORE);
    CHECK(ss_isotp_feed(&s,cf,sizeof(cf),49)==SS_EXPIRED);
    ss_isotp_reset(&s);
    CHECK(ss_isotp_feed(&s,NULL,0,0)==SS_ERROR);
    sf[0]=8; CHECK(ss_isotp_feed(&s,sf,sizeof(sf),0)==SS_ERROR);
    CHECK(ss_pid_decode(rpm,sizeof(rpm),&v)==SS_COMPLETE && v==1726);
    CHECK(ss_pid_decode(rpm,3,&v)==SS_ERROR);
    CHECK(ss_pid_decode(rpm,4,NULL)==SS_ERROR);
    CHECK(ss_dtc_format(0xc1,0x00,dtc,sizeof(dtc))==SS_COMPLETE && strcmp(dtc,"U0100")==0);
    CHECK(ss_dtc_format(0x01,0x23,dtc,5)==SS_ERROR);
    CHECK(ss_elm_metadata_allowed("STDI"));
    CHECK(!ss_elm_metadata_allowed("ATZ"));
    CHECK(!ss_elm_metadata_allowed("ATI\r04"));
    CHECK(!ss_elm_metadata_allowed("STP 31"));
    CHECK(ss_uds_response(0x22,neg,3)==SS_MORE);
    neg[2]=0x33; CHECK(ss_uds_response(0x22,neg,3)==-3);
    CHECK(ss_uds_response(0x19,neg,3)==SS_ERROR);
    /* Enumerate the complete service space: state-changing services never pass. */
    for(i=0;i<256;i++) for(j=0;j<256;j++) {
        req[0]=(uint8_t)i; req[1]=(uint8_t)j;
        if(ss_request_allowed(req,2)) CHECK(i==1 || (i==9 && j==2));
        CHECK(!ss_request_allowed(req,3));
    }
    for (i=SS_READ;i<=SS_FIRMWARE;i++) {
        CHECK(ss_safety_check(SS_LIVE_QUALIFIED,(int)i,1,1,1,13.8,1,1,1,1)==SS_UNQUALIFIED);
        CHECK(ss_safety_check(SS_DISCONNECTED,(int)i,1,1,1,13.8,1,1,1,1)==SS_NOT_CONNECTED);
    }
    CHECK(ss_safety_check(1,1,1,1,1,13.8,1,1,1,1)==SS_OK);
    CHECK(ss_safety_check(1,1,0,1,1,13.8,1,1,1,1)==SS_AUTHORIZATION);
    CHECK(ss_safety_check(1,1,-1,1,1,13.8,1,1,1,1)==SS_AUTHORIZATION);
    CHECK(ss_safety_check(1,1,1,-1,1,13.8,1,1,1,1)==SS_IDENTITY);
    CHECK(ss_safety_check(1,1,1,1,-1,13.8,1,1,1,1)==SS_APPLICABILITY);
    CHECK(ss_safety_check(1,1,1,1,1,13.8,1,1,1,-1)==SS_UNSTABLE);
    CHECK(ss_safety_check(1,1,1,0,1,13.8,1,1,1,1)==SS_IDENTITY);
    CHECK(ss_safety_check(1,1,1,1,0,13.8,1,1,1,1)==SS_APPLICABILITY);
    CHECK(ss_safety_check(1,1,1,1,1,NAN,1,1,1,1)==SS_VOLTAGE);
    CHECK(ss_safety_check(1,1,1,1,1,11.8,1,1,1,1)==SS_VOLTAGE);
    CHECK(ss_safety_check(1,1,1,1,1,13.8,-1,1,1,1)==SS_STATIONARY);
    CHECK(ss_safety_check(1,1,1,1,1,13.8,1,0,1,1)==SS_IGNITION);
    CHECK(ss_safety_check(1,1,1,1,1,13.8,1,1,0,1)==SS_BACKUP);
    CHECK(ss_safety_check(1,1,1,1,1,13.8,1,1,1,0)==SS_UNSTABLE);
    puts("Core protocol and safety checks passed");
    return 0;
}
