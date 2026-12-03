#include "syncscan/diagnostics.h"
#include <math.h>
#include <string.h>

int ss_can_frame_valid(const ss_can_frame *f) {
    if (!f || f->extended > 1 || f->remote > 1 || f->length > 8) return 0;
    return f->id <= (f->extended ? UINT32_C(0x1fffffff) : UINT32_C(0x7ff));
}
int ss_can_record_encode(const ss_can_frame *f, uint8_t out[SS_CAN_RECORD_BYTES]) {
    if (!out || !ss_can_frame_valid(f)) return SS_ERROR;
    memset(out,0,SS_CAN_RECORD_BYTES);
    out[0]=(uint8_t)(f->id>>24); out[1]=(uint8_t)(f->id>>16);
    out[2]=(uint8_t)(f->id>>8); out[3]=(uint8_t)f->id;
    out[4]=(uint8_t)(f->extended | (f->remote<<1)); out[5]=f->length;
    if (!f->remote) memcpy(out+6,f->data,f->length);
    return SS_COMPLETE;
}
int ss_can_record_decode(const uint8_t *p,size_t n,ss_can_frame *out) {
    ss_can_frame f; size_t i;
    if (!p || !out || n!=SS_CAN_RECORD_BYTES || (p[4]&0xfc)) return SS_ERROR;
    memset(&f,0,sizeof(f));
    f.id=((uint32_t)p[0]<<24)|((uint32_t)p[1]<<16)|((uint32_t)p[2]<<8)|p[3];
    f.extended=p[4]&1; f.remote=(p[4]>>1)&1; f.length=p[5];
    if (!ss_can_frame_valid(&f)) return SS_ERROR;
    for (i=f.remote?0:f.length;i<8;i++) if(p[6+i]) return SS_ERROR;
    if(!f.remote) memcpy(f.data,p+6,f.length);
    *out=f; return SS_COMPLETE;
}
int ss_can_frame_matches(const ss_can_frame *f,uint32_t id,int extended) {
    return ss_can_frame_valid(f) && (extended==0 || extended==1) && f->id==id && f->extended==extended && !f->remote;
}

