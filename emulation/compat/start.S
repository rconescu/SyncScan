/* Independently authored reference boot, not a vendor BSP or QNX kernel. */
.syntax unified
.arm
.section .text.start,"ax"
.global _start
_start:
 cpsid if
 ldr sp,=0x80400000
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
 ldr sp,=0x80400000
 b fault_report
.global enter
enter:
 mov sp,r1
 mov r1,r0
 mov r0,#0
 bx r1
/* ARM EABI quotient/remainder register bridge to independent C long division. */
.global __aeabi_uldivmod
__aeabi_uldivmod:
 push {r4,r5,lr}
 sub sp,sp,#12
 add r4,sp,#4
 str r4,[sp]
 bl ss_udivrem
 ldr r2,[sp,#4]
 ldr r3,[sp,#8]
 add sp,sp,#12
 pop {r4,r5,pc}
.global __aeabi_ldivmod
__aeabi_ldivmod:
 push {r4,r5,lr}
 sub sp,sp,#12
 add r4,sp,#4
 str r4,[sp]
 bl ss_sdivrem
 ldr r2,[sp,#4]
 ldr r3,[sp,#8]
 add sp,sp,#12
 pop {r4,r5,pc}
