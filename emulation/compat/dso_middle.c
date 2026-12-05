#include <unistd.h>
extern int ss_leaf_get(void);
static int adjustment;
static void begin(void) __attribute__((constructor));
static void end(void) __attribute__((destructor));
static void begin(void){adjustment=3;write(1,"MIDDLE_INIT\n",12);}
static void end(void){write(1,"MIDDLE_FINI\n",12);}
int ss_middle_get(void){return ss_leaf_get()+adjustment;}
