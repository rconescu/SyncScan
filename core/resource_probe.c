#include "syncscan/application.h"
#include <stdio.h>
#include <time.h>
int main(void) {
    ss_app *a=ss_app_create(SS_SIMULATED,NULL);unsigned i;clock_t begin=clock();
    if(!a)return 1;
    for(i=0;i<43200;i++) if(ss_app_step(a,1)!=SS_COMPLETE){ss_app_destroy(a);return 1;}
    printf("{\"kind\":\"host-resource-probe\",\"simulated_seconds\":43200,\"application_state_bytes\":%lu,\"cpu_seconds\":%.6f,\"hardware_validated\":false}\n",(unsigned long)ss_app_size(),(double)(clock()-begin)/CLOCKS_PER_SEC);
    ss_app_destroy(a);return 0;
}
