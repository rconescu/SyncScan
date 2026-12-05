/* Independent, bounded single-process compatibility subset. Not QNX.
 * Executes only reviewed OWN ELF files with an exact import allowlist.
 * No proprietary libc/kernel code, IPC, filesystem or security-success stubs.
 */
typedef __UINTPTR_TYPE__ uintptr_t;
typedef __UINT64_TYPE__ uint64_t;
typedef __INT64_TYPE__ int64_t;
#define SIZE_MAX __SIZE_MAX__
#include <stddef.h>
#include <stdarg.h>
#include "safety.h"
typedef unsigned int u32;
static void text(const char *);
static void finish(int) __attribute__((noreturn));
static void halt(int) __attribute__((noreturn));
void *memset(void *p,int v,size_t n){unsigned char *q=p;while(n--)*q++=(unsigned char)v;return p;}
void *memcpy(void *p,const void *v,size_t n){unsigned char *q=p;const unsigned char *r=v;while(n--)*q++=*r++;return p;}
int memcmp(const void *a,const void *b,size_t n){const unsigned char *x=a,*y=b;while(n--){if(*x!=*y)return *x-*y;x++;y++;}return 0;}
size_t strlen(const char *s){size_t n=0;while(s[n])n++;return n;}
int strcmp(const char *a,const char *b){while(*a && *a==*b){a++;b++;}return (unsigned char)*a-(unsigned char)*b;}
int strncmp(const char *a,const char *b,size_t n){while(n--){if(*a!=*b)return (unsigned char)*a-(unsigned char)*b;if(!*a)return 0;a++;b++;}return 0;}
char *strcpy(char *a,const char *b){char *p=a;while((*p++=*b++)){}return a;}
static void uart_byte(unsigned char b){unsigned n=100000;while(!(*(volatile u32 *)0x48020014&0x20)&&--n){}if(!n)halt(90);*(volatile u32 *)0x48020000=b;}
static void text(const char *s){while(*s)uart_byte((unsigned char)*s++);}
static void halt(int code){u32 status[2]={0x20026,(u32)code};__asm__ volatile("mov r0,#0x20;mov r1,%0;svc #0x123456"::"r"(status):"r0","r1","memory");for(;;)__asm__ volatile("wfi");}
static void finish(int code){text(code?"\nSS_COMPAT_FAILURE\n":"\nSS_COMPAT_PROCESS_EXIT\n");halt(code);}
static void fail(const char *reason){text("SS_COMPAT_REJECT:");text(reason);finish(80);}
/* A real free-list allocator: split/coalesce, capacity/overflow/double-free checks. */
typedef struct block {size_t size;struct block *next;u32 free,pad;} Block;
static union {uint64_t align;unsigned char bytes[524288];} heap;
static Block *blocks;
void *calloc(size_t n,size_t size){Block *b;size_t needed;if(size && n>SIZE_MAX/size)return 0;needed=n*size;if(needed>sizeof(heap.bytes)-sizeof(Block)-7)return 0;needed=(needed+7)&~7u;if(!needed)needed=8;
 if(!blocks){blocks=(Block *)heap.bytes;blocks->size=sizeof(heap.bytes)-sizeof(Block);blocks->next=0;blocks->free=1;}
 for(b=blocks;b;b=b->next)if(b->free && b->size>=needed){if(b->size>=needed+sizeof(Block)+8){Block *r=(Block *)((unsigned char *)(b+1)+needed);r->size=b->size-needed-sizeof(Block);r->next=b->next;r->free=1;b->next=r;b->size=needed;}b->free=0;return memset(b+1,0,b->size);}return 0;
}
void free(void *p){Block *b;if(!p)return;for(b=blocks;b;b=b->next)if(b+1==p)break;if(!b||b->free)fail("invalid free");b->free=1;for(b=blocks;b&&b->next;)if(b->free&&b->next->free){b->size+=sizeof(Block)+b->next->size;b->next=b->next->next;}else b=b->next;}
static void (*finalizers[32])(void);static unsigned finalizer_count;
int atexit(void(*f)(void)){if(!f||finalizer_count==32)return -1;finalizers[finalizer_count++]=f;return 0;}
void exit(int code){while(finalizer_count)finalizers[--finalizer_count]();finish(code);}
void _exit(int code){finish(code);}
char **environ;static int initialized;
void _init_libc(int argc,char **argv,char **env,void *aux,void(*last)(void)){
 if(initialized||argc!=1||!argv||!argv[0]||argv[1]||!env||env[0]||!aux)fail("process vectors");environ=env;initialized=1;if(last && atexit(last))fail("loader finalizer");
}
ptrdiff_t write(int fd,const void *p,size_t n){size_t i;const char *s=p;if(!initialized||(fd!=1&&fd!=2)||n>65536)return -1;for(i=0;i<n;i++)uart_byte((unsigned char)s[i]);return (ptrdiff_t)n;}
/* Bounded integer/string/fixed-decimal formatting subset. Unsupported formats
 * are refused, not made-up. Live radio snapshot uses no floating values. */