void ss_isotp_tx_reset(ss_isotp_tx *s) { if(s) memset(s,0,sizeof(*s)); }
static int tp_fail(ss_isotp_tx *s,int code) { if(s) s->phase=SS_TP_FAILED; return code; }
static int tp_clock(ss_isotp_tx *s,uint64_t now) {
    if(now<s->last_clock_us || now<s->started_us || now-s->started_us>SS_ISOTP_TX_TOTAL_US) return tp_fail(s,SS_EXPIRED);
    s->last_clock_us=now;
    if(s->phase==SS_TP_WAIT_FC && now-s->wait_started_us>SS_ISOTP_TX_TIMEOUT_US) return tp_fail(s,SS_EXPIRED);
    if(s->phase==SS_TP_CONSECUTIVE && now-s->last_frame_us>SS_ISOTP_TX_TIMEOUT_US) return tp_fail(s,SS_EXPIRED);
    return SS_MORE;
}
static int stmin_us(unsigned value,uint32_t *out) {
    if(value<=0x7f) *out=value*1000u;
    else if(value>=0xf1 && value<=0xf9) *out=(value-0xf0)*100u;
    else return SS_ERROR;
    return SS_COMPLETE;
}
int ss_isotp_tx_begin(ss_isotp_tx *s,const uint8_t *p,size_t n,uint64_t now) {
    if(!s || !p || !n || n>SS_ISOTP_MAX) return SS_ERROR;
    if(s->phase!=SS_TP_IDLE && s->phase!=SS_TP_DONE && s->phase!=SS_TP_FAILED) return SS_ERROR;
    ss_isotp_tx_reset(s); memcpy(s->data,p,n);s->length=n;s->sequence=1;
    s->started_us=s->last_clock_us=s->last_frame_us=now;s->phase=SS_TP_FIRST;
    return SS_COMPLETE;
}
int ss_isotp_tx_next(ss_isotp_tx *s,uint64_t now,uint8_t frame[8],size_t *n) {
    size_t count;
    if(n) *n=0;
    if(!s || !frame || !n) return SS_ERROR;
    if(s->phase==SS_TP_DONE) return SS_COMPLETE;
    if(s->phase==SS_TP_IDLE || s->phase==SS_TP_FAILED) return SS_ERROR;
    if(tp_clock(s,now)<0) return SS_EXPIRED;
    if(s->phase==SS_TP_WAIT_FC || now<s->due_us) return SS_MORE;
    memset(frame,0,8);
    if(s->phase==SS_TP_FIRST) {
        if(s->length<=7) {
            frame[0]=(uint8_t)s->length;memcpy(frame+1,s->data,s->length);*n=s->length+1;
            s->sent=s->length;s->phase=SS_TP_DONE;
        } else {
            frame[0]=(uint8_t)(0x10|(s->length>>8));frame[1]=(uint8_t)s->length;
            memcpy(frame+2,s->data,6);*n=8;s->sent=6;s->phase=SS_TP_WAIT_FC;s->wait_started_us=now;
        }
    } else if(s->phase==SS_TP_CONSECUTIVE) {
        if(s->sent>=s->length || s->length>SS_ISOTP_MAX) return tp_fail(s,SS_ERROR);
        count=s->length-s->sent;if(count>7)count=7;
        frame[0]=(uint8_t)(0x20|s->sequence);memcpy(frame+1,s->data+s->sent,count);*n=count+1;
        s->sequence=(uint8_t)((s->sequence+1)&15);s->sent+=count;s->block_sent++;
        if(s->sent==s->length) s->phase=SS_TP_DONE;
        else if(s->block_size && s->block_sent==s->block_size) {s->phase=SS_TP_WAIT_FC;s->wait_started_us=now;s->waits=0;}
        else {if(now>UINT64_MAX-s->stmin_us)return tp_fail(s,SS_ERROR);s->due_us=now+s->stmin_us;}
    } else return tp_fail(s,SS_ERROR);
    s->last_frame_us=now;return SS_ISOTP_FRAME_READY;
}
int ss_isotp_tx_flow(ss_isotp_tx *s,const uint8_t *frame,size_t n,uint64_t now) {
    uint32_t separation;unsigned status;
    if(!s || !frame || n<3 || n>8) return tp_fail(s,SS_ERROR);
    if(s->phase!=SS_TP_WAIT_FC || (frame[0]>>4)!=3) return tp_fail(s,SS_ERROR);
    if(tp_clock(s,now)<0) return SS_EXPIRED;
    status=frame[0]&15;
    if(status==2) return tp_fail(s,SS_DIAG_NEGATIVE);
    if(status==1) {
        if(s->waits>=3) return tp_fail(s,SS_ERROR);
        s->waits++;s->wait_started_us=now;return SS_MORE;
    }
    if(status || stmin_us(frame[2],&separation)<0 || now>UINT64_MAX-separation) return tp_fail(s,SS_ERROR);
    s->block_size=frame[1];s->block_sent=0;s->stmin_us=separation;s->due_us=now+separation;
    s->last_frame_us=now;s->phase=SS_TP_CONSECUTIVE;
    return SS_COMPLETE;
}
int ss_isotp_flow_control(unsigned status,unsigned bs,unsigned stmin,uint8_t out[3]) {
    uint32_t separation;
    if(!out || status>2 || bs>255 || stmin_us(stmin,&separation)<0) return SS_ERROR;
    out[0]=(uint8_t)(0x30|status);out[1]=(uint8_t)bs;out[2]=(uint8_t)stmin;return SS_COMPLETE;
}
void ss_isotp_tx_disconnect(ss_isotp_tx *s) { if(s){memset(s->data,0,sizeof(s->data));s->phase=SS_TP_FAILED;s->sent=s->length=0;} }

