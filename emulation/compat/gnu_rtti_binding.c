/* Binding for unmodified pinned GNU libsupc++ RTTI objects. Their GPL3/GCC
 * Runtime Library Exception3.1 notices remain with the private source build.
 * No exception throwing/unwinding implementation or proprietary C++ runtime.
 */
extern void *ss_gnu_dynamic_cast(const void *,const void *,const void *,int) __asm__("__dynamic_cast");
extern const unsigned char ss_gnu_class_vtable[] __asm__("_ZTVN10__cxxabiv117__class_type_infoE");
extern const unsigned char ss_gnu_si_vtable[] __asm__("_ZTVN10__cxxabiv120__si_class_type_infoE");
extern const unsigned char ss_gnu_vmi_vtable[] __asm__("_ZTVN10__cxxabiv121__vmi_class_type_infoE");
/* Statically linked GNU deleting destructors use the same checked owned heap. */
void ss_gnu_delete(void *) __asm__("_ZdlPv");
void ss_gnu_delete(void *p){free(p);}
