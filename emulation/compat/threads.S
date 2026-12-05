/* Independent AAPCS32 cooperative context transfer. No kernel/SDK source. */
.file "syncscan-cooperative-context.S"
.syntax unified
.arm
.fpu neon
.text
.align 2
.global ss_context_swap
.type ss_context_swap,%function
ss_context_swap:
 stmia r0,{r4-r11}
 str sp,[r0,#32]
 str lr,[r0,#36]
 add r2,r0,#40
 vstmia r2,{d8-d15}
 vmrs r2,fpscr
 str r2,[r0,#104]
 add r2,r1,#40
 vldmia r2,{d8-d15}
 ldr r2,[r1,#104]
 vmsr fpscr,r2
 ldr sp,[r1,#32]
 ldr lr,[r1,#36]
 ldmia r1,{r4-r11}
 bx lr
.size ss_context_swap,.-ss_context_swap
.section .note.GNU-stack,"",%progbits
