/* Native ARM/Linux reference probe. Not QNX or APIM qualification. */
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <sys/utsname.h>
int main(void) {
    const size_t size=16u*1024u*1024u; size_t i;
    volatile uint32_t *memory=(volatile uint32_t *)malloc(size);
    struct utsname system; unsigned cpu;
    if(!memory || uname(&system))return 1;
#if defined(__arm__)
    __asm__ volatile("mov %0, #6\n\tmul %0, %0, %0\n\tadd %0, %0, #6" : "=&r"(cpu));
#else
#error This probe requires actual ARM code generation
#endif
    for(i=0;i<size/sizeof(*memory);i++)memory[i]=(uint32_t)i ^ 0x5a5aa5a5u;
    for(i=0;i<size/sizeof(*memory);i++)if(memory[i]!=((uint32_t)i ^ 0x5a5aa5a5u))return 2;
    printf("{\"kind\":\"native-arm-linux-probe\",\"instruction_result\":%u,\"memory_verified_bytes\":%lu,\"machine\":\"%s\",\"os\":\"%s\",\"qnx\":false}\n",cpu,(unsigned long)size,system.machine,system.sysname);
    free((void *)memory);return cpu==42?0:3;
}
