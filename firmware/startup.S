.syntax unified
.cpu cortex-m0plus
.thumb
.section .vectors, "a", %progbits
.word _stack
.word reset_handler
.rept 46
.word default_handler
.endr
.section .text.reset_handler, "ax", %progbits
.global reset_handler
.thumb_func
reset_handler:
    ldr r0, =_bss_begin
    ldr r1, =_bss_end
    movs r2, #0
1:  cmp r0, r1
    bhs 2f
    stm r0!, {r2}
    b 1b
2:  bl protection_main
    b default_handler
.ltorg
.thumb_func
default_handler:
    b default_handler
