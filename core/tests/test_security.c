#include "syncscan/security.h"
#include "syncscan/application.h"
#ifdef NDEBUG
#undef NDEBUG
#endif
#include <assert.h>
#include <string.h>
int main(void) {
    uint64_t out=0,original=0xA5,mask=0x0F,value=0x03;
    int mode,classification,scenario; char snapshot[32768]; ss_app *a;
    for(mode=0;mode<=3;mode++) {
        assert(!ss_security_operation("immobilizer-bypass",mode));
        assert(!ss_security_operation("unregistered",mode));
        assert(ss_security_operation("configuration",mode)==(mode==SS_SIMULATED));
    }
    for(classification=7;classification<=32;classification++) assert(!ss_security_class_check(classification,1,1));
    assert(!ss_security_class_check(0,0,0));
    assert(!ss_security_feature("security_access"));
    assert(ss_masked_field(original,mask,value,8,&out) && out==0xA3);
    assert(!ss_masked_field(original,mask,0x10,8,&out));
    a=ss_app_create_apim(SS_SIMULATED); assert(a);
    assert(ss_app_snapshot(a,snapshot,sizeof(snapshot))<sizeof(snapshot));
    assert(strstr(snapshot,"\"provider_exchanges\":0"));
    assert(strstr(snapshot,"\"external_ecus_simulated\":false"));
    assert(ss_app_homebrew_check(a)!=SS_COMPLETE);
    assert(ss_app_environment(a,1)==SS_COMPLETE);
    assert(ss_app_homebrew_check(a)==SS_COMPLETE);
    for(scenario=1;scenario<SS_SCENARIO_COUNT;scenario++) {
        assert(ss_app_scenario(a,scenario)==SS_COMPLETE);
        if(scenario!=SS_INTERRUPTED_WRITE && scenario!=SS_READBACK_MISMATCH) assert(ss_app_homebrew_check(a)!=SS_COMPLETE);
        assert(ss_app_check_operation(a,SS_CONFIGURATION_EDIT)!=SS_COMPLETE);
        assert(ss_app_check_operation(a,SS_ACTIVE_DIAGNOSTICS)!=SS_COMPLETE);
    }
    ss_app_destroy(a);
    a=ss_app_create_apim(SS_LIVE_QUALIFIED);assert(a);
    assert(ss_app_environment(a,1)!=SS_COMPLETE);
    assert(ss_app_homebrew_check(a)!=SS_COMPLETE);ss_app_destroy(a);
    return 0;
}
