/* Independent anonymous RAM mappings driven by observed native QtQml requests.
 * Only this private 32MiB arena: no files, physical-device maps, host mappings,
 * executable pages, replacement outside the owned arena, sharing or QNX kernel claim.
 * Real ARMv7 small-page descriptors enforce access and unmapping in hardware.
 * Current observed native constants: READ0x100 WRITE0x200, PRIVATE2 ANON0x80000; observed guard remap adds FIXED0x10.
 */
#define SS_MAP_BASE 0x04000000u
#define SS_MAP_PHYSICAL 0x86000000u
#define SS_MAP_PAGES 8192u
static u32 ss_map_tables[32][256] __attribute__((aligned(1024)));
static unsigned char ss_map_state[SS_MAP_PAGES];
static unsigned ss_map_live,ss_map_peak;
static void ss_maps_initialize(void){unsigned i;for(i=0;i<32;i++)table[0x40+i]=((u32)ss_map_tables[i]&~1023u)|1u;}
static void ss_map_flush(void){u32 zero=0;__asm__ volatile("dsb sy;mcr p15,0,%0,c8,c7,0;isb"::"r"(zero):"memory");}
static void ss_map_descriptor(unsigned page,unsigned protection){u32 physical=SS_MAP_PHYSICAL+page*4096u;ss_map_tables[page/256][page%256]=protection?(physical|0x40u|0x30u|((protection&0x200u)?0u:0x200u)|3u):0u;}
static int ss_map_span(u32 address,size_t bytes,unsigned *first,unsigned *pages){size_t rounded;if((address&4095)||address<SS_MAP_BASE||!bytes||bytes>SS_MAP_PAGES*4096u)return 0;rounded=(bytes+4095u)&~4095u;if(rounded>SS_MAP_PAGES*4096u||address-SS_MAP_BASE>SS_MAP_PAGES*4096u-rounded)return 0;*first=(address-SS_MAP_BASE)/4096u;*pages=(unsigned)(rounded/4096u);return 1;}
static int ss_maps_access(u32 address,u32 bytes,unsigned flags){u32 first,last,i;if(!bytes||address<SS_MAP_BASE||bytes>SS_MAP_PAGES*4096u||address-SS_MAP_BASE>SS_MAP_PAGES*4096u-bytes)return 0;first=(address-SS_MAP_BASE)/4096u;last=(address-SS_MAP_BASE+bytes-1)/4096u;
 for(i=first;i<=last;i++){unsigned state=ss_map_state[i];if(!(state&0x80u)||((flags&4)&&!(state&1u))||((flags&2)&&!(state&2u))||(flags&1))return 0;}return 1;
}
static void *ss_native_mmap(void *address,size_t bytes,int protection,int flags,int fd,unsigned offset){unsigned first=0,pages,i,run=0;int fixed=flags==0x80012;static unsigned reports;
 if(reports++<32)printf("SS_NATIVE_ANON_MAP address:%08X length:%u protection:%08X flags:%08X fd:%d offset:%08X\n",(u32)address,(unsigned)bytes,(unsigned)protection,(unsigned)flags,fd,offset);
 if(!bytes||bytes>SS_MAP_PAGES*4096u){*__get_errno_ptr()=22;return (void *)-1;}
 if((!fixed&&address)||(flags!=0x80002&&!fixed)||fd!=-1||offset||(protection!=0&&protection!=0x100&&protection!=0x300)){
#ifdef SS_COMPAT_QML_API
 /* Qt ignores some guard-remap errors. Stop this diagnostic profile rather
  * than allowing it to continue with unprotected advertised guard pages. */
 fail("native mmap request unsupported");
#endif
 *__get_errno_ptr()=89;return (void *)-1;}
 pages=(unsigned)((bytes+4095u)/4096u);
 if(fixed){
  if(!ss_map_span((u32)address,bytes,&first,&pages)){*__get_errno_ptr()=22;return (void *)-1;}
  for(i=first;i<first+pages;i++)if(!ss_map_state[i]){*__get_errno_ptr()=22;return (void *)-1;}
  run=pages;
 }else for(i=0;i<SS_MAP_PAGES;i++){if(ss_map_state[i])run=0;else if(++run==pages){first=i+1-pages;break;}}
 if(run!=pages){*__get_errno_ptr()=12;return (void *)-1;}
 /* Zero actual backing before exposing any page, including reserved PROT_NONE.
  * We do not claim lazy physical allocation; the arena is bounded guest RAM. */
 memset((void *)(SS_MAP_PHYSICAL+first*4096u),0,pages*4096u);
 for(i=first;i<first+pages;i++){ss_map_state[i]=(unsigned char)(0x80u|((unsigned)protection>>8));ss_map_descriptor(i,(unsigned)protection);}
 if(!fixed)ss_map_live+=pages;if(ss_map_live>ss_map_peak)ss_map_peak=ss_map_live;ss_map_flush();return (void *)(SS_MAP_BASE+first*4096u);
}
static int ss_native_munmap(void *address,size_t bytes){unsigned first,pages,i;
 if(!ss_map_span((u32)address,bytes,&first,&pages)){*__get_errno_ptr()=22;return -1;}
 for(i=first;i<first+pages;i++)if(!ss_map_state[i]){*__get_errno_ptr()=22;return -1;}
 for(i=first;i<first+pages;i++){ss_map_state[i]=0;ss_map_tables[i/256][i%256]=0;}
 ss_map_live-=pages;ss_map_flush();return 0;
}
