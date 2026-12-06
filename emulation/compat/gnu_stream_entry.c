/* Only initialization contracts observed in the reviewed original QtQml.
 * GNU Init constructs its private byte AND wide streams. No Dinkum FILE or
 * stream-object ABI is exported. These adapters never claim full libcpp.so.4.
 */
extern void ss_gnu_init(void *) __asm__("_ZNSt8ios_base4InitC1Ev");
extern void ss_gnu_fini(void *) __asm__("_ZNSt8ios_base4InitD1Ev");
void ss_wide_init(void *) __asm__("_ZNSt6_WinitC1Ev");
void ss_wide_fini(void *) __asm__("_ZNSt6_WinitD1Ev");
void ss_wide_init(void *p){ss_gnu_init(p);}
void ss_wide_fini(void *p){ss_gnu_fini(p);}
extern void __cxa_finalize(void *);
__attribute__((visibility("hidden"))) void *__dso_handle=&__dso_handle;
static void finish(void) __attribute__((destructor));
static void finish(void){__cxa_finalize(__dso_handle);}
