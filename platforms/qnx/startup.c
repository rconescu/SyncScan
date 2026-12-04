/* Independently implemented C99 lifecycle, not an extracted vendor CRT.
 * _init_libc's interface is corroborated by public QNX/FPC source interfaces
 * and the real runtime export. No target execution/ABI qualification is claimed.
 */
#ifndef SYNCSCAN_QNX_STARTUP_RESEARCH
#error QNX startup has not been qualified for deployment
#endif
#include <stddef.h>
#include <stdint.h>
typedef void (*ss_initializer)(void);
extern void _init_libc(int, char **, char **, void *, ss_initializer);
extern int atexit(ss_initializer);
extern void exit(int) __attribute__((noreturn));
extern void _exit(int) __attribute__((noreturn));
extern int main(int, char **);
extern ss_initializer __preinit_array_start[], __preinit_array_end[];
extern ss_initializer __init_array_start[], __init_array_end[];
extern ss_initializer __fini_array_start[], __fini_array_end[];
static void finalize(void) {
    ss_initializer *p=__fini_array_end;
    while(p!=__fini_array_start){--p;if(*p)(*p)();}
}
static void initialize(ss_initializer *p,ss_initializer *end) {
    while(p!=end){if(*p)(*p)();++p;}
}
void ss_qnx_process_start(uintptr_t *stack,ss_initializer loader_finalizer) {
    int argc=(int)stack[0];char **argv=(char **)(stack+1),**environment,**cursor;
    size_t count=0;
    /* The pointer vector is OS-owned. Bounds do not authenticate an OS or make
     * this usable for importing arbitrary user-supplied memory. */
    if(argc<0 || argc>4096)__builtin_trap();
    environment=argv+(size_t)argc+1;cursor=environment;
    while(*cursor && count<4096){++cursor;++count;}
    if(count==4096)__builtin_trap();
    _init_libc(argc,argv,environment,(void *)(cursor+1),loader_finalizer);
    if(atexit(finalize)!=0)_exit(70);
    initialize(__preinit_array_start,__preinit_array_end);
    initialize(__init_array_start,__init_array_end);
    exit(main(argc,argv));
}
