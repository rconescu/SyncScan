#include <stdio.h>
int ss_compat_install(void);
int main(void){if(ss_compat_install()){puts("SS_INSTALL_REFUSED");return 39;}puts("SS_INSTALL_COMMITTED");return 0;}
