/* Independent SHA-256/HMAC implementation of FIPS 180-4 and RFC 2104.
 * No external crypto/runtime dependency is required by the portable verifier. */
#include "syncscan/offline.h"
#include <string.h>

typedef struct { uint32_t h[8]; uint64_t bytes; uint8_t block[64]; size_t used; } sha_state;
typedef struct { sha_state inner, outer; } mac_state;
static uint32_t rotr(uint32_t v, unsigned n) { return (v >> n) | (v << (32u - n)); }
static void wipe(void *pointer, size_t size) { volatile uint8_t *p = pointer; while (size--) *p++ = 0; }
static void transform(sha_state *s, const uint8_t block[64]) {
    static const uint32_t k[64] = {
        0x428a2f98u,0x71374491u,0xb5c0fbcfu,0xe9b5dba5u,0x3956c25bu,0x59f111f1u,0x923f82a4u,0xab1c5ed5u,
        0xd807aa98u,0x12835b01u,0x243185beu,0x550c7dc3u,0x72be5d74u,0x80deb1feu,0x9bdc06a7u,0xc19bf174u,
        0xe49b69c1u,0xefbe4786u,0x0fc19dc6u,0x240ca1ccu,0x2de92c6fu,0x4a7484aau,0x5cb0a9dcu,0x76f988dau,
        0x983e5152u,0xa831c66du,0xb00327c8u,0xbf597fc7u,0xc6e00bf3u,0xd5a79147u,0x06ca6351u,0x14292967u,
        0x27b70a85u,0x2e1b2138u,0x4d2c6dfcu,0x53380d13u,0x650a7354u,0x766a0abbu,0x81c2c92eu,0x92722c85u,
        0xa2bfe8a1u,0xa81a664bu,0xc24b8b70u,0xc76c51a3u,0xd192e819u,0xd6990624u,0xf40e3585u,0x106aa070u,
        0x19a4c116u,0x1e376c08u,0x2748774cu,0x34b0bcb5u,0x391c0cb3u,0x4ed8aa4au,0x5b9cca4fu,0x682e6ff3u,
        0x748f82eeu,0x78a5636fu,0x84c87814u,0x8cc70208u,0x90befffau,0xa4506cebu,0xbef9a3f7u,0xc67178f2u
    };
    uint32_t w[64],a,b,c,d,e,f,g,h; size_t i;
    for (i=0;i<16;i++) w[i]=((uint32_t)block[4*i]<<24)|((uint32_t)block[4*i+1]<<16)|((uint32_t)block[4*i+2]<<8)|block[4*i+3];
    for (i=16;i<64;i++) { uint32_t x=w[i-15],y=w[i-2]; w[i]=w[i-16]+(rotr(x,7)^rotr(x,18)^(x>>3))+w[i-7]+(rotr(y,17)^rotr(y,19)^(y>>10)); }
    a=s->h[0];b=s->h[1];c=s->h[2];d=s->h[3];e=s->h[4];f=s->h[5];g=s->h[6];h=s->h[7];
    for (i=0;i<64;i++) { uint32_t t1=h+(rotr(e,6)^rotr(e,11)^rotr(e,25))+((e&f)^((~e)&g))+k[i]+w[i]; uint32_t t2=(rotr(a,2)^rotr(a,13)^rotr(a,22))+((a&b)^(a&c)^(b&c)); h=g;g=f;f=e;e=d+t1;d=c;c=b;b=a;a=t1+t2; }
    s->h[0]+=a;s->h[1]+=b;s->h[2]+=c;s->h[3]+=d;s->h[4]+=e;s->h[5]+=f;s->h[6]+=g;s->h[7]+=h;
    wipe(w,sizeof(w));
}
static void sha_init(sha_state *s) {
    static const uint32_t initial[8]={0x6a09e667u,0xbb67ae85u,0x3c6ef372u,0xa54ff53au,0x510e527fu,0x9b05688cu,0x1f83d9abu,0x5be0cd19u};
    memset(s,0,sizeof(*s));memcpy(s->h,initial,sizeof(initial));
}
static void sha_update(sha_state *s,const uint8_t *p,size_t n) {
    s->bytes+=(uint64_t)n;
    while(n) { size_t take=64-s->used;if(take>n)take=n;memcpy(s->block+s->used,p,take);s->used+=take;p+=take;n-=take;if(s->used==64){transform(s,s->block);s->used=0;} }
}
static void sha_final(sha_state *s,uint8_t output[32]) {
    uint64_t bits=s->bytes*8u;size_t i;
    s->block[s->used++]=0x80u;
    if(s->used>56){memset(s->block+s->used,0,64-s->used);transform(s,s->block);s->used=0;}
    memset(s->block+s->used,0,56-s->used);
    for(i=0;i<8;i++)s->block[63-i]=(uint8_t)(bits>>(8*i));
    transform(s,s->block);
    for(i=0;i<8;i++){output[4*i]=(uint8_t)(s->h[i]>>24);output[4*i+1]=(uint8_t)(s->h[i]>>16);output[4*i+2]=(uint8_t)(s->h[i]>>8);output[4*i+3]=(uint8_t)s->h[i];}
    wipe(s,sizeof(*s));
}
static void mac_init(mac_state *m,const uint8_t *key,size_t n) {
    uint8_t k[64]={0},pad[64];size_t i;
    if(n>64){sha_state s;sha_init(&s);sha_update(&s,key,n);sha_final(&s,k);}else if(n)memcpy(k,key,n);
    sha_init(&m->inner);sha_init(&m->outer);
    for(i=0;i<64;i++){pad[i]=(uint8_t)(k[i]^0x36u);}
    sha_update(&m->inner,pad,64);
    for(i=0;i<64;i++){pad[i]=(uint8_t)(k[i]^0x5cu);}
    sha_update(&m->outer,pad,64);
    wipe(k,sizeof(k));wipe(pad,sizeof(pad));
}
static void mac_final(mac_state *m,uint8_t output[32]){uint8_t inner[32];sha_final(&m->inner,inner);sha_update(&m->outer,inner,32);sha_final(&m->outer,output);wipe(inner,sizeof(inner));}
int ss_sha256_hash(const void *data,size_t length,uint8_t output[32]){sha_state s;if(!output||(!data&&length))return 0;sha_init(&s);if(length)sha_update(&s,data,length);sha_final(&s,output);return 1;}
int ss_hmac_sha256(const uint8_t *key,size_t n,const void *data,size_t length,uint8_t output[32]){mac_state m;if(!output||(!key&&n)||(!data&&length))return 0;mac_init(&m,key,n);if(length)sha_update(&m.inner,data,length);mac_final(&m,output);return 1;}
static int equal(const uint8_t *a,const uint8_t *b,size_t n){uint8_t diff=0;size_t i;for(i=0;i<n;i++)diff|=(uint8_t)(a[i]^b[i]);return diff==0;}
static int nonzero(const uint8_t *a,size_t n){uint8_t value=0;size_t i;for(i=0;i<n;i++)value|=a[i];return value!=0;}
static uint16_t le16(const uint8_t *p){return (uint16_t)((uint16_t)p[0]|((uint16_t)p[1]<<8));}
static uint32_t le32(const uint8_t *p){return (uint32_t)p[0]|((uint32_t)p[1]<<8)|((uint32_t)p[2]<<16)|((uint32_t)p[3]<<24);}
static uint64_t le64(const uint8_t *p){uint64_t value=0;size_t i;for(i=0;i<8;i++)value|=(uint64_t)p[i]<<(8*i);return value;}
static int exact(ss_offline_read_fn read,void *context,uint8_t *p,size_t n){while(n){size_t got=read(context,p,n);if(!got||got>n)return 0;p+=got;n-=got;}return 1;}
static int name_valid(const uint8_t p[64]){size_t i=0;if(!((p[0]>='A'&&p[0]<='Z')||(p[0]>='a'&&p[0]<='z')||(p[0]>='0'&&p[0]<='9')))return 0;while(i<64&&p[i]){uint8_t c=p[i];if(!((c>='A'&&c<='Z')||(c>='a'&&c<='z')||(c>='0'&&c<='9')||c=='_'||c=='-'||c=='.'))return 0;if(c=='.'&&i&&p[i-1]=='.')return 0;i++;}if(i==64)return 0;while(i<64)if(p[i++])return 0;return 1;}
static int same_name(const uint8_t a[64],const uint8_t b[64]){size_t i;for(i=0;i<64;i++){uint8_t x=a[i],y=b[i];if(x>='A'&&x<='Z')x=(uint8_t)(x+32);if(y>='A'&&y<='Z')y=(uint8_t)(y+32);if(x!=y)return 0;}return 1;}
ss_offline_error ss_offline_verify(ss_offline_read_fn reader,void *context,const ss_offline_trust *trust,ss_offline_result *result){
    uint8_t header[128],record[104],buffer[4096],names[32][64],actual[32],tag[32],byte;
    uint64_t total=0,declared,limit;uint32_t count,generation,flags,index;uint16_t category;sha_state package;mac_state mac;
    ss_offline_result value;
    if(result)memset(result,0,sizeof(*result));
    if(!reader||!trust||!result||!nonzero(trust->key,32)||!nonzero(trust->vehicle,32)||!nonzero(trust->hardware,32))return SS_OFFLINE_POLICY;
    limit=trust->maximum_payload?trust->maximum_payload:SS_OFFLINE_MAX_PAYLOAD;if(limit>SS_OFFLINE_MAX_PAYLOAD)return SS_OFFLINE_LIMIT;
    if(!exact(reader,context,header,sizeof(header)))return SS_OFFLINE_TRUNCATED;
    if(memcmp(header,"SSPK070\0",8)||le16(header+8)!=SS_OFFLINE_SCHEMA)return SS_OFFLINE_FORMAT;
    category=le16(header+10);count=le32(header+12);generation=le32(header+16);declared=le64(header+116);flags=le32(header+124);
    if(category<1||category>8||!count||count>32||flags>1)return SS_OFFLINE_FORMAT;
    if(declared>limit)return SS_OFFLINE_LIMIT;
    if(!equal(header+20,trust->vehicle,32)||!equal(header+52,trust->hardware,32))return SS_OFFLINE_IDENTITY;
    if(trust->generation==UINT32_MAX||generation!=trust->generation+1)return SS_OFFLINE_REPLAY;
    if(!equal(header+84,trust->base,32)||(trust->generation==0&&nonzero(trust->base,32))||flags!=(trust->generation?SS_OFFLINE_INCREMENTAL:0u))return SS_OFFLINE_REPLAY;
    sha_init(&package);mac_init(&mac,trust->key,32);sha_update(&package,header,128);sha_update(&mac.inner,header,128);
    memset(&value,0,sizeof(value));value.schema=SS_OFFLINE_SCHEMA;value.category=category;value.files=count;value.generation=generation;value.flags=flags;value.payload_bytes=declared;
    for(index=0;index<count;index++){
        uint64_t size,remaining;uint32_t previous;sha_state file;
        if(!exact(reader,context,record,104))return SS_OFFLINE_TRUNCATED;
        if(!name_valid(record))return SS_OFFLINE_FORMAT;
        for(previous=0;previous<index;previous++)if(same_name(names[previous],record))return SS_OFFLINE_FORMAT;
        memcpy(names[index],record,64);size=le64(record+64);
        if(size>limit-total||size>declared-total)return SS_OFFLINE_LIMIT;
        total+=size;remaining=size;sha_update(&package,record,104);sha_update(&mac.inner,record,104);sha_init(&file);
        while(remaining){size_t part=remaining>sizeof(buffer)?sizeof(buffer):(size_t)remaining;if(!exact(reader,context,buffer,part))return SS_OFFLINE_TRUNCATED;sha_update(&package,buffer,part);sha_update(&mac.inner,buffer,part);sha_update(&file,buffer,part);remaining-=part;}
        sha_final(&file,actual);if(!equal(actual,record+72,32))return SS_OFFLINE_CONTENT_HASH;
    }
    if(total!=declared)return SS_OFFLINE_FORMAT;
    if(!exact(reader,context,tag,32))return SS_OFFLINE_TRUNCATED;
    if(reader(context,&byte,1)!=0)return SS_OFFLINE_FORMAT;
    mac_final(&mac,actual);if(!equal(actual,tag,32))return SS_OFFLINE_AUTHENTICATION;
    sha_update(&package,tag,32);sha_final(&package,value.package_sha256);*result=value;wipe(buffer,sizeof(buffer));return SS_OFFLINE_OK;
}
const char *ss_offline_error_string(ss_offline_error e){switch(e){case SS_OFFLINE_OK:return "verified";case SS_OFFLINE_FORMAT:return "unsupported or malformed offline package";case SS_OFFLINE_TRUNCATED:return "interrupted or truncated offline package";case SS_OFFLINE_AUTHENTICATION:return "offline package authentication failed";case SS_OFFLINE_IDENTITY:return "vehicle or hardware identity mismatch";case SS_OFFLINE_REPLAY:return "generation or baseline conflict";case SS_OFFLINE_CONTENT_HASH:return "offline payload hash mismatch";case SS_OFFLINE_POLICY:return "independent offline trust unavailable";case SS_OFFLINE_LIMIT:return "offline package storage limit exceeded";default:return "unknown offline verification result";}}