static void emit(char *s,size_t cap,size_t *n,char c){if(*n+1<cap)s[*n]=c;(*n)++;}
int vsnprintf(char *out,size_t cap,const char *f,va_list ap){size_t used=0;while(*f){unsigned width=0,wide=0,precision=6;char pad=' ';if(*f!='%'){emit(out,cap,&used,*f++);continue;}f++;if(*f=='0'){pad='0';f++;}while(*f>='0'&&*f<='9'){width=width*10+(*f++-'0');if(width>64)fail("format width");}if(*f=='.'){f++;precision=0;while(*f>='0'&&*f<='9')precision=precision*10+(*f++-'0');if(precision>6)fail("format precision");}while(*f=='l'){wide++;f++;}if(wide>2)fail("format length");
 if(*f=='s'){const char *v=va_arg(ap,const char *);if(!v)v="(null)";while(*v)emit(out,cap,&used,*v++);}
 else if(*f=='c')emit(out,cap,&used,(char)va_arg(ap,int));
 else if(*f=='%')emit(out,cap,&used,'%');
 else if(*f=='f'){union{double d;uint64_t bits;} x;unsigned scale=1,whole,fraction,j;char digits[16];unsigned count=0;x.d=va_arg(ap,double);if(((x.bits>>52)&2047)==2047)fail("nonfinite format");if(x.bits>>63){emit(out,cap,&used,'-');x.d=-x.d;}if(x.d>1000000000.0)fail("float format range");for(j=0;j<precision;j++)scale*=10;whole=(unsigned)x.d;fraction=(unsigned)((x.d-whole)*scale+0.5);if(fraction==scale){whole++;fraction=0;}do{digits[count++]=(char)('0'+whole%10);whole/=10;}while(whole);while(count)emit(out,cap,&used,digits[--count]);if(precision)emit(out,cap,&used,'.');for(j=0;j<precision;j++){scale/=10;emit(out,cap,&used,(char)('0'+fraction/scale));fraction%=scale;}}

 else if(*f=='d'||*f=='i'||*f=='u'||*f=='x'||*f=='X'){char v[32];unsigned count=0,base=(*f=='x'||*f=='X')?16:10;uint64_t number;int neg=0;if(*f=='d'||*f=='i'){int64_t n=wide==2?va_arg(ap,long long):wide==1?va_arg(ap,long):va_arg(ap,int);neg=n<0;number=neg?0-(uint64_t)n:(uint64_t)n;}else number=wide==2?va_arg(ap,unsigned long long):wide==1?va_arg(ap,unsigned long):va_arg(ap,unsigned int);do{unsigned c=number%base;v[count++]=(char)(c<10?'0'+c:(*f=='X'?'A':'a')+c-10);number/=base;}while(number);if(neg)emit(out,cap,&used,'-');while(width>count){emit(out,cap,&used,pad);width--;}while(count)emit(out,cap,&used,v[--count]);}
 else fail("unsupported format");f++;}
 if(cap)out[used<cap?used:cap-1]=0;return (int)used;
}
int snprintf(char *out,size_t cap,const char *format,...){int n;va_list ap;va_start(ap,format);n=vsnprintf(out,cap,format,ap);va_end(ap);return n;}
uint64_t ss_udivrem(uint64_t a,uint64_t b,uint64_t *remainder){uint64_t q=0,r=0;int i;if(remainder&&((uintptr_t)remainder&7))fail("unaligned division remainder");if(!b)fail("division by zero");for(i=63;i>=0;i--){unsigned carry=(unsigned)(r>>63);r=(r<<1)|((a>>i)&1);if(carry||r>=b){r-=b;q|=(uint64_t)1<<i;}}if(remainder)*remainder=r;return q;}
int64_t ss_sdivrem(int64_t a,int64_t b,uint64_t *remainder){uint64_t r,q=ss_udivrem(a<0?0-(uint64_t)a:(uint64_t)a,b<0?0-(uint64_t)b:(uint64_t)b,&r);if(remainder)*remainder=a<0?0-r:r;return (int64_t)(((a<0)!=(b<0))?0-q:q);}
long long __divdi3(long long a,long long b){return ss_sdivrem(a,b,0);}
unsigned long long __udivdi3(unsigned long long a,unsigned long long b){return ss_udivrem(a,b,0);}
unsigned long long __umoddi3(unsigned long long a,unsigned long long b){uint64_t r;ss_udivrem(a,b,&r);return r;}
unsigned __udivsi3(unsigned a,unsigned b){return (unsigned)ss_udivrem(a,b,0);}
unsigned __umodsi3(unsigned a,unsigned b){uint64_t r;ss_udivrem(a,b,&r);return (unsigned)r;}
static uintptr_t symbol(const char *s){
#define BIND(x) if(!strcmp(s,#x))return (uintptr_t)x
 BIND(_exit);BIND(_init_libc);BIND(atexit);BIND(calloc);BIND(exit);BIND(free);BIND(memcmp);BIND(memcpy);BIND(memset);BIND(snprintf);BIND(strcmp);BIND(strcpy);BIND(strlen);BIND(strncmp);BIND(vsnprintf);BIND(write);BIND(__divdi3);BIND(__udivdi3);
#undef BIND
 text(s);fail("unsupported import");return 0;
}
static u32 table[4096] __attribute__((aligned(16384)));
static void mmu(void){u32 i,base=(u32)table,domain=1;memset(table,0,sizeof(table));for(i=0x800;i<0x900;i++)table[i]=(i<<20)|0xc02;for(i=0x400;i<0x500;i++)table[i]=(i<<20)|0xc12;for(i=1;i<4;i++)table[i]=((0x80f+i)<<20)|0xc02;table[0x580]=0x58000c12;
 __asm__ volatile("dsb sy;mcr p15,0,%0,c2,c0,0;mcr p15,0,%1,c3,c0,0;mov r0,#0;mcr p15,0,r0,c8,c7,0;mrc p15,0,r2,c1,c0,0;orr r2,r2,#1;mcr p15,0,r2,c1,c0,0;isb"::"r"(base),"r"(domain):"r0","r2","memory");}
