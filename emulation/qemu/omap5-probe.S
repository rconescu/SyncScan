/* Own bare-metal component test. NO QNX runtime or Ford firmware. */
.syntax unified
.arm
.section .text.start,"ax"
.global _start
_start:
    cpsid if
    cps #0x12
    ldr sp, =0x80041000
    cps #0x13
    ldr sp, =0x80040000
    ldr r0, =vectors
    mcr p15, 0, r0, c12, c0, 0
    isb
    bl probe_main
    mov r1, r0
    mov r0, #0x20
    sub sp, sp, #8
    ldr r2, =0x20026
    str r2, [sp]
    str r1, [sp, #4]
    mov r1, sp
    svc #0x123456
1:  wfi
    b 1b
.balign 32
vectors:
    b .
    b .
    b .
    b .
    b .
    b .
    b irq_handler
    b .
irq_handler:
    sub lr, lr, #4
    push {r0-r3, r12, lr}
    ldr r0, =0x4821200c
    ldr r1, [r0]
    ubfx r2, r1, #0, #10
    cmp r2, #1
    ldreq r2, =interrupt_seen
    moveq r3, #1
    streq r3, [r2]
    cmp r2, #70
    bne 2f
    ldr r2,=0x48032028
    mov r3,#2
    str r3,[r2]
    ldr r2,=interrupt_seen
    str r3,[r2]
2:  str r1, [r0, #4]
    ldmia sp!, {r0-r3, r12, pc}^
