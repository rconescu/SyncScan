#include "syncscan/platform.h"
#include <stdio.h>
#include <sys/utsname.h>
static int render(void *context, const ss_app *app) {
    char json[16384];
    (void)context;
    if (!ss_app_snapshot(app,json,sizeof(json))) return SS_ERROR;
    return puts(json)<0 ? SS_ERROR : SS_COMPLETE;
}
static int release_display(void *context) { (void)context; return SS_COMPLETE; }
ss_platform ss_portable_platform(int simulation) {
    static struct utsname system;
    ss_platform platform;
    (void)uname(&system);
    platform.environment.os=system.sysname;
    platform.environment.release=system.release;
    platform.environment.architecture=system.machine;
    platform.environment.graphics_adapter="portable-console-view-model";
    platform.environment.simulation=simulation;
    platform.environment.observed=simulation ? SS_CAP_STORAGE : 0;
    platform.environment.qualified=0;
    platform.context=NULL; platform.render=render; platform.release_display=release_display;
    return platform;
}
