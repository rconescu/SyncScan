#include "syncscan/security.h"
#include "syncscan/safety.h"
#include <string.h>
int ss_security_class_check(int classification, int mutation, int qualified) {
    if (classification<SS_SEC_READ_ONLY || classification>SS_SEC_SERVICE ||
        (mutation!=0 && mutation!=1) || (qualified!=0 && qualified!=1)) return 0;
    if (!mutation) return 1;
    return qualified==1 && classification!=SS_SEC_READ_ONLY;
}
int ss_security_operation(const char *id, int mode) {
    static const char *const registered[]={"configuration","audio-adjustment",
        "synthetic-service","storage-cleanup","application-installation",
        "application-recovery","scoped-undo","fixture-multimodule"};
    size_t i;
    if (!id || mode!=SS_SIMULATED) return 0;
    for(i=0;i<sizeof(registered)/sizeof(registered[0]);i++) if(strcmp(id,registered[i])==0) return 1;
    return 0;
}
int ss_security_feature(const char *id) {
    static const char *const safe[]={"welcome_lighting","lock_feedback","courtesy_seconds"};
    size_t i;
    if(!id)return 0;
    for(i=0;i<sizeof(safe)/sizeof(safe[0]);i++) if(strcmp(id,safe[i])==0)return 1;
    return 0; /* Unknown or security-related fields cannot become writeable data. */
}
int ss_masked_field(uint64_t current,uint64_t mask,uint64_t value,unsigned bits,uint64_t *out) {
    uint64_t limit;
    if(!out || bits<1 || bits>64 || mask==0)return 0;
    limit=bits==64 ? UINT64_MAX:((UINT64_C(1)<<bits)-1);
    if((current & ~limit) || (mask & ~limit) || (value & ~mask))return 0;
    *out=(current & ~mask)|(value & mask);return 1;
}
int ss_masked_combination(const uint64_t *current,const uint64_t *masks,
    const uint64_t *values,const unsigned *bits,size_t count,uint64_t *out) {
    size_t i;uint64_t planned[32];
    if(!current || !masks || !values || !bits || !out || count<1 || count>32)return 0;
    for(i=0;i<count;i++)if(!ss_masked_field(current[i],masks[i],values[i],bits[i],&planned[i]))return 0;
    memcpy(out,planned,count*sizeof(uint64_t));return 1;
}