static int pid_width(unsigned pid) {
    switch(pid) {
    case 0:case 0x20:case 0x40:return 4;
    case 4:case 5:case 0x0b:case 0x0d:case 0x0f:case 0x11:case 0x2f:case 0x33:case 0x46:case 0x5c:return 1;
    case 2:case 0x0c:case 0x10:case 0x1f:case 0x21:case 0x31:case 0x42:case 0x5e:return 2;
    default:return 0;
    }
}
static int identity_did(unsigned did) {return did==0xf187 || did==0xf188 || did==0xf189 || did==0xf190 || did==0xf191;}
int ss_diag_request_build(unsigned service,unsigned parameter,unsigned frame,ss_diag_request *out) {
    ss_diag_request r;
    if(!out || service>255 || parameter>65535 || frame>255) return SS_ERROR;
    memset(&r,0,sizeof(r));r.data[0]=(uint8_t)service;
    if(service==1 || service==2) {
        if(parameter>255 || !pid_width(parameter) || (service==1 && (frame || parameter==2)))return SS_DIAG_UNSUPPORTED;
        r.data[1]=(uint8_t)parameter;r.size=2;
        if(service==2){r.data[2]=(uint8_t)frame;r.size=3;}
    } else if(service==3 || service==7 || service==0x0a) {
        if(parameter || frame) return SS_DIAG_UNSUPPORTED;
        r.size=1;
    } else if(service==9 && parameter==2 && !frame) {r.data[1]=2;r.size=2;}
    else if(service==0x22 && identity_did(parameter) && !frame) {r.data[1]=(uint8_t)(parameter>>8);r.data[2]=(uint8_t)parameter;r.size=3;}
    else if(service==0x19 && parameter<=255 && !frame) {r.data[1]=2;r.data[2]=(uint8_t)parameter;r.size=3;}
    else return SS_DIAG_UNSUPPORTED;
    *out=r;return SS_COMPLETE;
}
int ss_diag_request_valid(const ss_diag_request *r) {
    ss_diag_request canonical;unsigned parameter=0,frame=0;size_t i;
    if(!r || r->size<1 || r->size>SS_DIAG_REQUEST_BYTES) return 0;
    for(i=r->size;i<SS_DIAG_REQUEST_BYTES;i++)if(r->data[i])return 0;
    if(r->data[0]==0x22 && r->size==3) parameter=((unsigned)r->data[1]<<8)|r->data[2];
    else if(r->data[0]==0x19 && r->size==3 && r->data[1]==2) parameter=r->data[2];
    else if(r->size>=2) {parameter=r->data[1];if(r->size==3)frame=r->data[2];}
    if(ss_diag_request_build(r->data[0],parameter,frame,&canonical)!=SS_COMPLETE) return 0;
    return canonical.size==r->size && memcmp(canonical.data,r->data,r->size)==0;
}
int ss_obd_pid_supported(const uint8_t *p,size_t n,unsigned pid) {
    unsigned base,delta;
    if(!p || n!=6 || p[0]!=0x41 || (p[1]!=0 && p[1]!=0x20 && p[1]!=0x40) || pid>255) return SS_ERROR;
    base=p[1];if(pid<=base || pid>base+32)return SS_ERROR;
    delta=pid-base-1;return (p[2+delta/8]>>(7-delta%8))&1;
}
int ss_obd_value(const uint8_t *p,size_t n,unsigned service,unsigned pid,unsigned frame,double *out) {
    size_t offset;int width;double a,b=0,value;
    if(!p || !out || (service!=1 && service!=2) || pid>255 || frame>255) return SS_ERROR;
    offset=service==1?2:3;width=pid_width(pid);
    if(!width || pid==0 || pid==0x20 || pid==0x40 || pid==2 || n!=offset+(size_t)width || p[0]!=service+0x40 || p[1]!=pid || (service==2 && p[2]!=frame)) return SS_ERROR;
    a=p[offset];if(width==2)b=p[offset+1];
    switch(pid) {
    case 4:case 0x11:case 0x2f:value=a*100.0/255.0;break;
    case 5:case 0x0f:case 0x46:case 0x5c:value=a-40.0;break;
    case 0x0c:value=(a*256.0+b)/4.0;break;
    case 0x10:value=(a*256.0+b)/100.0;break;
    case 0x42:value=(a*256.0+b)/1000.0;break;
    case 0x5e:value=(a*256.0+b)/20.0;break;
    case 0x1f:case 0x21:case 0x31:value=a*256.0+b;break;
    case 0x0b:case 0x0d:case 0x33:value=a;break;
    default:return SS_ERROR;
    }
    *out=value;return SS_COMPLETE;
}
int ss_obd_freeze_dtc(const uint8_t *p,size_t n,unsigned frame,char code[6],int *present) {
    char value[6];
    if(!p || !code || !present || frame>255 || n!=5 || p[0]!=0x42 || p[1]!=2 || p[2]!=frame)return SS_ERROR;
    if(!p[3] && !p[4]){code[0]=0;*present=0;return SS_COMPLETE;}
    if(ss_dtc_format(p[3],p[4],value,sizeof(value))!=SS_COMPLETE)return SS_ERROR;
    memcpy(code,value,6);*present=1;return SS_COMPLETE;
}
int ss_obd_dtc_response(const uint8_t *p,size_t n,unsigned service,int counted,ss_obd_dtcs *out) {
    ss_obd_dtcs result;size_t start,count,i,j;int padding=0;
    if(!p || !out || (service!=3 && service!=7 && service!=0x0a) || (counted!=0 && counted!=1) || n<1 || n>SS_DIAG_REPLY_BYTES || p[0]!=service+0x40)return SS_ERROR;
    memset(&result,0,sizeof(result));start=counted?2:1;
    if(n<start)return SS_ERROR;
    if(counted){count=p[1];if(count>SS_DIAG_MAX_DTCS || count>(n-start)/2)return SS_ERROR;for(i=start+count*2;i<n;i++)if(p[i])return SS_ERROR;}
    else {if((n-1)%2)return SS_ERROR;count=(n-1)/2;if(count>SS_DIAG_MAX_DTCS)return SS_ERROR;}
    for(i=0;i<count;i++) {
        uint8_t hi=p[start+i*2],lo=p[start+i*2+1];
        if(!hi && !lo){if(counted)return SS_ERROR;padding=1;continue;}
        if(padding)return SS_ERROR;
        if(ss_dtc_format(hi,lo,result.code[result.count],6)!=SS_COMPLETE)return SS_ERROR;
        for(j=0;j<result.count;j++)if(!strcmp(result.code[j],result.code[result.count]))return SS_ERROR;
        result.count++;
    }
    *out=result;return SS_COMPLETE;
}
int ss_uds_dtc_response(const uint8_t *p,size_t n,ss_uds_dtcs *out) {
    ss_uds_dtcs result;size_t i,j,count;
    if(!p || !out || n<3 || n>SS_DIAG_REPLY_BYTES || p[0]!=0x59 || p[1]!=2 || (n-3)%4)return SS_ERROR;
    count=(n-3)/4;if(count>SS_DIAG_MAX_DTCS)return SS_ERROR;
    memset(&result,0,sizeof(result));result.available_status=p[2];result.count=count;
    for(i=0;i<count;i++) {
        size_t at=3+i*4;result.dtcs[i].code=((uint32_t)p[at]<<16)|((uint32_t)p[at+1]<<8)|p[at+2];result.dtcs[i].status=p[at+3];
        if(result.dtcs[i].status & (uint8_t)~result.available_status)return SS_ERROR;
        for(j=0;j<i;j++)if(result.dtcs[j].code==result.dtcs[i].code)return SS_ERROR;
    }
    *out=result;return SS_COMPLETE;
}
static int vin_bytes(const uint8_t *p,size_t n,char out[18]) {
    size_t i;
    if(!p || !out || n!=17)return SS_ERROR;
    for(i=0;i<17;i++)if(!((p[i]>='A' && p[i]<='Z' && p[i]!='I' && p[i]!='O' && p[i]!='Q') || (p[i]>='0' && p[i]<='9')))return SS_ERROR;
    memcpy(out,p,17);out[17]=0;return SS_COMPLETE;
}
int ss_obd_vin(const uint8_t *p,size_t n,char out[18]) {
    if(!p || n!=20 || p[0]!=0x49 || p[1]!=2 || p[2]!=1)return SS_ERROR;
    return vin_bytes(p+3,17,out);
}
int ss_uds_identifier(const uint8_t *p,size_t n,unsigned did,const uint8_t **value,size_t *size) {
    char vin[18];
    if(!p || !value || !size || n<4 || n>515 || !identity_did(did) || p[0]!=0x62 || p[1]!=(did>>8) || p[2]!=(did&255))return SS_ERROR;
    if(did==0xf190 && vin_bytes(p+3,n-3,vin)!=SS_COMPLETE)return SS_ERROR;
    *value=p+3;*size=n-3;return SS_COMPLETE;
}
int ss_diag_response_matches(const ss_diag_request *r,const uint8_t *p,size_t n) {
    double value;ss_obd_dtcs obd;ss_uds_dtcs uds;char vin[18];const uint8_t *id;size_t size;
    if(!ss_diag_request_valid(r) || !p || !n || n>SS_DIAG_REPLY_BYTES)return SS_ERROR;
    if(p[0]==0x7f){if(n!=3 || p[1]!=r->data[0] || p[2]==0)return SS_ERROR;return p[2]==0x78?SS_MORE:SS_DIAG_NEGATIVE;}
    if(p[0]!=r->data[0]+0x40)return SS_ERROR;
    switch(r->data[0]) {
    case 1:case 2:
        if(r->data[1]==0 || r->data[1]==0x20 || r->data[1]==0x40 || r->data[1]==2) {
            size=r->data[0]==1?2:3;
            return n==size+(size_t)pid_width(r->data[1]) && p[1]==r->data[1] && (size==2 || p[2]==r->data[2])?SS_COMPLETE:SS_ERROR;
        }
        return ss_obd_value(p,n,r->data[0],r->data[1],r->size==3?r->data[2]:0,&value);
    case 3:case 7:case 0x0a:return ss_obd_dtc_response(p,n,r->data[0],1,&obd);
    case 9:return ss_obd_vin(p,n,vin);
    case 0x19:return ss_uds_dtc_response(p,n,&uds);
    case 0x22:return ss_uds_identifier(p,n,((unsigned)r->data[1]<<8)|r->data[2],&id,&size);
    default:return SS_ERROR;
    }
}
int ss_diag_unit_convert(double value,int quantity,int imperial,double *out) {
    double result;
    if(!out || !isfinite(value) || (imperial!=0 && imperial!=1))return SS_ERROR;
    switch(quantity) {
    case SS_QUANTITY_SPEED:result=imperial?value/1.609344:value;break;
    case SS_QUANTITY_TEMPERATURE:result=imperial?value*1.8+32.0:value;break;
    case SS_QUANTITY_PRESSURE:result=imperial?value/6.894757293168:value;break;
    case SS_QUANTITY_VOLUME:result=imperial?value/3.785411784:value;break;
    default:return SS_ERROR;
    }
    if(!isfinite(result))return SS_ERROR;
    *out=result;return SS_COMPLETE;
}

