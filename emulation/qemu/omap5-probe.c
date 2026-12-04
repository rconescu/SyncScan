/* Own code runs on the component board, not QNX. Bounded/no external I/O. */
typedef unsigned int u32;
volatile u32 interrupt_seen;
static void write32(u32 address, u32 value) { *(volatile u32 *)address = value; }
static void text(const char *s)
{
    while (*s) {
        u32 tries = 100000;
        while (!(*(volatile u32 *)0x48020014 & 0x20) && --tries) {}
        if (!tries) return;
        write32(0x48020000, (unsigned char)*s++);
    }
}
int probe_main(void)
{
    volatile u32 *ram = (volatile u32 *)0x80080000;
    volatile u32 *sram = (volatile u32 *)0x40300000;
    u32 lo, hi, later, scratch, n;
    interrupt_seen = 0;
    text("SS_OMAP5_COMPONENT_START\n");
    for (n = 0; n < 4096; ++n) ram[n] = n ^ 0x53594e43;
    for (n = 0; n < 4096; ++n) if (ram[n] != (n ^ 0x53594e43)) return 1;
    sram[0] = 0x51a7; if (sram[0] != 0x51a7) return 2;
    text("SS_OMAP5_MEMORY_PASS\n");
    __asm__ volatile("mrrc p15, 0, %0, %1, c14" : "=r"(lo), "=r"(hi));
    for (n = 0; n < 10000; ++n) __asm__ volatile("nop");
    __asm__ volatile("mrrc p15, 0, %0, %1, c14" : "=r"(later), "=r"(scratch));
    if (lo == later && hi == scratch) return 3;
    text("SS_OMAP5_COUNTER_PASS\n");
    /* Actual GIC software interrupt delivery, not a host success marker. */
    write32(0x48211000, 1); write32(0x48212004, 0xff);
    write32(0x48212000, 1); write32(0x48211100, 2);
    __asm__ volatile("dsb sy; isb; cpsie i" ::: "memory");
#ifndef SS_OMAP5_NO_SGI
    write32(0x48211f00, 0x02000001);
#endif
    for (n = 0; n < 1000000 && !interrupt_seen; ++n) __asm__ volatile("nop");
    __asm__ volatile("cpsid i" ::: "memory");
    if (!interrupt_seen) return 4;
    text("SS_OMAP5_RAM_SRAM_COUNTER_IRQ_PASS\n");
    return 0;
}
