.syntax unified
.arm
.section .text.start,"ax"
.global _start
_start:
 cpsid if
 ldr sp, =0x40800000
 bl display_main
1: wfi
 b 1b
