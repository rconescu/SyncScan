#include "syncscan/runtime.h"
#include <stdlib.h>
#include <string.h>
#include <stdio.h>
#include <errno.h>
int ss_product_main(int argc, char **argv, int simulator_product) {
    int apim_only=0,homebrew=0,scenario_requested=0;
    int simulation=simulator_product, scenario=SS_PARKED, menu=SS_HOME, i, j;
    unsigned endurance=0; unsigned steps=0; const char *profile=ss_definitions.profiles[0].id, *service=NULL;
    ss_app *app; ss_platform platform;
    for (i=1;i<argc;i++) {
        if (strcmp(argv[i],"--simulate")==0) simulation=1;
        else if (strcmp(argv[i],"--apim-only")==0) apim_only=1;
        else if (strcmp(argv[i],"--homebrew-model")==0) homebrew=1;
        else if (strcmp(argv[i],"--endurance")==0 && i+1<argc) {
            char *end;unsigned long n;errno=0;n=strtoul(argv[++i],&end,10);if(errno||!*argv[i]||*end||n<1||n>3600)return 64;endurance=(unsigned)n;
        }
        else if (strcmp(argv[i],"--snapshot")==0) { /* default output */ }
        else if (strcmp(argv[i],"--profile")==0 && i+1<argc) profile=argv[++i];
        else if (strcmp(argv[i],"--service")==0 && i+1<argc) service=argv[++i];
        else if (strcmp(argv[i],"--scenario")==0 && i+1<argc) {
            i++; for(j=0;j<SS_SCENARIO_COUNT;j++) if(strcmp(argv[i],ss_scenario_name(j))==0) break;
            if(j==SS_SCENARIO_COUNT) return 64;
            scenario=j;scenario_requested=1;
        } else if (strcmp(argv[i],"--menu")==0 && i+1<argc) {
            i++; for(j=0;j<SS_MENU_COUNT;j++) if(strcmp(argv[i],ss_menu_name(j))==0) break;
            if(j==SS_MENU_COUNT) return 64;
            menu=j;
        } else if (strcmp(argv[i],"--steps")==0 && i+1<argc) {
            char *end; unsigned long value;
            i++; errno=0; value=strtoul(argv[i],&end,10);
            if(errno || !*argv[i] || *end || value>120) return 64;
            steps=(unsigned)value;
        } else { fprintf(stderr,"Unsupported application argument\n"); return 64; }
    }
    if(!simulation && (scenario_requested || homebrew))return 77;
    app=apim_only ? ss_app_create_apim(simulation ? SS_SIMULATED : SS_LIVE_READ_ONLY):ss_app_create(simulation ? SS_SIMULATED : SS_LIVE_READ_ONLY,profile);
    if(!app) return 65;
    if(simulation) (void)ss_app_environment(app,homebrew);
    if((simulation && ss_app_scenario(app,scenario)!=SS_COMPLETE) || ss_app_navigate(app,menu)!=SS_COMPLETE) { ss_app_destroy(app); return 65; }
    if(service && ss_app_start_service(app,service,1)!=SS_COMPLETE) { ss_app_destroy(app); return 77; }
    if(steps && ss_app_step(app,steps)!=SS_COMPLETE) { ss_app_destroy(app); return 65; }
#ifdef __QNXNTO__
    platform=simulation ? ss_portable_platform(1) : ss_qnx_platform();
#else
    platform=ss_portable_platform(simulation);
#endif
    if(endurance){if(!simulation){ss_app_destroy(app);return 77;}i=ss_endurance_run(app,endurance);ss_app_destroy(app);return i;}
    {ss_runtime runtime;ss_runtime_hooks hooks={0};
     i=ss_runtime_boot(&runtime,app,platform,hooks,800,480,0);
     if(i==SS_COMPLETE)i=ss_runtime_render(&runtime);
     (void)ss_runtime_stop(&runtime);
    }
    ss_app_destroy(app);
    return i==SS_COMPLETE ? 0 : 74;
}