static int endpoint_valid(const ss_diag_endpoint *e) {
    return e && e->extended<=1 && e->network<=1 && e->request_id!=e->response_id && e->request_id<=(e->extended?0x1fffffffu:0x7ffu) && e->response_id<=(e->extended?0x1fffffffu:0x7ffu) && (e->capabilities&SS_DIAG_CLASSICAL_CAN) && !(e->capabilities&~7u);
}
int ss_diag_client_init(ss_diag_client *s,int mode,const ss_diag_endpoint *e) {
    if(!s)return SS_ERROR;
    memset(s,0,sizeof(*s));s->mode=SS_DISCONNECTED;s->phase=SS_DIAG_FAILED;
    if(mode!=SS_SIMULATED || !endpoint_valid(e))return SS_DIAG_UNSUPPORTED;
    s->mode=mode;s->endpoint=*e;s->p2_ms=50;s->p2_star_ms=5000;s->phase=SS_DIAG_IDLE;return SS_COMPLETE;
}
int ss_diag_client_observe_default_session(ss_diag_client *s,const uint8_t *p,size_t n) {
    unsigned p2,p2star;
    if(!s || s->mode!=SS_SIMULATED || !p || (s->phase==SS_DIAG_WAITING || s->phase==SS_DIAG_QUEUED))return SS_ERROR;
    if(n==4 && p[0]==0x62 && p[1]==0xf1 && p[2]==0x86 && p[3]==1){s->session_observed=1;return SS_COMPLETE;}
    if(n!=6 || p[0]!=0x50 || p[1]!=1)return SS_DIAG_UNSUPPORTED;
    p2=((unsigned)p[2]<<8)|p[3];p2star=(((unsigned)p[4]<<8)|p[5])*10u;
    if(!p2 || p2>10000 || p2star<p2 || p2star>60000)return SS_ERROR;
    s->p2_ms=p2;s->p2_star_ms=p2star;s->session_observed=1;return SS_COMPLETE;
}
static int motion_ok(const ss_motion *motion,uint64_t now) {
    ss_motion current;
    if(!motion)return 0;
    current=*motion;current.now_ms=now;
    return ss_motion_check(&current,SS_ACTIVE_DIAGNOSTICS)==0;
}
int ss_diag_client_begin(ss_diag_client *s,const ss_diag_request *r,uint64_t now,const ss_motion *motion) {
    unsigned service;uint32_t key;size_t i,slot=SS_DIAG_RATE_SLOTS;
    if(!s || s->mode!=SS_SIMULATED || !ss_diag_request_valid(r) || !endpoint_valid(&s->endpoint) || !motion_ok(motion,now) || s->phase==SS_DIAG_WAITING || s->phase==SS_DIAG_QUEUED)return SS_ERROR;
    if(now<s->last_clock_ms || now>UINT64_MAX-15000)return SS_EXPIRED;
    service=r->data[0];
    if((service==0x19 || service==0x22) && (!(s->endpoint.capabilities&SS_DIAG_UDS) || !s->session_observed))return SS_DIAG_UNSUPPORTED;
    if(service<0x10 && !(s->endpoint.capabilities&SS_DIAG_OBD))return SS_DIAG_UNSUPPORTED;
    if(s->rate_seen && now-s->last_request_ms<200)return SS_MORE;
    key=((uint32_t)r->data[0]<<24)|((uint32_t)r->data[1]<<8)|r->data[2];
    for(i=0;i<SS_DIAG_RATE_SLOTS;i++) {
        if(s->parameter_seen[i] && s->parameter_key[i]==key){slot=i;break;}
        if(!s->parameter_seen[i] && slot==SS_DIAG_RATE_SLOTS)slot=i;
    }
    if(slot==SS_DIAG_RATE_SLOTS){
        for(i=0;i<SS_DIAG_RATE_SLOTS;i++)if(now>=s->last_parameter_ms[i] && now-s->last_parameter_ms[i]>=500 && (slot==SS_DIAG_RATE_SLOTS || s->last_parameter_ms[i]<s->last_parameter_ms[slot]))slot=i;
        if(slot==SS_DIAG_RATE_SLOTS)return SS_MORE;
        s->parameter_seen[slot]=0;
    }
    if(s->parameter_seen[slot] && now-s->last_parameter_ms[slot]<500)return SS_MORE;
    s->rate_seen=s->parameter_seen[slot]=1;s->parameter_key[slot]=key;s->last_parameter_ms[slot]=s->last_request_ms=now;
    s->request=*r;s->last_clock_ms=now;s->overall_ms=now+15000;s->phase=SS_DIAG_QUEUED;s->result=SS_MORE;s->pending_count=0;
    return SS_COMPLETE;
}
int ss_diag_client_take(ss_diag_client *s,uint64_t now,const ss_motion *motion,uint8_t *out,size_t capacity,size_t *written) {
    if(written)*written=0;
    if(!s || !out || !written || s->mode!=SS_SIMULATED || s->phase!=SS_DIAG_QUEUED || !ss_diag_request_valid(&s->request) || capacity<s->request.size)return SS_ERROR;
    if(!motion_ok(motion,now) || now<s->last_clock_ms || now>s->overall_ms || now>UINT64_MAX-s->p2_ms){s->phase=SS_DIAG_FAILED;s->result=SS_ERROR;return SS_ERROR;}
    memcpy(out,s->request.data,s->request.size);*written=s->request.size;s->last_clock_ms=now;s->deadline_ms=now+s->p2_ms;s->phase=SS_DIAG_WAITING;return SS_COMPLETE;
}
int ss_diag_client_poll(ss_diag_client *s,uint64_t now) {
    if(!s || s->mode!=SS_SIMULATED)return SS_ERROR;
    if(s->phase!=SS_DIAG_WAITING && s->phase!=SS_DIAG_QUEUED)return s->result;
    if(now<s->last_clock_ms || now>s->overall_ms || (s->phase==SS_DIAG_WAITING && now>s->deadline_ms)){s->phase=SS_DIAG_FAILED;s->result=SS_EXPIRED;return SS_EXPIRED;}
    s->last_clock_ms=now;return SS_MORE;
}
int ss_diag_client_response(ss_diag_client *s,const ss_can_frame *source,const uint8_t *p,size_t n,uint64_t now) {
    int result;
    if(!s || s->phase!=SS_DIAG_WAITING || s->mode!=SS_SIMULATED || !ss_can_frame_matches(source,s->endpoint.response_id,s->endpoint.extended))return SS_ERROR;
    if(ss_diag_client_poll(s,now)<0)return s->result;
    result=ss_diag_response_matches(&s->request,p,n);
    if(result==SS_MORE) {
        if(s->pending_count>=3 || now>UINT64_MAX-s->p2_star_ms){s->phase=SS_DIAG_FAILED;s->result=SS_EXPIRED;return SS_EXPIRED;}
        s->pending_count++;s->deadline_ms=now+s->p2_star_ms;
        if(s->deadline_ms>s->overall_ms)s->deadline_ms=s->overall_ms;
        return SS_MORE;
    }
    s->result=result;s->phase=result==SS_COMPLETE?SS_DIAG_DONE:SS_DIAG_FAILED;return result;
}
void ss_diag_client_disconnect(ss_diag_client *s) {if(s){s->phase=SS_DIAG_FAILED;s->result=SS_DIAG_DISCONNECTED;s->session_observed=0;s->mode=SS_DISCONNECTED;memset(&s->request,0,sizeof(s->request));}}
void ss_diag_inventory_reset(ss_diag_inventory *s) {if(s)memset(s,0,sizeof(*s));}
int ss_diag_inventory_add(ss_diag_inventory *s,const ss_diag_endpoint *e) {
    size_t i;
    if(!s || !endpoint_valid(e) || s->count>=SS_DIAG_MAX_MODULES)return SS_ERROR;
    for(i=0;i<s->count;i++)if(s->endpoints[i].network==e->network && s->endpoints[i].extended==e->extended && (s->endpoints[i].request_id==e->request_id || s->endpoints[i].response_id==e->response_id))return SS_ERROR;
    s->endpoints[s->count]=*e;s->observed[s->count++]=0;return SS_COMPLETE;
}
int ss_diag_inventory_observe(ss_diag_inventory *s,const ss_can_frame *f,unsigned network,const ss_diag_request *request,const uint8_t *p,size_t n) {
    size_t i;
    if(!s || s->count>SS_DIAG_MAX_MODULES || network>1 || ss_diag_response_matches(request,p,n)!=SS_COMPLETE)return SS_ERROR;
    for(i=0;i<s->count;i++)if(s->endpoints[i].network==network && ss_can_frame_matches(f,s->endpoints[i].response_id,s->endpoints[i].extended)){s->observed[i]=1;return SS_COMPLETE;}
    return SS_DIAG_UNSUPPORTED;
}
