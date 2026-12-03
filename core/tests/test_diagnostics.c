#include "syncscan/diagnostics.h"
#include <float.h>
#include <math.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#define CHECK(x) do { checks++; if(!(x)){fprintf(stderr,"%s:%d: %s\n",__FILE__,__LINE__,#x);exit(1);} } while(0)
static unsigned checks;
static ss_motion parked(uint64_t now) {
    ss_motion m;memset(&m,0,sizeof(m));m.automatic=1;m.gear=SS_GEAR_PARK;m.integrity=1;m.ignition=1;m.observed_ms=m.now_ms=now;m.max_age_ms=1000;return m;
}
static ss_can_frame source(uint32_t id,int extended) {
    ss_can_frame f;memset(&f,0,sizeof(f));f.id=id;f.extended=(uint8_t)extended;return f;
}
static ss_diag_endpoint endpoint(int extended) {
    ss_diag_endpoint e;e.request_id=extended?0x18da10f1u:0x7e0;e.response_id=extended?0x18daf110u:0x7e8;e.extended=(uint8_t)extended;e.network=0;e.capabilities=SS_DIAG_OBD|SS_DIAG_UDS|SS_DIAG_CLASSICAL_CAN;return e;
}
static void can_tests(void) {
    ss_can_frame a,b;uint8_t wire[SS_CAN_RECORD_BYTES];unsigned n;
    a=source(0x7ff,0);a.length=8;for(n=0;n<8;n++)a.data[n]=(uint8_t)n;
    CHECK(ss_can_record_encode(&a,wire)==SS_COMPLETE);CHECK(ss_can_record_decode(wire,sizeof(wire),&b)==SS_COMPLETE);CHECK(!memcmp(a.data,b.data,8)&&b.id==a.id&&b.length==8);
    CHECK(ss_can_frame_matches(&b,0x7ff,0));CHECK(!ss_can_frame_matches(&b,0x7ff,1));
    a.id=0x800;CHECK(!ss_can_frame_valid(&a));CHECK(ss_can_record_encode(&a,wire)==SS_ERROR);
    a.extended=1;a.id=0x1fffffffu;a.length=3;CHECK(ss_can_record_encode(&a,wire)==SS_COMPLETE);CHECK(ss_can_record_decode(wire,14,&b)==SS_COMPLETE&&b.extended==1&&b.length==3);
    wire[13]=1;CHECK(ss_can_record_decode(wire,14,&b)==SS_ERROR);wire[13]=0;wire[4]|=4;CHECK(ss_can_record_decode(wire,14,&b)==SS_ERROR);
    a.id=0x20000000u;CHECK(!ss_can_frame_valid(&a));a.id=1;a.length=9;CHECK(!ss_can_frame_valid(&a));a.length=8;a.extended=2;CHECK(!ss_can_frame_valid(&a));
    a.extended=0;a.remote=1;CHECK(ss_can_record_encode(&a,wire)==SS_COMPLETE);CHECK(ss_can_record_decode(wire,14,&b)==SS_COMPLETE&&b.remote);CHECK(!ss_can_frame_matches(&b,1,0));
    wire[6]=1;CHECK(ss_can_record_decode(wire,14,&b)==SS_ERROR);
    for(n=0;n<14;n++)CHECK(ss_can_record_decode(wire,n,&b)==SS_ERROR);
    CHECK(ss_can_record_decode(NULL,14,&b)==SS_ERROR);CHECK(ss_can_record_encode(NULL,wire)==SS_ERROR);CHECK(!ss_can_frame_valid(NULL));
}
static void roundtrip(size_t length,unsigned block,unsigned separation) {
    ss_isotp_tx tx;ss_isotp rx;uint8_t input[SS_ISOTP_MAX],frame[8],fc[3];size_t n,i;uint64_t now=0;int result,received=SS_MORE;unsigned guard=0;
    for(i=0;i<length;i++)input[i]=(uint8_t)(i*37);
    ss_isotp_tx_reset(&tx);ss_isotp_reset(&rx);CHECK(ss_isotp_tx_begin(&tx,input,length,0)==SS_COMPLETE);
    while((result=ss_isotp_tx_next(&tx,now,frame,&n))!=SS_COMPLETE){
        CHECK(guard++<5000);
        if(result==SS_MORE){CHECK(tx.phase==SS_TP_WAIT_FC||now<tx.due_us);now+=100;continue;}
        CHECK(result==SS_ISOTP_FRAME_READY&&n>=2&&n<=8);
        received=ss_isotp_feed(&rx,frame,n,now/1000);CHECK(received==SS_MORE||received==SS_COMPLETE);
        if(tx.phase==SS_TP_WAIT_FC){CHECK(ss_isotp_flow_control(0,block,separation,fc)==SS_COMPLETE);CHECK(ss_isotp_tx_flow(&tx,fc,3,now)==SS_COMPLETE);now=tx.due_us;}
        else now+=tx.stmin_us;
    }
    CHECK(received==SS_COMPLETE&&rx.received==length&&!memcmp(rx.data,input,length));CHECK(tx.sent==length&&tx.phase==SS_TP_DONE);
}
static void isotp_tests(void) {
    ss_isotp_tx s;uint8_t p[32]={0},f[8],fc[3]={0x30,0,0};size_t n;unsigned i;
    const size_t lengths[]={1,7,8,9,12,127,128,511,4095};
    for(i=0;i<sizeof(lengths)/sizeof(*lengths);i++){roundtrip(lengths[i],0,0);roundtrip(lengths[i],2,0xf1);roundtrip(lengths[i],3,2);}
    ss_isotp_tx_reset(&s);CHECK(ss_isotp_tx_begin(&s,p,0,0)==SS_ERROR);CHECK(ss_isotp_tx_begin(&s,p,4096,0)==SS_ERROR);
    CHECK(ss_isotp_tx_begin(&s,p,32,0)==SS_COMPLETE);CHECK(ss_isotp_tx_begin(&s,p,2,1)==SS_ERROR);
    CHECK(ss_isotp_tx_next(&s,0,f,&n)==SS_ISOTP_FRAME_READY&&s.phase==SS_TP_WAIT_FC);
    CHECK(ss_isotp_tx_next(&s,1000000,f,&n)==SS_MORE&&n==0);CHECK(ss_isotp_tx_next(&s,1000001,f,&n)==SS_EXPIRED);CHECK(s.phase==SS_TP_FAILED);
    CHECK(ss_isotp_tx_begin(&s,p,32,0)==SS_COMPLETE);CHECK(ss_isotp_tx_next(&s,0,f,&n)==SS_ISOTP_FRAME_READY);
    fc[0]=0x31;for(i=0;i<3;i++)CHECK(ss_isotp_tx_flow(&s,fc,3,(i+1)*10)==SS_MORE);
    CHECK(ss_isotp_tx_flow(&s,fc,3,40)==SS_ERROR);
    CHECK(ss_isotp_tx_begin(&s,p,32,0)==SS_COMPLETE);CHECK(ss_isotp_tx_next(&s,0,f,&n)==2);fc[0]=0x32;CHECK(ss_isotp_tx_flow(&s,fc,3,1)==SS_DIAG_NEGATIVE);
    for(i=0x80;i<=255;i++)if(i<0xf1||i>0xf9){CHECK(ss_isotp_tx_begin(&s,p,32,0)==1);CHECK(ss_isotp_tx_next(&s,0,f,&n)==2);fc[0]=0x30;fc[2]=(uint8_t)i;CHECK(ss_isotp_tx_flow(&s,fc,3,1)==SS_ERROR);}
    CHECK(ss_isotp_tx_begin(&s,p,32,1000)==1);CHECK(ss_isotp_tx_next(&s,999,f,&n)==SS_EXPIRED);
    CHECK(ss_isotp_tx_begin(&s,p,32,0)==1);CHECK(ss_isotp_tx_next(&s,0,f,&n)==2);fc[2]=0xf9;CHECK(ss_isotp_tx_flow(&s,fc,3,10)==1);
    CHECK(ss_isotp_tx_next(&s,909,f,&n)==SS_MORE&&n==0);CHECK(ss_isotp_tx_next(&s,910,f,&n)==2);
    CHECK(ss_isotp_tx_flow(&s,fc,3,911)==SS_ERROR); /* unsolicited FC cannot restart a PDU */
    CHECK(ss_isotp_tx_begin(&s,p,32,0)==1);CHECK(ss_isotp_tx_next(&s,0,f,&n)==2);fc[2]=0;CHECK(ss_isotp_tx_flow(&s,fc,2,0)==SS_ERROR);
    CHECK(ss_isotp_tx_begin(&s,p,32,UINT64_MAX-1)==1);CHECK(ss_isotp_tx_next(&s,UINT64_MAX-1,f,&n)==2);fc[2]=0xf1;CHECK(ss_isotp_tx_flow(&s,fc,3,UINT64_MAX-1)==SS_ERROR);
    ss_isotp_tx_disconnect(&s);CHECK(s.phase==SS_TP_FAILED&&s.length==0);CHECK(ss_isotp_tx_next(&s,0,f,&n)==SS_ERROR);
    CHECK(ss_isotp_flow_control(3,0,0,fc)==SS_ERROR);CHECK(ss_isotp_flow_control(0,256,0,fc)==SS_ERROR);CHECK(ss_isotp_flow_control(0,0,0x80,fc)==SS_ERROR);
}
static void obd_tests(void) {
    uint8_t rpm[]={0x41,0x0c,0x1a,0xf8},freeze[]={0x42,0x0c,0,0x1a,0xf8};
    uint8_t support[]={0x41,0,0x80,0,0,1},dtc[]={0x43,2,0x01,0x33,0xc1,0x00},legacy[]={0x43,0x01,0x33,0,0},bad[]={0x43,2,1,0x33,1,0x33};
    uint8_t uv[]={0x49,2,1,'1','F','T','F','W','1','E','T','0','G','F','A','0','0','0','0','0'};
    ss_obd_dtcs out;double value;char vin[18];ss_diag_request request;unsigned service,parameter;
    CHECK(ss_obd_value(rpm,4,1,12,0,&value)==1&&value==1726);CHECK(ss_obd_value(freeze,5,2,12,0,&value)==1&&value==1726);
    CHECK(ss_obd_value(freeze,5,2,12,1,&value)==SS_ERROR);CHECK(ss_obd_value(rpm,3,1,12,0,&value)==SS_ERROR);CHECK(ss_obd_value(rpm,4,1,13,0,&value)==SS_ERROR);
    CHECK(ss_obd_pid_supported(support,6,1)==1);CHECK(ss_obd_pid_supported(support,6,2)==0);CHECK(ss_obd_pid_supported(support,6,32)==1);CHECK(ss_obd_pid_supported(support,6,0)==SS_ERROR);CHECK(ss_obd_pid_supported(support,6,33)==SS_ERROR);
    CHECK(ss_obd_dtc_response(dtc,6,3,1,&out)==1&&out.count==2&&!strcmp(out.code[0],"P0133")&&!strcmp(out.code[1],"U0100"));
    CHECK(ss_obd_dtc_response(legacy,5,3,0,&out)==1&&out.count==1);CHECK(ss_obd_dtc_response(legacy,5,3,1,&out)==1&&!strcmp(out.code[0],"P3300")); /* Explicit layouts can interpret the same bytes differently. */CHECK(ss_obd_dtc_response(dtc,6,3,0,&out)==SS_ERROR);
    CHECK(ss_obd_dtc_response(bad,6,3,1,&out)==SS_ERROR);bad[1]=3;CHECK(ss_obd_dtc_response(bad,6,3,1,&out)==SS_ERROR);
    CHECK(ss_obd_dtc_response(dtc,6,4,1,&out)==SS_ERROR);CHECK(ss_obd_dtc_response(dtc,6,3,2,&out)==SS_ERROR);
    CHECK(ss_obd_vin(uv,20,vin)==1&&!strcmp(vin,"1FTFW1ET0GFA00000"));uv[4]='I';CHECK(ss_obd_vin(uv,20,vin)==SS_ERROR);uv[4]='F';CHECK(ss_obd_vin(uv,19,vin)==SS_ERROR);
    CHECK(ss_diag_unit_convert(100,SS_QUANTITY_SPEED,1,&value)==1&&fabs(value-62.1371192237)<0.000001);CHECK(ss_diag_unit_convert(100,SS_QUANTITY_TEMPERATURE,1,&value)==1&&value==212);
    CHECK(ss_diag_unit_convert(6.894757293168,SS_QUANTITY_PRESSURE,1,&value)==1&&fabs(value-1)<1e-9);CHECK(ss_diag_unit_convert(3.785411784,SS_QUANTITY_VOLUME,1,&value)==1&&fabs(value-1)<1e-9);
    CHECK(ss_diag_unit_convert(NAN,0,1,&value)==SS_ERROR);CHECK(ss_diag_unit_convert(DBL_MAX,SS_QUANTITY_TEMPERATURE,1,&value)==SS_ERROR);CHECK(ss_diag_unit_convert(1,99,0,&value)==SS_ERROR);
    for(service=0;service<256;service++)for(parameter=0;parameter<256;parameter++)if(ss_diag_request_build(service,parameter,0,&request)==1){CHECK(service==1||service==2||service==3||service==7||service==9||service==0x0a||service==0x19);CHECK(ss_diag_request_valid(&request));}
    CHECK(ss_diag_request_build(0x22,0xf187,0,&request)==1&&ss_diag_request_valid(&request));CHECK(ss_diag_request_build(0x22,0xf190,0,&request)==1);
    CHECK(ss_diag_request_build(0x22,0x1234,0,&request)==SS_DIAG_UNSUPPORTED);CHECK(ss_diag_request_build(0x27,1,0,&request)==SS_DIAG_UNSUPPORTED);CHECK(ss_diag_request_build(0x10,1,0,&request)==SS_DIAG_UNSUPPORTED);
    CHECK(ss_diag_request_build(4,0,0,&request)==SS_DIAG_UNSUPPORTED);CHECK(ss_diag_request_build(8,0,0,&request)==SS_DIAG_UNSUPPORTED);CHECK(ss_diag_request_build(1,0x0c,1,&request)==SS_DIAG_UNSUPPORTED);
    CHECK(ss_diag_request_build(1,0x0c,0,&request)==1);CHECK(ss_diag_response_matches(&request,rpm,4)==1);request.data[2]=1;CHECK(!ss_diag_request_valid(&request));
}
static void uds_tests(void) {
    uint8_t id[]={0x62,0xf1,0x87,'A','B'},dtcs[]={0x59,2,0xff,0x12,0x34,0x56,0x09,0x65,0x43,0x21,0x80};
    uint8_t pending[]={0x7f,0x22,0x78};ss_diag_request r;ss_uds_dtcs d;const uint8_t *v;size_t size;
    CHECK(ss_uds_identifier(id,5,0xf187,&v,&size)==1&&size==2&&v[0]=='A');CHECK(ss_uds_identifier(id,5,0xf188,&v,&size)==SS_ERROR);CHECK(ss_uds_identifier(id,3,0xf187,&v,&size)==SS_ERROR);
    CHECK(ss_uds_dtc_response(dtcs,sizeof(dtcs),&d)==1&&d.count==2&&d.dtcs[0].code==0x123456&&d.dtcs[0].status==9);
    CHECK(ss_uds_dtc_response(dtcs,sizeof(dtcs)-1,&d)==SS_ERROR);dtcs[2]=1;CHECK(ss_uds_dtc_response(dtcs,sizeof(dtcs),&d)==SS_ERROR);dtcs[2]=0xff;memcpy(dtcs+7,dtcs+3,4);CHECK(ss_uds_dtc_response(dtcs,sizeof(dtcs),&d)==SS_ERROR);
    CHECK(ss_diag_request_build(0x22,0xf187,0,&r)==1);CHECK(ss_diag_response_matches(&r,pending,3)==SS_MORE);pending[2]=0x33;CHECK(ss_diag_response_matches(&r,pending,3)==SS_DIAG_NEGATIVE);pending[1]=0x19;CHECK(ss_diag_response_matches(&r,pending,3)==SS_ERROR);
    CHECK(ss_diag_response_matches(&r,id,5)==1);id[1]=0xf2;CHECK(ss_diag_response_matches(&r,id,5)==SS_ERROR);
}
static void client_tests(void) {
    ss_diag_client s;ss_diag_endpoint e=endpoint(0);ss_diag_request r,other;ss_motion m=parked(0);ss_can_frame f=source(0x7e8,0);uint8_t out[3],reply[]={0x41,12,0x1a,0xf8},pending[]={0x7f,1,0x78},session[]={0x50,1,0,50,1,0xf4};size_t n;unsigned i;
    for(i=SS_DISCONNECTED;i<=SS_LIVE_QUALIFIED;i++)if(i!=SS_SIMULATED)CHECK(ss_diag_client_init(&s,(int)i,&e)==SS_DIAG_UNSUPPORTED);
    CHECK(ss_diag_client_init(&s,SS_SIMULATED,&e)==1);CHECK(ss_diag_request_build(1,12,0,&r)==1);CHECK(ss_diag_client_begin(&s,&r,0,&m)==1);m.gear=SS_GEAR_DRIVE;CHECK(ss_diag_client_take(&s,0,&m,out,3,&n)==SS_ERROR&&n==0&&s.phase==SS_DIAG_FAILED);
    m=parked(500);CHECK(ss_diag_client_begin(&s,&r,500,&m)==1);CHECK(ss_diag_client_take(&s,500,&m,out,3,&n)==1&&n==2);CHECK(ss_diag_client_take(&s,500,&m,out,3,&n)==SS_ERROR);
    f.id=0x7e9;CHECK(ss_diag_client_response(&s,&f,reply,4,510)==SS_ERROR&&s.phase==SS_DIAG_WAITING);f.id=0x7e8;
    CHECK(ss_diag_client_response(&s,&f,reply,4,510)==1&&s.phase==SS_DIAG_DONE);CHECK(ss_diag_client_response(&s,&f,reply,4,511)==SS_ERROR);
    m=parked(600);CHECK(ss_diag_client_begin(&s,&r,600,&m)==SS_MORE);CHECK(ss_diag_request_build(1,13,0,&other)==1);m=parked(700);CHECK(ss_diag_client_begin(&s,&other,700,&m)==1);CHECK(ss_diag_client_take(&s,700,&m,out,3,&n)==1);CHECK(ss_diag_client_poll(&s,751)==SS_EXPIRED);
    m=parked(1000);CHECK(ss_diag_client_begin(&s,&r,1000,&m)==1);CHECK(ss_diag_client_take(&s,1000,&m,out,3,&n)==1);for(i=0;i<3;i++)CHECK(ss_diag_client_response(&s,&f,pending,3,1020+i*1000)==SS_MORE);CHECK(ss_diag_client_response(&s,&f,pending,3,4020)==SS_EXPIRED);
    CHECK(ss_diag_client_init(&s,SS_SIMULATED,&e)==1);m=parked(0);m.integrity=0;CHECK(ss_diag_client_begin(&s,&r,0,&m)==SS_ERROR);m=parked(0);m.gear=SS_GEAR_UNKNOWN;CHECK(ss_diag_client_begin(&s,&r,0,&m)==SS_ERROR);m=parked(0);m.speed=1;CHECK(ss_diag_client_begin(&s,&r,0,&m)==SS_ERROR);m=parked(0);CHECK(ss_diag_client_begin(&s,&r,1001,&m)==SS_ERROR);m=parked(0);m.priority=SS_FACTORY_CAMERA;CHECK(ss_diag_client_begin(&s,&r,0,&m)==SS_ERROR);
    CHECK(ss_diag_client_init(&s,SS_SIMULATED,&e)==1);CHECK(ss_diag_request_build(0x22,0xf187,0,&r)==1);m=parked(0);CHECK(ss_diag_client_begin(&s,&r,0,&m)==SS_DIAG_UNSUPPORTED);
    CHECK(ss_diag_client_observe_default_session(&s,session,6)==1&&s.p2_ms==50&&s.p2_star_ms==5000);session[1]=2;CHECK(ss_diag_client_observe_default_session(&s,session,6)==SS_DIAG_UNSUPPORTED);session[1]=1;session[4]=0xff;CHECK(ss_diag_client_observe_default_session(&s,session,6)==SS_ERROR);
    CHECK(ss_diag_client_begin(&s,&r,0,&m)==1);CHECK(ss_diag_client_take(&s,0,&m,out,3,&n)==1);CHECK(ss_diag_client_poll(&s,UINT64_MAX)==SS_EXPIRED);
    ss_diag_client_disconnect(&s);CHECK(s.mode==SS_DISCONNECTED&&s.result==SS_DIAG_DISCONNECTED);CHECK(ss_diag_client_begin(&s,&r,0,&m)==SS_ERROR);
    e=endpoint(1);CHECK(ss_diag_client_init(&s,SS_SIMULATED,&e)==1);CHECK(ss_diag_request_build(1,12,0,&r)==1);CHECK(ss_diag_client_begin(&s,&r,0,&m)==1);CHECK(ss_diag_client_take(&s,0,&m,out,3,&n)==1);f=source(e.response_id,1);CHECK(ss_diag_client_response(&s,&f,reply,4,1)==1);
    CHECK(ss_diag_client_init(&s,SS_SIMULATED,&e)==1);CHECK(ss_diag_client_begin(&s,&r,UINT64_MAX,&m)==SS_ERROR); /* stale state also fails closed */
    e.request_id=e.response_id;CHECK(ss_diag_client_init(&s,SS_SIMULATED,&e)==SS_DIAG_UNSUPPORTED);
}
static void inventory_tests(void) {
    ss_diag_inventory s;ss_diag_endpoint e=endpoint(0);ss_diag_request r;ss_can_frame f=source(e.response_id,0);uint8_t reply[]={0x41,12,0x1a,0xf8};
    ss_diag_inventory_reset(&s);CHECK(ss_diag_inventory_add(&s,&e)==1);CHECK(ss_diag_inventory_add(&s,&e)==SS_ERROR);CHECK(ss_diag_request_build(1,12,0,&r)==1);
    CHECK(ss_diag_inventory_observe(&s,&f,1,&r,reply,4)==SS_DIAG_UNSUPPORTED);CHECK(ss_diag_inventory_observe(&s,&f,0,&r,reply,4)==1&&s.observed[0]);f.id++;
    CHECK(ss_diag_inventory_observe(&s,&f,0,&r,reply,4)==SS_DIAG_UNSUPPORTED);f.id--;reply[1]=13;CHECK(ss_diag_inventory_observe(&s,&f,0,&r,reply,4)==SS_ERROR);
}
static void client_boundaries(void) {
    ss_diag_endpoint e=endpoint(0);ss_diag_client s;ss_diag_request r;ss_motion m=parked(0);ss_can_frame f=source(e.response_id,0);uint8_t out[3],response[5]={0x42,12,0,0x1a,0xf8};size_t n;unsigned i;char code[6];int present;
    uint8_t cause[]={0x42,2,0,1,0x33};
    CHECK(ss_obd_freeze_dtc(cause,5,0,code,&present)==1&&present==1&&!strcmp(code,"P0133"));cause[3]=cause[4]=0;
    CHECK(ss_obd_freeze_dtc(cause,5,0,code,&present)==1&&!present&&!code[0]);CHECK(ss_obd_freeze_dtc(cause,5,1,code,&present)==SS_ERROR);
    CHECK(ss_diag_client_init(&s,SS_SIMULATED,&e)==1);
    for(i=0;i<40;i++) {
        uint64_t now=i*200;m=parked(now);response[2]=(uint8_t)i;
        CHECK(ss_diag_request_build(2,12,i,&r)==1);CHECK(ss_diag_client_begin(&s,&r,now,&m)==1);CHECK(ss_diag_client_take(&s,now,&m,out,3,&n)==1);CHECK(ss_diag_client_response(&s,&f,response,5,now+1)==1);
    }
    CHECK(ss_diag_client_init(&s,SS_SIMULATED,&e)==1);CHECK(ss_diag_request_build(1,12,0,&r)==1);m=parked(0);CHECK(ss_diag_client_begin(&s,&r,0,&m)==1);
    CHECK(ss_diag_client_take(&s,1001,&m,out,3,&n)==SS_ERROR&&n==0&&s.phase==SS_DIAG_FAILED);
    CHECK(ss_diag_client_init(&s,SS_SIMULATED,&e)==1);CHECK(ss_diag_client_begin(&s,&r,0,&m)==1);s.mode=SS_LIVE_QUALIFIED;CHECK(ss_diag_client_take(&s,0,&m,out,3,&n)==SS_ERROR&&n==0);
    e.capabilities=SS_DIAG_CLASSICAL_CAN;CHECK(ss_diag_client_init(&s,SS_SIMULATED,&e)==1);CHECK(ss_diag_client_begin(&s,&r,0,&m)==SS_DIAG_UNSUPPORTED);
}
static void malformed_vectors(void) {
    uint32_t seed=0x53434e37u;uint8_t bytes[SS_DIAG_REPLY_BYTES],fc[3];ss_can_frame f;ss_obd_dtcs dtcs;ss_uds_dtcs udtc;ss_diag_request r;
    size_t i,j,n;double value;char vin[18];const uint8_t *id;size_t size;
    CHECK(sizeof(ss_diag_client)<2048);CHECK(sizeof(ss_isotp_tx)<8192);CHECK(sizeof(ss_diag_inventory)<1024);
    CHECK(ss_diag_request_build(1,12,0,&r)==1);
    for(i=0;i<5000;i++) {
        for(j=0;j<sizeof(bytes);j++){seed^=seed<<13;seed^=seed>>17;seed^=seed<<5;bytes[j]=(uint8_t)seed;}
        n=i%(sizeof(bytes)+1);
        (void)ss_can_record_decode(bytes,n,&f);
        (void)ss_obd_value(bytes,n,1,12,0,&value);
        (void)ss_obd_value(bytes,n,2,12,0,&value);
        (void)ss_obd_dtc_response(bytes,n,3,1,&dtcs);
        (void)ss_obd_dtc_response(bytes,n,7,0,&dtcs);
        (void)ss_uds_dtc_response(bytes,n,&udtc);
        (void)ss_obd_vin(bytes,n,vin);
        (void)ss_uds_identifier(bytes,n,0xf187,&id,&size);
        (void)ss_diag_response_matches(&r,bytes,n);
        CHECK(ss_isotp_flow_control(bytes[0],bytes[1],bytes[2],fc)==SS_ERROR || (bytes[0]<=2 && (bytes[2]<=0x7f || (bytes[2]>=0xf1&&bytes[2]<=0xf9))));
    }
}
int main(void) {
    can_tests();isotp_tests();obd_tests();uds_tests();client_tests();inventory_tests();client_boundaries();malformed_vectors();
    printf("%u portable diagnostic protocol assertions passed; no physical I/O\n",checks);return 0;
}
