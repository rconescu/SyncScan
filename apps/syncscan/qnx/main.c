/* Native radio entry: actual production state, unknown physical capabilities.
 * Console qualification precedes graphics. No live provider, writes or routines.
 */
#include "syncscan/application.h"
#include <stddef.h>
extern ptrdiff_t write(int,const void *,size_t);
int main(int argc,char **argv) {
    char result[16384];size_t used=0,size;ss_app *app;
    (void)argv;if(argc!=1)return 64;
    app=ss_app_create_apim(SS_LIVE_READ_ONLY);if(!app)return 70;
    size=ss_app_snapshot(app,result,sizeof(result));
    if(!size){ss_app_destroy(app);return 71;}
    /* snapshot's success result is boolean, so determine the bounded length. */
    for(size=0;size<sizeof(result) && result[size];++size){}
    if(size==sizeof(result)){ss_app_destroy(app);return 72;}
    while(used<size){ptrdiff_t n=write(1,result+used,size-used);if(n<=0){ss_app_destroy(app);return 73;}used+=(size_t)n;}
    ss_app_destroy(app);return 0;
}
