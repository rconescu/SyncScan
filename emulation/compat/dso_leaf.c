/* Own-code dynamic-loader regression, not a factory component. */
#include <unistd.h>
int ss_leaf_value=7;
int *ss_leaf_pointer=&ss_leaf_value;
static void begin(void) __attribute__((constructor));
static void end(void) __attribute__((destructor));
static void begin(void){ss_leaf_value+=2;write(1,"LEAF_INIT\n",10);}
static void end(void){write(1,"LEAF_FINI\n",10);}
int ss_leaf_get(void){return *ss_leaf_pointer;}
