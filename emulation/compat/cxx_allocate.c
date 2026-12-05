/* Independent Itanium/ARM allocation subset. Real checked heap, with actual
 * compiler construction/array cookies/destruction. No RTTI or unwinder.
 * Throwing OOM explicitly aborts rather than returning false success; nothrow
 * OOM returns null. This is not full standard exception behavior. */
static const unsigned char ss_cpp_nothrow_tag=0;
static void *ss_cpp_allocate(size_t bytes){void *p=malloc(bytes?bytes:1);if(!p)abort();return p;}
static void *ss_cpp_allocate_nothrow(size_t bytes,const void *tag){(void)tag;return malloc(bytes?bytes:1);}
static void ss_cpp_deallocate(void *p){free(p);}
