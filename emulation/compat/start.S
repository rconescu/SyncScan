/* Independently authored reference boot, not a vendor BSP or QNX kernel. */
.file "syncscan-compat-start.S"
.syntax unified
.arm
.section .text.start,"ax"
.global _start
_start:
 cpsid if
#ifdef SS_COMPAT_EMBEDDED_QT_COMPONENTS
 /* Reviewed embedded Qt data plus heap need a disjoint boot stack. The
  * dedicated qualifier linker script asserts BSS ends below0x81d00000. */
 ldr sp,=0x81e00000
#else
 ldr sp,=0x80f00000
#endif
 ldr r0,=vectors
 mcr p15,0,r0,c12,c0,0
 isb
 ldr r0,=__bss_start
 ldr r1,=__bss_end
 mov r2,#0
1: cmp r0,r1
 strlo r2,[r0],#4
 blo 1b
#ifndef SS_COMPAT_NO_VFP
 /* ARMv7 CP10/CP11 access and VFP context enable; no vendor startup. */
 mrc p15,0,r0,c1,c0,2
 orr r0,r0,#0x00f00000
 mcr p15,0,r0,c1,c0,2
 isb
 mov r0,#0x40000000
 vmsr fpexc,r0
#endif
 bl probe_main
 b .
.balign 32
vectors:
 b .
 b fault
 b fault
 b fault
 b data_fault
 b fault
 b fault
 b fault
data_fault:
 /* Data-abort LR is faulting PC+8; shared diagnostic subtracts4. */
 sub lr,lr,#4
 b fault
fault:
 mov r0,lr
 mrs r1,spsr
 cps #0x13
 ldr sp,=0x80f00000
 b fault_report
.global enter
enter:
 mov sp,r1
 mov r1,r0
 mov r0,r2
 bx r1
/* ARM EABI quotient/remainder register bridge to independent C long division. */
.global __aeabi_uldivmod
#if defined(SS_COMPAT_LIBXML_LIBC) || defined(SS_COMPAT_QTCORE_API)
/* Public AAPCS/RTABI word quotient+remainder in r0/r1. Independently authored;
 * existing checked long divider supplies arithmetic, no vendor runtime. */
.global __aeabi_uidivmod
.type __aeabi_uidivmod,%function
__aeabi_uidivmod:
 push {r4,r5,r6,lr}
 mov r4,r0
 mov r5,r1
 bl __udivsi3
 mul r1,r0,r5
 sub r1,r4,r1
 pop {r4,r5,r6,pc}
.size __aeabi_uidivmod,.-__aeabi_uidivmod
#endif
__aeabi_uldivmod:
 push {r4,r5,lr}
 sub sp,sp,#20
 /* Public ARM EABI: stack and uint64_t remainder stay8-byte aligned. */
#ifdef SS_COMPAT_BAD_DIV_ALIGNMENT
 add r4,sp,#4
#else
 add r4,sp,#8
#endif
 str r4,[sp]
 bl ss_udivrem
 ldr r2,[r4]
 ldr r3,[r4,#4]
 add sp,sp,#20
 pop {r4,r5,pc}
.global __aeabi_ldivmod
__aeabi_ldivmod:
 push {r4,r5,lr}
 sub sp,sp,#20
 /* Public ARM EABI: stack and uint64_t remainder stay8-byte aligned. */
#ifdef SS_COMPAT_BAD_DIV_ALIGNMENT
 add r4,sp,#4
#else
 add r4,sp,#8
#endif
 str r4,[sp]
 bl ss_sdivrem
 ldr r2,[r4]
 ldr r3,[r4,#4]
 add sp,sp,#20
 pop {r4,r5,pc}

/* Exercise the public quotient/remainder register contract directly. The
 * current compiler can otherwise choose __udivdi3 rather than this bridge. */
.global ss_div_bridge_test
ss_div_bridge_test:
 push {r4,lr}
 mvn r0,#0
 mvn r1,#0
 mov r2,#2
 mov r3,#0
 bl __aeabi_uldivmod
 cmn r0,#1
 bne 9f
 ldr r4,=0x7fffffff
 cmp r1,r4
 bne 9f
 cmp r2,#1
 bne 9f
 cmp r3,#0
 bne 9f
 mvn r0,#6
 mvn r1,#0
 mov r2,#3
 mov r3,#0
 bl __aeabi_ldivmod
 cmn r0,#2
 bne 9f
 cmn r1,#1
 bne 9f
 cmn r2,#1
 bne 9f
 cmn r3,#1
 bne 9f
 mov r0,#1
 pop {r4,pc}
9:
 mov r0,#0
 pop {r4,pc}
