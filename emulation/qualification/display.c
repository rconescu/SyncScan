/* Authored internal ARM/ramfb integration test, not Ford/QNX software. */
typedef unsigned int u32;typedef unsigned short u16;typedef unsigned char u8;
static u32 be32(u32 v){return __builtin_bswap32(v);}
static u16 be16(u16 v){return __builtin_bswap16(v);}
static volatile u8 *const data=(volatile u8 *)0x09020000;
static void select(u16 key){*(volatile u16 *)0x09020008=be16(key);}
static u32 read32(void){u32 value=0;int n;for(n=0;n<4;n++)value=(value<<8)|*data;return value;}
struct config {u32 high,low,format,flags,width,height,stride;} __attribute__((packed));
struct transfer {u32 control,length,high,low;} __attribute__((packed));
static volatile struct config config;
static volatile struct transfer transfer;
void display_main(void){
 u32 count,i,j,key=0;volatile u32 *pixels=(volatile u32 *)0x41000000;
 select(0x19);count=read32();if(count>1024)return;
 for(i=0;i<count;i++){
  char name[56];u16 candidate;u32 k;(void)read32();candidate=(u16)*data<<8;candidate|=*data;(void)*data;(void)*data;
  for(j=0;j<56;j++)name[j]=*data;
  for(k=0;k<10 && name[k]=="etc/ramfb"[k];k++){}if(k==10)key=candidate;
 }
 if(!key)return;
 for(i=0;i<480;i++)for(j=0;j<800;j++)pixels[i*800+j]=j<267?0xff0000:j<534?0x00ff00:0x0000ff;
 config.high=0;config.low=be32(0x41000000);config.format=be32(0x34325258);config.flags=0;config.width=be32(800);config.height=be32(480);config.stride=be32(3200);
 transfer.control=be32((key<<16)|0x18);transfer.length=be32(sizeof(config));transfer.high=0;transfer.low=be32((u32)&config);
 __asm__ volatile("dsb sy":::"memory");
 *(volatile u32 *)0x09020010=0;*(volatile u32 *)0x09020014=be32((u32)&transfer);
 for(i=0;i<1000000 && transfer.control;i++){}
 __asm__ volatile("dsb sy":::"memory");
 for(;;)__asm__ volatile("wfi");
}