static int process_address(u32 p,u32 n){return p>=0x100000 && n<=0x200000 && p<=0x300000-n;}
static struct {u32 address,size,flags;} segments[8];static unsigned segment_count;
static int loaded(u32 p,u32 n,unsigned flags){unsigned i;if(!process_address(p,n))return 0;for(i=0;i<segment_count;i++)if((segments[i].flags&flags)==flags && p>=segments[i].address && n<=segments[i].size && p-segments[i].address<=segments[i].size-n)return 1;return 0;}

extern void enter(u32,u32) __attribute__((noreturn));
static u32 mmc_cmd(unsigned cmd,u32 arg,unsigned kind){volatile u32 *base=(volatile u32 *)0x480b4000;unsigned i;base[0x230/4]=0xffffffffu;base[0x208/4]=arg;base[0x20c/4]=cmd<<24|kind;for(i=0;i<100000;i++){u32 status=base[0x230/4];if(status&0xffff0000u)fail("MMC command");if(status&1)return base[0x210/4];}fail("MMC timeout");return 0;}
static void mmc_sector(u32 sector,u32 *out,int block){volatile u32 *base=(volatile u32 *)0x480b4000;unsigned i;base[0x204/4]=512;mmc_cmd(17,block?sector:sector*512,(2u<<16)|(1u<<21)|(1u<<4));if((base[0x224/4]&0xc00)!=0x800)fail("MMC read buffer state");for(i=0;i<128;i++)out[i]=base[0x220/4];}
static void media_write(u32 sector,const u32 *data,int block){volatile u32 *base=(volatile u32 *)0x480b4000;unsigned i;base[0x204/4]=512;mmc_cmd(24,block?sector:sector*512,(2u<<16)|(1u<<21));if((base[0x224/4]&0xc00)!=0x400)fail("MMC write buffer state");for(i=0;i<128;i++)base[0x220/4]=data[i];if(!(base[0x230/4]&2))fail("MMC write incomplete");}
static void storage_test(int block){u32 before[128],after[128],pattern[128];unsigned i;mmc_sector(511,before,block);for(i=0;i<128;i++)pattern[i]=0x5343414e^i;media_write(511,pattern,block);mmc_sector(511,after,block);if(memcmp(after,pattern,512))fail("MMC write readback");
#ifdef SS_COMPAT_DIRTY_EXIT
 text("SS_COMPAT_INTERRUPTED_STORAGE_WRITE\n");halt(42);
#endif
 media_write(511,before,block);mmc_sector(511,after,block);if(memcmp(after,before,512))fail("MMC restore readback");text("SS_COMPAT_STORAGE_WRITE_READ_RESTORE_PASS\n");}
