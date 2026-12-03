#include "syncscan/offline.h"
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#define CHECK(x) do { if (!(x)) { fprintf(stderr,"offline check failed line %d: %s\n",__LINE__,#x);exit(1); } } while (0)
typedef struct { const uint8_t *bytes;size_t size,offset,chunk; } input;
static size_t read_bytes(void *context,uint8_t *out,size_t length){input *in=context;size_t n=in->size-in->offset;if(n>length)n=length;if(n>in->chunk)n=in->chunk;if(n)memcpy(out,in->bytes+in->offset,n);in->offset+=n;return n;}
static void put16(uint8_t *p,uint16_t v){p[0]=(uint8_t)v;p[1]=(uint8_t)(v>>8);}
static void put32(uint8_t *p,uint32_t v){unsigned i;for(i=0;i<4;i++)p[i]=(uint8_t)(v>>(8*i));}
static void put64(uint8_t *p,uint64_t v){unsigned i;for(i=0;i<8;i++)p[i]=(uint8_t)(v>>(8*i));}
static int hex_equal(const uint8_t bytes[32],const char *hex){static const char chars[]="0123456789abcdef";size_t i;for(i=0;i<32;i++)if(chars[bytes[i]>>4]!=hex[i*2]||chars[bytes[i]&15]!=hex[i*2+1])return 0;return hex[64]==0;}
static size_t bundle(uint8_t *p,const ss_offline_trust *trust,uint16_t category){uint8_t hash[32];size_t end=128+104+5;memset(p,0,4096);memcpy(p,"SSPK070\0",8);put16(p+8,1);put16(p+10,category);put32(p+12,1);put32(p+16,trust->generation+1);memcpy(p+20,trust->vehicle,32);memcpy(p+52,trust->hardware,32);memcpy(p+84,trust->base,32);put64(p+116,5);put32(p+124,trust->generation?1:0);memcpy(p+128,"vehicle.json",12);put64(p+192,5);CHECK(ss_sha256_hash("hello",5,hash));memcpy(p+200,hash,32);memcpy(p+232,"hello",5);CHECK(ss_hmac_sha256(trust->key,32,p,end,p+end));return end+32;}
static ss_offline_error verify(const uint8_t *p,size_t size,size_t chunk,const ss_offline_trust *trust,ss_offline_result *out){input in={p,size,0,chunk};return ss_offline_verify(read_bytes,&in,trust,out);}
int main(void){
    ss_offline_trust trust;ss_offline_result result;uint8_t p[4096],bad[4096],hash[32],key[131];size_t n,i;uint16_t category;
    memset(&trust,0,sizeof(trust));memset(trust.key,'K',32);memset(trust.vehicle,'V',32);memset(trust.hardware,'H',32);
    CHECK(ss_sha256_hash(NULL,0,hash));CHECK(hex_equal(hash,"e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855"));
    CHECK(ss_sha256_hash("abc",3,hash));CHECK(hex_equal(hash,"ba7816bf8f01cfea414140de5dae2223b00361a396177a9cb410ff61f20015ad"));
    CHECK(ss_sha256_hash("abcdbcdecdefdefgefghfghighijhijkijkljklmklmnlmnomnopnopq",56,hash));CHECK(hex_equal(hash,"248d6a61d20638b8e5c026930c3e6039a33ce45964ff2167f6ecedd419db06c1"));
    memset(key,0x0b,20);CHECK(ss_hmac_sha256(key,20,"Hi There",8,hash));CHECK(hex_equal(hash,"b0344c61d8db38535ca8afceaf0bf12b881dc200c9833da726e9376c2e32cff7"));
    memset(key,0xaa,sizeof(key));CHECK(ss_hmac_sha256(key,sizeof(key),"Test Using Larger Than Block-Size Key - Hash Key First",54,hash));CHECK(hex_equal(hash,"60e431591ee0b67f0d8a26aacbf5b77f8e0bc6213728c5140546040f0ee37f54"));
    CHECK(!ss_sha256_hash(NULL,1,hash));CHECK(!ss_hmac_sha256(NULL,1,"a",1,hash));
    for(category=1;category<=8;category++){n=bundle(p,&trust,category);CHECK(verify(p,n,1,&trust,&result)==SS_OFFLINE_OK);CHECK(result.category==category&&result.files==1&&result.payload_bytes==5&&result.generation==1);CHECK(ss_sha256_hash(p,n,hash));CHECK(memcmp(hash,result.package_sha256,32)==0);}
    n=bundle(p,&trust,1);
    for(i=0;i<n;i++){CHECK(verify(p,i,7,&trust,&result)!=SS_OFFLINE_OK);CHECK(result.generation==0);}
    memcpy(bad,p,n);bad[n-1]^=1;CHECK(verify(bad,n,4096,&trust,&result)==SS_OFFLINE_AUTHENTICATION);
    memcpy(bad,p,n);bad[234]^=1;CHECK(verify(bad,n,4096,&trust,&result)==SS_OFFLINE_CONTENT_HASH);
    memcpy(bad,p,n);bad[20]^=1;CHECK(verify(bad,n,4096,&trust,&result)==SS_OFFLINE_IDENTITY);
    memcpy(bad,p,n);bad[52]^=1;CHECK(verify(bad,n,4096,&trust,&result)==SS_OFFLINE_IDENTITY);
    memcpy(bad,p,n);bad[84]=1;CHECK(verify(bad,n,4096,&trust,&result)==SS_OFFLINE_REPLAY);
    memcpy(bad,p,n);put16(bad+8,2);CHECK(verify(bad,n,4096,&trust,&result)==SS_OFFLINE_FORMAT);
    memcpy(bad,p,n);put16(bad+10,9);CHECK(verify(bad,n,4096,&trust,&result)==SS_OFFLINE_FORMAT);
    memcpy(bad,p,n);put32(bad+12,33);CHECK(verify(bad,n,4096,&trust,&result)==SS_OFFLINE_FORMAT);
    memcpy(bad,p,n);put64(bad+116,SS_OFFLINE_MAX_PAYLOAD+1u);CHECK(verify(bad,n,4096,&trust,&result)==SS_OFFLINE_LIMIT);
    memcpy(bad,p,n);memset(bad+128,'a',64);CHECK(verify(bad,n,4096,&trust,&result)==SS_OFFLINE_FORMAT);
    memcpy(bad,p,n);memcpy(bad+128,"../outside",11);CHECK(verify(bad,n,4096,&trust,&result)==SS_OFFLINE_FORMAT);
    memcpy(bad,p,n);bad[n]=0;CHECK(verify(bad,n+1,4096,&trust,&result)==SS_OFFLINE_FORMAT);
    memcpy(bad,p,n);put32(bad+12,2);put64(bad+116,10);memcpy(bad+237,bad+128,109);memcpy(bad+237,"VEHICLE.JSON",12);CHECK(ss_hmac_sha256(trust.key,32,bad,346,bad+346));CHECK(verify(bad,378,4096,&trust,&result)==SS_OFFLINE_FORMAT);
    trust.maximum_payload=1;CHECK(verify(p,n,4096,&trust,&result)==SS_OFFLINE_LIMIT);trust.maximum_payload=0;
    trust.key[0]^=1;CHECK(verify(p,n,4096,&trust,&result)==SS_OFFLINE_AUTHENTICATION);trust.key[0]^=1;
    memset(trust.key,0,32);CHECK(verify(p,n,4096,&trust,&result)==SS_OFFLINE_POLICY);memset(trust.key,'K',32);
    CHECK(ss_sha256_hash(p,n,trust.base));trust.generation=1;n=bundle(p,&trust,7);CHECK(verify(p,n,1,&trust,&result)==SS_OFFLINE_OK);CHECK(result.flags==SS_OFFLINE_INCREMENTAL&&result.generation==2);
    trust.generation=2;CHECK(verify(p,n,1,&trust,&result)==SS_OFFLINE_REPLAY);
    puts("offline native authentication, streaming, bounds, identity and replay tests passed");return 0;
}
