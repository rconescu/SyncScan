/* On-demand constructors in the independently owned resident-library catalog.
 * Mode2 is the private reference ABI. No file loading or QNX ABI claim. */
extern void *dlopen(const char *,int);extern void *dlsym(void *,const char *);extern int dlclose(void *);extern char *dlerror(void);
extern int printf(const char *,...);
int main(void){void *middle=dlopen("libssmiddle.so.1",2),*leaf,*again;int (*call)(void);
 if(!middle){printf("SS_ON_DEMAND_INIT_REFUSED:%s\n",dlerror());return 2;}
 call=(int (*)(void))dlsym(middle,"ss_middle_get");if(!call||call()!=12)return 3;
 leaf=dlopen("libssleaf.so.1",2);if(!leaf||dlclose(leaf)||dlclose(middle))return 4;
 again=dlopen("libssmiddle.so.1",2);if(!again||again==middle)return 5;
 call=(int (*)(void))dlsym(again,"ss_middle_get");if(!call||call()!=12||dlclose(again))return 6;
 printf("SS_ON_DEMAND_REAL_CONSTRUCTORS_DEPENDENCY_AND_PINNED_REOPEN_PASS\n");return 0;
}