static void media_boot(void){volatile u32 *base=(volatile u32 *)0x480b4000;u32 header[128],ocr,n,i;base[0x10/4]=1;base[0x228/4]=0xf00;base[0x22c/4]=5;mmc_cmd(0,0,0);ocr=mmc_cmd(1,0x40ff8000u,2u<<16);if(!(ocr>>31))fail("MMC powerup");mmc_cmd(2,0,1u<<16);mmc_cmd(3,1u<<16,2u<<16);mmc_cmd(7,1u<<16,2u<<16);mmc_cmd(16,512,2u<<16);mmc_sector(0,header,!!(ocr&(1u<<30)));if(header[0]!=0x4c455353u||header[1]<52||header[1]>131072)fail("media header");n=header[1];storage_test(!!(ocr&(1u<<30)));*(volatile u32 *)0x81fff000=n;for(i=0;i<(n+511)/512;i++)mmc_sector(i+1,(u32 *)(0x82000000+i*512),!!(ocr&(1u<<30)));text("SS_COMPAT_EMMC_BOOT\n");}
extern int ss_div_bridge_test(void);
static void selftest(void){char b[80];void *a,*c,*r;uint64_t remain;
 if(!ss_div_bridge_test())fail("division bridge selftest");
 if(ss_udivrem(0xffffffffffffffffULL,2,&remain)!=0x7fffffffffffffffULL||remain!=1)fail("division selftest");
 if(ss_sdivrem(-9223372036854775807LL,97,&remain)!=-95086309658296657LL||(int64_t)remain!=-78)fail("signed division selftest");
 if(snprintf(b,sizeof(b),"%02X %llu %.2f %ld",10u,18446744073709551615ULL,-13.456,-7L)!=33||strcmp(b,"0A 18446744073709551615 -13.46 -7"))fail("format selftest");
 if(snprintf(b,5,"%s","abcdef")!=6||strcmp(b,"abcd"))fail("bounded format selftest");
 a=calloc(1,100);c=calloc(1,100);if(!a||!c||((uintptr_t)a&7)||((unsigned char *)a)[99])fail("allocator selftest");free(a);free(c);r=calloc(1,400000);if(!r||calloc(SIZE_MAX,2))fail("allocator coalesce/overflow");free(r);
 text("SS_COMPAT_RUNTIME_SELFTEST_PASS\n");}
