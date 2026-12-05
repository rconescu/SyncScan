/* Own compiler-generated C++ allocation/lifetime calls, no vendor headers. */
typedef __SIZE_TYPE__ size_t;
namespace std {struct nothrow_t {};extern const nothrow_t nothrow;}
void *operator new(size_t);void *operator new[](size_t);
void *operator new(size_t,const std::nothrow_t&) noexcept;
void *operator new[](size_t,const std::nothrow_t&) noexcept;
void operator delete(void*) noexcept;void operator delete[](void*) noexcept;
extern "C" int puts(const char *);
extern "C" void ss_observe_allocation(void *);
static unsigned constructed,destroyed;
struct Payload {unsigned value;Payload():value(++constructed){}~Payload(){destroyed++;}};
int main(){
#ifdef SS_CPP_ALLOC_OOM
 puts("SS_CPP_THROWING_ALLOCATION_WITHOUT_UNWINDER_ATTEMPT");void *p=::operator new(16777216u);ss_observe_allocation(p);return p?1:2;
#else
 Payload *one=new Payload,*array=new Payload[8];ss_observe_allocation(one);ss_observe_allocation(array);if(!one||!array||one->value!=1||array[7].value!=9)return 1;
 delete one;delete[] array;if(constructed!=9||destroyed!=9)return 2;
 void *a=::operator new(0),*b=::operator new(0);ss_observe_allocation(a);ss_observe_allocation(b);if(!a||!b||a==b||((size_t)a&7)||((size_t)b&7))return 3;::operator delete(a);::operator delete(b);
 char *failure=new(std::nothrow)char[16777216u];ss_observe_allocation(failure);if(failure)return 4;
 char *small=new(std::nothrow)char[32];ss_observe_allocation(small);if(!small)return 5;small[31]=7;if(small[31]!=7)return 6;delete[] small;
 puts("SS_ARM_COMPILER_CXX_REAL_NEW_DELETE_ARRAY_LIFETIME_ZERO_NOTHROW_PASS");return 0;
#endif
}
