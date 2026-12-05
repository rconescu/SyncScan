/* Independent ARM entry bridge. No SDK/CRT implementation copied.
 * ABI observation: initial stack words; loader finalizer in r0.
 * This remains research-only until actual runtime qualification.
 */
#ifndef SYNCSCAN_QNX_STARTUP_RESEARCH
#error QNX startup has not been qualified for deployment
#endif
.file "syncscan-qnx-process-entry.S"
.syntax unified
.arm
.text
.align 2
.global _start
.type _start,%function
_start:
 mov r1, r0
 mov r0, sp
 bic sp, sp, #7
 bl ss_qnx_process_start
1: b 1b
.size _start,.-_start
/* Public QNX ELF stack-note format; sizes are research budgets only. */
.section .note.QNX,"a",%note
.balign 4
.long 4,8,3
.asciz "QNX"
.balign 4
.long 131072,4096
.section .note.GNU-stack,"",%progbits
