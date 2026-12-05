#include <unistd.h>
extern int ss_middle_get(void);
static int ready;
static void begin(void) __attribute__((constructor));
static void end(void) __attribute__((destructor));
static void begin(void){ready=ss_middle_get()==12;write(1,"MAIN_INIT\n",10);}
static void end(void){write(1,"MAIN_FINI\n",10);}
int main(void){if(!ready||ss_middle_get()!=12)return 30;write(1,"SS_DSO_REAL_CODE_AND_DATA_PASS\n",31);return 0;}
