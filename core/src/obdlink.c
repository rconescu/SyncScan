#include "syncscan/obdlink.h"
#include "syncscan/protocol.h"
#include <stdio.h>
#include <string.h>
#include <limits.h>

static int fail(ss_mx *s, int status, int disconnect) {
    if (s) {
        s->result.status=status; s->busy=0;
        if (disconnect) { s->connected=0;s->failed=1;s->original_mx=0;s->confirmed_network=0;s->format_ready=0; }
    }
    return status;
}
int ss_mx_connect(ss_mx *s, int mode, uint64_t now) {
    if (!s) return SS_MX_ERROR;
    memset(s,0,sizeof(*s));s->mode=mode;s->last_event_ms=now;
    if (mode!=SS_SIMULATED) return fail(s,SS_MX_UNSUPPORTED,1);
    s->connected=1;return SS_MX_MORE;
}
void ss_mx_disconnect(ss_mx *s) { if (s) (void)fail(s,SS_MX_DISCONNECTED,1); }
static unsigned preset(int command) {
    switch(command) {case SS_MX_HS11:return 33;case SS_MX_HS29:return 34;case SS_MX_MS11:return 53;case SS_MX_MS29:return 54;default:return 0;}
}
static unsigned preset_bit(unsigned value) {
    switch(value) {case 33:return 1;case 34:return 2;case 53:return 4;case 54:return 8;default:return 0;}
}
int ss_mx_observed_preset(const ss_mx *s,unsigned value) {
    return s && s->mode==SS_SIMULATED && s->connected && s->original_mx && (s->observed_presets&preset_bit(value))!=0;
}
static unsigned formatting_bit(int command) {
    switch(command) {case SS_MX_ECHO_OFF:return 1;case SS_MX_LINEFEEDS_OFF:return 2;case SS_MX_SPACES_ON:return 4;case SS_MX_HEADERS_OFF:return 8;case SS_MX_BOUND_TIMEOUT:return 16;default:return 0;}
}
int ss_mx_begin(ss_mx *s,int command,uint8_t pid,uint64_t now,unsigned timeout,
                char *out,size_t capacity,size_t *written) {
    const char *text=NULL;char generated[24];size_t length;uint8_t request[2]={1,pid};
    if (written) *written=0;
    if (!s||!out||!written) return SS_MX_ERROR;
    if (s->mode!=SS_SIMULATED) return SS_MX_UNSUPPORTED;
    if (!s->connected||s->failed) return SS_MX_DISCONNECTED;
    if (now<s->last_event_ms) return fail(s,SS_MX_MALFORMED,1);
    if (s->busy||!s->prompt_seen) return SS_MX_NOT_READY;
    if (timeout<50||timeout>5000||now>UINT64_MAX-timeout) return SS_MX_ERROR;
    if (command!=SS_MX_HARDWARE && command!=SS_MX_ELM_VERSION && !s->original_mx) return SS_MX_NOT_READY;
    if (s->command_seen && now-s->last_start_ms<SS_MX_MIN_INTERVAL_MS) return SS_MX_RATE_LIMIT;
    switch(command) {
        case SS_MX_HARDWARE:text="STDI";break;
        case SS_MX_FIRMWARE:text="STI";break;
        case SS_MX_ELM_VERSION:text="ATI";break;
        case SS_MX_ECHO_OFF:text="ATE0";break;
        case SS_MX_LINEFEEDS_OFF:text="ATL0";break;
        case SS_MX_SPACES_ON:text="ATS1";break;
        case SS_MX_HEADERS_OFF:text="ATH0";break;
        case SS_MX_BOUND_TIMEOUT:text="STPTO 1000";break;
        case SS_MX_HS11:case SS_MX_HS29:case SS_MX_MS11:case SS_MX_MS29:
            (void)snprintf(generated,sizeof(generated),"STP %u",preset(command));text=generated;break;
        case SS_MX_REPORT_NETWORK:text="STPR";break;
        case SS_MX_READ_PID:case SS_MX_READ_VIN:
            if (s->format_ready!=SS_MX_FORMAT_READY || !s->confirmed_network) return SS_MX_NOT_READY;
            if(command==SS_MX_READ_VIN){request[0]=9;request[1]=2;}
            if(!ss_request_allowed(request,2)) return SS_MX_UNSUPPORTED;
            if(s->seen_pid[request[1]] && now-s->last_pid_ms[request[1]]<SS_MX_PID_INTERVAL_MS) return SS_MX_RATE_LIMIT;
            (void)snprintf(generated,sizeof(generated),"%02X%02X",request[0],request[1]);text=generated;break;
        default:return SS_MX_UNSUPPORTED;
    }
    length=strlen(text);
    if (length+2>capacity || length>=sizeof(s->command_text)) return SS_MX_ERROR;
    memcpy(out,text,length);out[length]='\r';out[length+1]='\0';*written=length+1;
    memcpy(s->command_text,text,length+1);s->pending=command;s->pending_pid=request[1];
    s->deadline_ms=now+timeout;s->last_start_ms=now;s->last_event_ms=now;s->command_seen=1;
    s->size=0;s->buffer[0]='\0';s->prompt_seen=0;s->busy=1;
    memset(&s->result,0,sizeof(s->result));s->result.command=command;
    if(command==SS_MX_READ_PID||command==SS_MX_READ_VIN){s->seen_pid[request[1]]=1;s->last_pid_ms[request[1]]=now;}
    if(preset(command)){s->selected_network=0;s->confirmed_network=0;}
    return SS_MX_MORE;
}
static int printable_version(const char *s,const char *prefix) {
    size_t n=strlen(prefix);int digits=0, previous_dot=1;
    if(strncmp(s,prefix,n)!=0)return 0;
    s+=n;
    for(;*s;s++) {if(*s>='0'&&*s<='9'){digits=1;previous_dot=0;}else if(*s!='.'||previous_dot)return 0;else previous_dot=1;}
    return digits&&!previous_dot;
}
static int parse(ss_mx *s) {
    char *lines[32],*p=s->buffer,*start=p;size_t count=0,i;char *data=NULL;unsigned network;
    /* The startup banner is not device identity. A prompt merely unlocks STDI. */
    if(!s->busy){s->size=0;s->buffer[0]='\0';return SS_MX_COMPLETE;}
    while(1) {
        if(*p=='\r'||*p=='\n'||!*p) {
            char end=*p;char *last=p;
            while(last>start && (last[-1]==' '||last[-1]=='\t'))last--;
            *last='\0';while(*start==' '||*start=='\t')start++;
            if(*start){if(count==32)return fail(s,SS_MX_MALFORMED,1);lines[count++]=start;}
            if(!end)break;
            *p='\0';start=p+1;
        }
        p++;
    }
    for(i=0;i<count;i++) {
        if(i==0 && strcmp(lines[i],s->command_text)==0)continue;
        if(strcmp(lines[i],"SEARCHING...")==0 && (s->pending==SS_MX_READ_PID||s->pending==SS_MX_READ_VIN))continue;
        if(strcmp(lines[i],"NO DATA")==0)return fail(s,SS_MX_NO_DATA,0);
        if(strcmp(lines[i],"?")==0)return fail(s,SS_MX_UNSUPPORTED,0);
        if(strcmp(lines[i],"BUFFER FULL")==0)return fail(s,SS_MX_BUFFER_FULL,0);
        if(strcmp(lines[i],"BUS ERROR")==0||strcmp(lines[i],"CAN ERROR")==0||strcmp(lines[i],"UNABLE TO CONNECT")==0||strcmp(lines[i],"BUS BUSY")==0||strcmp(lines[i],"STOPPED")==0)
            return fail(s,SS_MX_BUS_ERROR,1);
        if(data)return fail(s,SS_MX_MALFORMED,1); /* No guessed multi-ECU concatenation. */
        data=lines[i];
    }
    if(!data)return fail(s,SS_MX_MALFORMED,1);
    if(s->pending==SS_MX_HARDWARE) {
        if(!printable_version(data,"OBDLink MX r"))return fail(s,SS_MX_UNSUPPORTED,1);
        if(strlen(data)>=sizeof(s->result.hardware))return fail(s,SS_MX_MALFORMED,1);
        strcpy(s->result.hardware,data);s->original_mx=1;
    } else if(s->pending==SS_MX_FIRMWARE) {
        size_t j=3;if(strncmp(data,"STN",3)!=0)return fail(s,SS_MX_MALFORMED,1);
        while(data[j]>='0'&&data[j]<='9')j++;
        if(j==3||j>10||strncmp(data+j," v",2)!=0||!printable_version(data+j+2,"")||strlen(data)>=sizeof(s->result.firmware))return fail(s,SS_MX_MALFORMED,1);
        strcpy(s->result.firmware,data);
    } else if(s->pending==SS_MX_ELM_VERSION) {
        if(strncmp(data,"ELM327 v",8)!=0||strlen(data)>63)return fail(s,SS_MX_MALFORMED,1);
    } else if(s->pending==SS_MX_REPORT_NETWORK) {
        if(strlen(data)!=2||data[0]<'0'||data[0]>'9'||data[1]<'0'||data[1]>'9')return fail(s,SS_MX_MALFORMED,1);
        network=(unsigned)(data[0]-'0')*10u+(unsigned)(data[1]-'0');
        if(!preset_bit(network)||network!=s->selected_network)return fail(s,SS_MX_UNSUPPORTED,1);
        s->confirmed_network=network;s->result.reported_network=network;
    } else if(s->pending==SS_MX_READ_PID||s->pending==SS_MX_READ_VIN) {
        uint8_t expected=(uint8_t)(s->pending==SS_MX_READ_PID?0x41:0x49);size_t n=0;
        /* ELM autoformatted single payload only. CAF indexed multi-frame and
         * headered/ambiguous ECU output remain unsupported, never guessed. */
        int hi=-1;const unsigned char *c=(const unsigned char*)data;
        for(;*c;c++) {
            int d=(*c>='0'&&*c<='9')?*c-'0':(*c>='A'&&*c<='F')?*c-'A'+10:(*c>='a'&&*c<='f')?*c-'a'+10:-1;
            if(*c==' '||*c=='\t'){if(hi>=0)return fail(s,SS_MX_MALFORMED,1);continue;}
            if(d<0)return fail(s,SS_MX_MALFORMED,1);
            if(hi<0)hi=d;else {if(n==SS_MX_PAYLOAD)return fail(s,SS_MX_BUFFER_FULL,1);s->result.payload[n++]=(uint8_t)((hi<<4)|d);hi=-1;}
        }
        if(hi>=0||n<2||s->result.payload[0]!=expected||s->result.payload[1]!=s->pending_pid)return fail(s,SS_MX_MALFORMED,1);
        if(s->pending==SS_MX_READ_PID) {
            size_t required=(s->pending_pid==0||s->pending_pid==32||s->pending_pid==64)?6:
                (s->pending_pid==12||s->pending_pid==66)?4:3;
            if(n!=required)return fail(s,SS_MX_MALFORMED,1);
        } else {
            size_t j;
            if(n!=20||s->result.payload[2]!=1)return fail(s,SS_MX_MALFORMED,1);
            for(j=3;j<n;j++){unsigned char value=s->result.payload[j];if(!((value>='0'&&value<='9')||(value>='A'&&value<='Z'&&value!='I'&&value!='O'&&value!='Q')))return fail(s,SS_MX_MALFORMED,1);}
        }
        s->result.payload_size=n;
    } else {
        if(strcmp(data,"OK")!=0)return fail(s,SS_MX_MALFORMED,1);
        s->format_ready|=formatting_bit(s->pending);
        if(preset(s->pending)){s->selected_network=preset(s->pending);s->observed_presets|=preset_bit(s->selected_network);}
    }
    s->busy=0;s->result.status=SS_MX_COMPLETE;return SS_MX_COMPLETE;
}
int ss_mx_tick(ss_mx *s,uint64_t now) {
    if(!s)return SS_MX_ERROR;
    if(s->mode!=SS_SIMULATED)return SS_MX_UNSUPPORTED;
    if(!s->connected||s->failed)return SS_MX_DISCONNECTED;
    if(now<s->last_event_ms)return fail(s,SS_MX_MALFORMED,1);
    s->last_event_ms=now;
    if(s->busy&&now>=s->deadline_ms)return fail(s,SS_MX_TIMEOUT,1);
    return s->busy?SS_MX_MORE:SS_MX_COMPLETE;
}
int ss_mx_feed(ss_mx *s,const char *raw,size_t length,uint64_t now) {
    size_t i;int result=SS_MX_MORE;
    if(!s||(!raw&&length))return SS_MX_ERROR;
    result=ss_mx_tick(s,now);if(result<0)return result;
    if(!length)return SS_MX_MORE;
    for(i=0;i<length;i++) {
        unsigned char c=(unsigned char)raw[i];
        if(s->prompt_seen) {if(c!='\r'&&c!='\n'&&c!=' '&&c!='\t')return fail(s,SS_MX_MALFORMED,1);continue;}
        if(c=='>'){s->buffer[s->size]='\0';result=parse(s);s->prompt_seen=1;continue;}
        if(c>126||(c<32&&c!='\r'&&c!='\n'&&c!='\t'))return fail(s,SS_MX_MALFORMED,1);
        if(s->size==SS_MX_BUFFER)return fail(s,SS_MX_BUFFER_FULL,1);
        s->buffer[s->size++]=(char)c;
    }
    return result;
}
size_t ss_mx_state_size(void) { return sizeof(ss_mx); }
int ss_mx_result_copy(const ss_mx *s,ss_mx_result *out) {
    if(!s||!out)return SS_MX_ERROR;
    *out=s->result;return SS_MX_COMPLETE;
}
