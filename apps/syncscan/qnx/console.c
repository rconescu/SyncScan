/* Minimal real runtime-dependent console acceptance target, no libc stand-ins. */
#include <stddef.h>
extern ptrdiff_t write(int,const void *,size_t);
static int initialized;
__attribute__((constructor)) static void constructed(void){initialized=1;}
int main(int argc,char **argv){
    static const char message[]="SyncScan native C startup\n";
    (void)argv;if(argc<0 || !initialized)return 70;
    return write(1,message,sizeof(message)-1)==(ptrdiff_t)(sizeof(message)-1)?0:71;
}
