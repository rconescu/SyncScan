/* Own display-controller exercise, not a factory screen or application mock. */
typedef unsigned int u32;
static void hex(u32 v){int i;const char *d="0123456789ABCDEF";for(i=7;i>=0;i--)*(volatile u32 *)0x48020000=d[(v>>(i*4))&15];*(volatile u32 *)0x48020000=' ';}
int probe_main(void){volatile u32 *pixels=(volatile u32 *)0x83000000,*dispc=(volatile u32 *)0x58001000;unsigned x,y;volatile u32 *boots=(volatile u32 *)0x80500000;
 ++*boots;
 for(y=0;y<480;y++)for(x=0;x<800;x++)pixels[y*800+x]=x<267?0x00ff0000:x<534?0x0000ff00:0x000000ff;
 pixels[479*800+799]=*boots;
 dispc[0x7c/4]=(479u<<16)|799;dispc[0x8c/4]=(479u<<16)|799;
 dispc[0x80/4]=0x83000000;dispc[0xac/4]=1;dispc[0xb0/4]=1;
 dispc[0xa0/4]=17;dispc[0x40/4]=0x21;
 hex(dispc[0x40/4]);hex(dispc[0x80/4]);hex(dispc[0xa0/4]);hex(*boots);
 for(;;)__asm__ volatile("wfi");return 0;
}
