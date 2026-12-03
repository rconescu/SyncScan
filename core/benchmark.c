#include "syncscan/protocol.h"
#include "syncscan/transport.h"
#include <stdio.h>
#include <time.h>
int main(void) {
    const uint8_t rpm[]={0x41,0x0c,0x1a,0xf8};
    double result=0, checksum=0;
    unsigned i;
    clock_t start=clock();
    for(i=0;i<1000000;i++) {
        if(ss_pid_decode(rpm,sizeof(rpm),&result)!=SS_COMPLETE)return 1;
        checksum+=result;
    }
    printf("{\"kind\":\"host-native-benchmark\",\"iterations\":1000000,\"cpu_seconds\":%.9f,\"checksum\":%.0f,\"isotp_state_bytes\":%lu,\"poll_budget_bytes\":%lu}\n",
        (double)(clock()-start)/CLOCKS_PER_SEC,checksum,(unsigned long)sizeof(ss_isotp),(unsigned long)sizeof(ss_poll_budget));
    return 0;
}
