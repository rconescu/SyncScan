#include "syncscan/obdlink.h"
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <stdint.h>
#define CHECK(x) do {if(!(x)){fprintf(stderr,"%s:%d: %s\n",__FILE__,__LINE__,#x);exit(1);}}while(0)
static uint64_t clock_ms;
static int begin(ss_mx *s,int command,uint8_t pid,const char *expected) {
    char out[32];size_t n=999;clock_ms+=500;
    int result=ss_mx_begin(s,command,pid,clock_ms,1000,out,sizeof(out),&n);
    if(result==SS_MX_MORE){CHECK(strcmp(out,expected)==0);CHECK(n==strlen(expected));}
    return result;
}
static int reply(ss_mx *s,const char *text){return ss_mx_feed(s,text,strlen(text),++clock_ms);}
static void connect(ss_mx *s) {
    CHECK(ss_mx_connect(s,SS_SIMULATED,clock_ms)==SS_MX_MORE);
    CHECK(reply(s,"ELM327 v1.4b\r\n>")==SS_MX_COMPLETE);
    CHECK(begin(s,SS_MX_HARDWARE,0,"STDI\r")==SS_MX_MORE);
    CHECK(reply(s,"STDI\rOBDLink MX r1.7\r>")==SS_MX_COMPLETE);
    CHECK(s->original_mx && !s->confirmed_network);
}
static void ready(ss_mx *s) {
    int c;const char *expected[]={"ATE0\r","ATL0\r","ATS1\r","ATH0\r","STPTO 1000\r"};
    connect(s);
    for(c=SS_MX_ECHO_OFF;c<=SS_MX_BOUND_TIMEOUT;c++){
        CHECK(begin(s,c,0,expected[c-SS_MX_ECHO_OFF])==SS_MX_MORE);
        CHECK(reply(s,"OK\r>")==SS_MX_COMPLETE);
    }
    CHECK(s->format_ready==SS_MX_FORMAT_READY);
    CHECK(begin(s,SS_MX_HS11,0,"STP 33\r")==SS_MX_MORE);CHECK(reply(s,"OK\r>")==SS_MX_COMPLETE);
    CHECK(ss_mx_observed_preset(s,33));CHECK(!ss_mx_observed_preset(s,53));
    CHECK(begin(s,SS_MX_REPORT_NETWORK,0,"STPR\r")==SS_MX_MORE);CHECK(reply(s,"33\r>")==SS_MX_COMPLETE);
    CHECK(s->confirmed_network==33);
}
static void boundaries(void) {
    ss_mx s;char out[32];size_t n;int mode;
    for(mode=SS_DISCONNECTED;mode<=SS_LIVE_QUALIFIED;mode++){
        if(mode==SS_SIMULATED)continue;
        CHECK(ss_mx_connect(&s,mode,0)==SS_MX_UNSUPPORTED);
        CHECK(ss_mx_begin(&s,SS_MX_HARDWARE,0,100,1000,out,sizeof(out),&n)==SS_MX_UNSUPPORTED && n==0);
        CHECK(ss_mx_feed(&s,">",1,100)==SS_MX_UNSUPPORTED);
    }
    CHECK(ss_mx_connect(&s,SS_SIMULATED,0)==SS_MX_MORE);
    CHECK(ss_mx_begin(&s,SS_MX_HARDWARE,0,0,1000,out,sizeof(out),&n)==SS_MX_NOT_READY);
    CHECK(ss_mx_feed(&s,">",1,0)==SS_MX_COMPLETE);
    CHECK(ss_mx_begin(&s,SS_MX_FIRMWARE,0,0,1000,out,sizeof(out),&n)==SS_MX_NOT_READY);
    CHECK(ss_mx_begin(&s,SS_MX_HARDWARE,0,0,0,out,sizeof(out),&n)==SS_MX_ERROR);
    CHECK(ss_mx_begin(&s,SS_MX_HARDWARE,0,0,5001,out,sizeof(out),&n)==SS_MX_ERROR);
    CHECK(ss_mx_begin(&s,SS_MX_HARDWARE,0,UINT64_MAX,1000,out,sizeof(out),&n)==SS_MX_ERROR);
    CHECK(ss_mx_begin(&s,SS_MX_HARDWARE,0,0,1000,out,3,&n)==SS_MX_ERROR);
    CHECK(ss_mx_begin(&s,999,0,0,1000,out,sizeof(out),&n)==SS_MX_NOT_READY);
}
static void identity_and_framing(void) {
    ss_mx s;const char *bad[]={"OBDLink MX+ r3.2.1\r>","OBDLink MX Wi-Fi r1.0\r>","ELM327 v1.4b\r>","OBDLink LX r1.2\r>","OBDLink MX r.1\r>","OBDLink MX r1..2\r>","OBDLink MX r1.2.\r>"};size_t i;char out[32];size_t n;
    for(i=0;i<sizeof(bad)/sizeof(bad[0]);i++){
        CHECK(ss_mx_connect(&s,SS_SIMULATED,clock_ms)==SS_MX_MORE);CHECK(reply(&s,">")==SS_MX_COMPLETE);
        CHECK(begin(&s,SS_MX_HARDWARE,0,"STDI\r")==SS_MX_MORE);CHECK(reply(&s,bad[i])==SS_MX_UNSUPPORTED);CHECK(!s.connected&&!s.original_mx);
    }
    connect(&s);CHECK(begin(&s,SS_MX_FIRMWARE,0,"STI\r")==SS_MX_MORE);
    CHECK(reply(&s,"STN1150 v5.")==SS_MX_MORE);CHECK(reply(&s,"6.19\r\n>\r\n")==SS_MX_COMPLETE);
    CHECK(strcmp(s.result.firmware,"STN1150 v5.6.19")==0);
    CHECK(ss_mx_begin(&s,SS_MX_ELM_VERSION,0,clock_ms+1,1000,out,sizeof(out),&n)==SS_MX_RATE_LIMIT);
    CHECK(begin(&s,SS_MX_ELM_VERSION,0,"ATI\r")==SS_MX_MORE);CHECK(reply(&s,"ELM327 v1.4b\r>")==SS_MX_COMPLETE);
    CHECK(reply(&s,">")==SS_MX_MALFORMED);CHECK(!s.connected);
    connect(&s);CHECK(begin(&s,SS_MX_FIRMWARE,0,"STI\r")==SS_MX_MORE);
    CHECK(reply(&s,"STI\rSTN1150 v5.6.19\rSTN1150 v5.6.19\r>")==SS_MX_MALFORMED);
}
static void reads_and_networks(void) {
    ss_mx s;char out[32];size_t n;uint64_t same;
    ready(&s);
    CHECK(begin(&s,SS_MX_READ_PID,12,"010C\r")==SS_MX_MORE);same=clock_ms;
    CHECK(ss_mx_begin(&s,SS_MX_READ_PID,13,clock_ms+1,1000,out,sizeof(out),&n)==SS_MX_NOT_READY);
    CHECK(reply(&s,"SEARCHING...\r41 0C 1A F8\r>")==SS_MX_COMPLETE);
    CHECK(s.result.payload_size==4&&s.result.payload[2]==0x1a);
    CHECK(ss_mx_begin(&s,SS_MX_READ_PID,12,same+300,1000,out,sizeof(out),&n)==SS_MX_RATE_LIMIT);
    CHECK(begin(&s,SS_MX_READ_PID,0xff,"unused")==SS_MX_UNSUPPORTED);
    CHECK(begin(&s,SS_MX_MS11,0,"STP 53\r")==SS_MX_MORE);CHECK(reply(&s,"OK\r>")==SS_MX_COMPLETE);
    CHECK(s.confirmed_network==0&&ss_mx_observed_preset(&s,53));
    CHECK(begin(&s,SS_MX_READ_PID,13,"unused")==SS_MX_NOT_READY);
    CHECK(begin(&s,SS_MX_REPORT_NETWORK,0,"STPR\r")==SS_MX_MORE);CHECK(reply(&s,"53\r>")==SS_MX_COMPLETE);
    CHECK(begin(&s,SS_MX_READ_PID,13,"010D\r")==SS_MX_MORE);CHECK(reply(&s,"NO DATA\r>")==SS_MX_NO_DATA);
    CHECK(s.connected);
    CHECK(begin(&s,SS_MX_HS29,0,"STP 34\r")==SS_MX_MORE);CHECK(reply(&s,"?\r>")==SS_MX_UNSUPPORTED);
    CHECK(!ss_mx_observed_preset(&s,34)&&!s.confirmed_network);
    CHECK(begin(&s,SS_MX_MS29,0,"STP 54\r")==SS_MX_MORE);CHECK(reply(&s,"OK\r>")==SS_MX_COMPLETE);
    CHECK(begin(&s,SS_MX_REPORT_NETWORK,0,"STPR\r")==SS_MX_MORE);CHECK(reply(&s,"33\r>")==SS_MX_UNSUPPORTED);
    CHECK(!s.connected);
}
static void failures(void) {
    ss_mx s;char large[SS_MX_BUFFER+1],out[32];size_t n;const char *bad[]={"41 0D 32\r>","7E8 03 41 0C 1A F8\r>","014\r0:49 02 01 31\r>","41 0C 1A F8\r41 0C 1A F8\r>","41 0C 1A F8\r>garbage","41 0C 1A F\r>"};size_t i;
    for(i=0;i<sizeof(bad)/sizeof(bad[0]);i++){
        ready(&s);CHECK(begin(&s,SS_MX_READ_PID,12,"010C\r")==SS_MX_MORE);CHECK(reply(&s,bad[i])==SS_MX_MALFORMED);
    }
    ready(&s);CHECK(begin(&s,SS_MX_READ_PID,12,"010C\r")==SS_MX_MORE);CHECK(reply(&s,"BUS ERROR\r>")==SS_MX_BUS_ERROR);
    CHECK(begin(&s,SS_MX_READ_PID,12,"unused")==SS_MX_DISCONNECTED);
    ready(&s);CHECK(begin(&s,SS_MX_READ_PID,12,"010C\r")==SS_MX_MORE);
    clock_ms+=1000;CHECK(ss_mx_tick(&s,clock_ms)==SS_MX_TIMEOUT);CHECK(!s.connected);
    CHECK(ss_mx_begin(&s,SS_MX_READ_PID,12,clock_ms+500,1000,out,sizeof(out),&n)==SS_MX_DISCONNECTED);
    ready(&s);CHECK(begin(&s,SS_MX_READ_PID,12,"010C\r")==SS_MX_MORE);
    memset(large,'A',sizeof(large));CHECK(ss_mx_feed(&s,large,sizeof(large),++clock_ms)==SS_MX_BUFFER_FULL);
    ready(&s);CHECK(begin(&s,SS_MX_READ_PID,12,"010C\r")==SS_MX_MORE);CHECK(ss_mx_feed(&s,"\0",1,++clock_ms)==SS_MX_MALFORMED);
    ready(&s);ss_mx_disconnect(&s);CHECK(!s.original_mx&&!s.format_ready&&!s.confirmed_network);
    CHECK(ss_mx_connect(&s,SS_SIMULATED,clock_ms)==SS_MX_MORE);CHECK(!s.original_mx&&!s.observed_presets);
    CHECK(reply(&s,">")==SS_MX_COMPLETE);CHECK(ss_mx_tick(&s,clock_ms-1)==SS_MX_MALFORMED);
}
int main(void){CHECK(sizeof(ss_mx)<=8192);boundaries();identity_and_framing();reads_and_networks();failures();printf("Original MX framing, read-only scheduler, network contracts and failure boundaries passed; state bytes=%lu\n",(unsigned long)sizeof(ss_mx));return 0;}
