/* Owned already-resident module lookup. The reference flag value below is
 * private to this independent test ABI, not qualification of QNX dlfcn.h. */
#include <stddef.h>
#include <stdint.h>
extern void *dlopen(const char *,int);extern void *dlsym(void *,const char *);extern int dlclose(void *);extern char *dlerror(void);
extern int printf(const char *,...);extern int *__get_errno_ptr(void);
int main_exported_value=73;int main_exported_function(void){return 43;}
#define CHECK(x,n) do{if(!(x))return n;}while(0)
int main(void){void *global,*middle,*same,*leaf,*again;int (*call)(void);unsigned i;int *error=__get_errno_ptr();*error=0x55;
 CHECK(dlerror()==NULL,1);global=dlopen(NULL,2);CHECK(global!=NULL&&dlerror()==NULL,2);
 call=(int (*)(void))dlsym(global,"main_exported_function");CHECK(call&&call()==43,3);
 CHECK(*(int *)dlsym(global,"main_exported_value")==73,4);
 middle=dlopen("libssmiddle.so.1",2);same=dlopen("libssmiddle.so.1",2);leaf=dlopen("libssleaf.so.1",2);
 CHECK(middle&&same==middle&&leaf&&leaf!=middle,5);call=(int (*)(void))dlsym(middle,"ss_middle_get");CHECK(call&&call()==12,6);
 call=(int (*)(void))dlsym(middle,"ss_leaf_get");CHECK(call&&call()==9,7);
 CHECK(dlsym(leaf,"ss_middle_get")==NULL&&dlerror()!=NULL&&dlerror()==NULL,8);
 CHECK(dlopen("unavailable.so",2)==NULL&&dlerror()!=NULL&&dlerror()==NULL,9);
 CHECK(dlopen("../../libssmiddle.so.1",2)==NULL&&dlerror()!=NULL,10);
 CHECK(dlopen("libssmiddle.so.1",0x7fffffff)==NULL&&dlerror()!=NULL,11);
 CHECK(dlclose(middle)==0&&dlsym(same,"ss_middle_get")!=NULL&&dlclose(same)==0,12);
 CHECK(dlsym(middle,"ss_middle_get")==NULL&&dlerror()!=NULL&&dlclose(middle)==-1&&dlerror()!=NULL,13);
 again=dlopen("libssmiddle.so.1",2);CHECK(again&&again!=middle&&dlsym(middle,"ss_middle_get")==NULL&&dlerror()!=NULL,14);
 for(i=1;i<256;i++)CHECK(dlopen("libssmiddle.so.1",2)==again,15);
 CHECK(dlopen("libssmiddle.so.1",2)==NULL&&dlerror()!=NULL,16);
 for(i=0;i<256;i++)CHECK(dlclose(again)==0,17);
 CHECK(dlclose(again)==-1&&dlerror()!=NULL,18);
 CHECK(dlclose(leaf)==0&&dlclose(global)==0&&*error==0x55,19);
 printf("SS_RESIDENT_DLOPEN_REAL_CODE_DATA_SCOPE_REFERENCES_ERRORS_PASS\n");return 0;
}
