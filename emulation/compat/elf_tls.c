/* Independent ARM ELF local-exec TLS (main ET_EXEC only). The native thread
 * pointer uses TPIDRURO; ARM variant-I TCB reserve8 rounded to PT_TLS alignment.
 * No QNX TCB, DTV/dynamic DSO TLS, thread-local C++ destructors or vendor CRT.
 * Public references: ARM AAELF32/RTABI32, GNU ARM -mtp compiler documentation.
 * All copies/zeroing/allocations are real; malformed TLS templates refuse. */
#define SS_ELF_TLS_LIMIT 65536u
static unsigned char ss_elf_tls_template[SS_ELF_TLS_LIMIT];
static unsigned ss_elf_tls_size,ss_elf_tls_files,ss_elf_tls_align,ss_elf_tls_seen;
static struct {void *allocation;u32 pointer;} ss_elf_tls_blocks[SS_THREAD_LIMIT];
static void ss_elf_tls_configure(const void *source,unsigned files,unsigned bytes,unsigned align){
 if(ss_elf_tls_seen||!bytes||files>bytes||bytes>SS_ELF_TLS_LIMIT||!align||align>4096||(align&(align-1)))fail("ELF TLS template");
 ss_elf_tls_seen=1;ss_elf_tls_size=bytes;ss_elf_tls_files=files;ss_elf_tls_align=align<8?8:align;
 memcpy(ss_elf_tls_template,source,files);memset(ss_elf_tls_template+files,0,bytes-files);
}
static int ss_elf_tls_prepare(unsigned slot){unsigned align=ss_elf_tls_align,offset;uintptr_t base;void *allocation;
 if(ss_elf_tls_blocks[slot].allocation)fail("ELF TLS context already allocated");
 if(!ss_elf_tls_seen)return 0;
 offset=(8+align-1)&~(align-1);allocation=calloc(1,ss_elf_tls_size+offset+align-1);if(!allocation)return 11;
 base=((uintptr_t)allocation+align-1)&~(uintptr_t)(align-1);memcpy((void *)(base+offset),ss_elf_tls_template,ss_elf_tls_files);
 ss_elf_tls_blocks[slot].allocation=allocation;ss_elf_tls_blocks[slot].pointer=(u32)base;return 0;
}
static void ss_elf_tls_activate(unsigned slot){u32 pointer=ss_elf_tls_blocks[slot].pointer;__asm__ volatile("mcr p15,0,%0,c13,c0,3;isb"::"r"(pointer):"memory");}
static void ss_elf_tls_release(unsigned slot){free(ss_elf_tls_blocks[slot].allocation);memset(ss_elf_tls_blocks+slot,0,sizeof(ss_elf_tls_blocks[slot]));}