static u32 strings,symbols,string_bytes,symbol_count,load_bias;
static const char *symbol_name(const u32 *symbol_entry){
    u32 offset=symbol_entry[0],n;
    if(offset>=string_bytes)fail("symbol offset");
    for(n=0;n<string_bytes-offset && ((const char *)strings)[offset+n];n++){}
    if(n==string_bytes-offset)fail("symbol string");
    return (const char *)(strings+offset);
}
static u32 symbol_value(u32 index){
    const u32 *s;
    if(index>=symbol_count)fail("symbol index");
    s=(const u32 *)(symbols+index*16);
    if(s[3]>>16){
        u32 value=s[1]+load_bias;
        if(value<s[1]||!loaded(value&~1u,1,4))fail("defined symbol bounds");
        return value;
    }
    return symbol(symbol_name(s));
}
static void relocate(u32 address,u32 bytes){
    u32 i;
    if(!bytes)return;
    if(bytes%8||bytes>8192||!loaded(address,bytes,4))fail("relocation table");
    for(i=0;i<bytes/8;i++){
        const u32 *rel=(const u32 *)address+i*2;
        u32 target=rel[0]+load_bias,type=rel[1]&255,index=rel[1]>>8;
        if(target<rel[0]||!loaded(target,4,2))fail("relocation target");
        if(type==23){
            u32 value=*(u32 *)target+load_bias;
            if(index||value<load_bias||!loaded(value&~1u,1,4))fail("relative relocation");
            *(u32 *)target=value;
        }else if(type==21||type==22)*(u32 *)target=symbol_value(index);
        else fail("unsupported relocation");
    }
}
static uintptr_t exported(const char *name){u32 i;
    for(i=0;i<symbol_count;i++){
        const u32 *s=(const u32 *)(symbols+i*16);
        if((s[3]>>16) && !strcmp(symbol_name(s),name))return symbol_value(i);
    }
    fail("required export");return 0;
}
int probe_main(void){
    const unsigned char *image=(const unsigned char *)0x82000000;
    const u32 *h=(const u32 *)image;
    u32 i,entry,phoff,phnum,rel=0,relsz=0,plt=0,pltsz=0;
    u32 image_size=*(volatile u32 *)0x81fff000,elf_type,section_offset,section_count;
    text("SS_COMPAT_BOOT\n");
#ifdef SS_COMPAT_EMMC
    media_boot();image_size=*(volatile u32 *)0x81fff000;
#endif
    mmu();text("SS_COMPAT_MMU_ON\n");
#ifdef SS_COMPAT_DATA_ABORT
    text("SS_COMPAT_DATA_ABORT_CONTROL\n");
    (void)*(volatile u32 *)0x60000000;
    fail("unmapped memory unexpectedly readable");
#endif
#ifndef SS_COMPAT_NO_VFP
    selftest();
#endif
    if(image_size<52||image_size>131072)fail("image length");
    elf_type=h[4]&0xffff;
    if(h[0]!=0x464c457f||h[1]!=0x10101||(h[4]>>16)!=40||(elf_type!=2&&elf_type!=3))fail("ELF identity");
    load_bias=elf_type==3?0x100000:0;
    entry=h[6]+load_bias;phoff=h[7];phnum=((const unsigned short *)image)[22];
    if(((const unsigned short *)image)[21]!=32||phoff>image_size||phnum>8||phnum*32>image_size-phoff||(entry&3))fail("ELF headers");
    for(i=0;i<phnum;i++){
        const u32 *p=(const u32 *)(image+phoff+i*32);
        if(p[0]==1){
            u32 address=p[2]+load_bias,j;
            if(address<p[2]||!process_address(address,p[5])||p[4]>p[5]||p[1]>image_size||p[4]>image_size-p[1]||segment_count==8||(p[6]&3)==3)fail("ELF segment");
            for(j=0;j<segment_count;j++)if(address<segments[j].address+segments[j].size&&segments[j].address<address+p[5])fail("overlapping segment");
            segments[segment_count].address=address;segments[segment_count].size=p[5];segments[segment_count++].flags=p[6];
            memcpy((void *)address,image+p[1],p[4]);memset((void *)(address+p[4]),0,p[5]-p[4]);
        }
    }
    for(i=0;i<phnum;i++){
        const u32 *p=(const u32 *)(image+phoff+i*32);
        if(p[0]==2){
            u32 n;const u32 *d=(const u32 *)(p[2]+load_bias);
            if(!loaded((u32)d,p[5],4)||p[5]>4096)fail("dynamic bounds");
            for(n=0;n<p[5]/8&&d[n*2];n++){
                u32 tag=d[n*2],v=d[n*2+1];
                if(tag==23)plt=v+load_bias;else if(tag==2)pltsz=v;
                else if(tag==17)rel=v+load_bias;else if(tag==18)relsz=v;
                else if(tag==6)symbols=v+load_bias;else if(tag==5)strings=v+load_bias;
                else if(tag==10)string_bytes=v;
                else if(elf_type==3&&(tag==12||tag==13||tag==25||tag==26)&&v)fail("unsupported DSO lifecycle");
            }
        }
    }
    section_offset=h[8];section_count=((const unsigned short *)image)[24];
    if(((const unsigned short *)image)[23]!=40||section_offset>image_size||section_count>256||section_count*40>image_size-section_offset)fail("section bounds");
    for(i=0;i<section_count;i++){
        const u32 *sh=(const u32 *)(image+section_offset+i*40);
        if(sh[1]==11){
            if(symbol_count||sh[9]!=16||sh[5]%16||sh[3]+load_bias!=symbols||!loaded(symbols,sh[5],4))fail("symbol section");
            symbol_count=sh[5]/16;
        }
    }
    if(!symbol_count||symbol_count>4096||!loaded(strings,string_bytes,4)||!string_bytes)fail("dynamic tables");
    if(relsz&&pltsz&&rel<plt+pltsz&&plt<rel+relsz)fail("overlapping relocations");
    relocate(rel,relsz);relocate(plt,pltsz);text("SS_COMPAT_ELF_LINKED\n");
    if(elf_type==3){
        typedef struct ss_app ss_app;
        ss_app *(*create)(int)=(ss_app *(*)(int))exported("ss_app_create_apim");
        size_t (*snapshot)(const ss_app *,char *,size_t)=(size_t (*)(const ss_app *,char *,size_t))exported("ss_app_snapshot");
        void (*destroy)(ss_app *)=(void (*)(ss_app *))exported("ss_app_destroy");
        char buffer[16384],*argv[]={"SyncScan",0},*env[]={0};u32 aux[]={0,0};size_t used;ss_app *app;
        _init_libc(1,argv,env,aux,0);
        app=create(SS_LIVE_READ_ONLY);if(!app)fail("shared engine create");
        used=snapshot(app,buffer,sizeof(buffer));if(!used||used>=sizeof(buffer))fail("shared engine snapshot");
        if(write(1,buffer,used)!=(ptrdiff_t)used)fail("shared engine output");
        /* Call actual unchanged backend exports. This context has no trusted
         * Park, transport or physical qualification; success must be refused. */
        {
            int values[1]={1};
            int (*scenario)(ss_app *,int)=(int (*)(ss_app *,int))exported("ss_app_scenario");
            int (*environment)(ss_app *,int)=(int (*)(ss_app *,int))exported("ss_app_environment");
            int (*navigate)(ss_app *,int)=(int (*)(ss_app *,int))exported("ss_app_navigate");
            uint64_t (*prepare)(ss_app *,unsigned,const int *,size_t,int)=(uint64_t (*)(ss_app *,unsigned,const int *,size_t,int))exported("ss_app_prepare");
            int (*commit)(ss_app *,uint64_t,int)=(int (*)(ss_app *,uint64_t,int))exported("ss_app_commit");
            int (*service)(ss_app *,const char *,int)=(int (*)(ss_app *,const char *,int))exported("ss_app_start_service");
            int (*storage)(ss_app *,uint64_t,uint64_t)=(int (*)(ss_app *,uint64_t,uint64_t))exported("ss_app_storage_model");
            if(scenario(app,0)!=-1||environment(app,1)!=-1||navigate(app,1)!=-1||prepare(app,1,values,1,1)!=0||commit(app,123,1)!=-1||service(app,"virtual-indicator-check",1)!=-1||storage(app,134217728,67108864)!=-1)fail("shared backend guard");
            text("\nSS_COMPAT_SHARED_ENGINE_GUARDS_PASS checks=7\n");
        }
        destroy(app);text("\nSS_COMPAT_SHARED_ENGINE_EXECUTED\n");exit(0);
    }else{
        u32 *stack=(u32 *)0x3ff000;
        if(!loaded(entry,4,1))fail("entry bounds");
        memset(stack,0,256);stack[0]=1;stack[1]=0x3ff100;strcpy((char *)0x3ff100,"SyncScan");
        stack[4]=3;stack[5]=0x100000+phoff;stack[6]=4;stack[7]=32;stack[8]=5;stack[9]=phnum;
        stack[10]=6;stack[11]=4096;stack[12]=9;stack[13]=entry;
        __asm__ volatile("dsb sy;isb":::"memory");enter(entry,(u32)stack);
    }
    return 1;
}

static void hex32(u32 value){int i;const char *digits="0123456789ABCDEF";for(i=7;i>=0;i--){char c[2]={digits[(value>>(i*4))&15],0};text(c);}}
void fault_report(u32 link,u32 saved){text("SS_COMPAT_EXCEPTION pc=");hex32(link-4);text(" instruction=");hex32(*(volatile u32 *)(link-4));text(" psr=");hex32(saved);{u32 status,address;__asm__ volatile("mrc p15,0,%0,c5,c0,0;mrc p15,0,%1,c6,c0,0":"=r"(status),"=r"(address));text(" dfsr=");hex32(status);text(" dfar=");hex32(address);}text("\n");finish(91);}
