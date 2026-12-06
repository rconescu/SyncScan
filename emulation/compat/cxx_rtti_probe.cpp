/* Owned compiler-generated RTTI cases. Actual casts remain in noinline calls. */
extern "C" int puts(const char *);extern "C" void exit(int);
struct Root {virtual ~Root(){} int marker;};
struct Left:Root{int left;};struct Right:Root{int right;};
struct Other {virtual ~Other(){} int other;};
struct Multiple:Left,Other{int member;};
struct VirtualLeft:virtual Root{};struct VirtualRight:virtual Root{};
struct Diamond:VirtualLeft,VirtualRight{};
struct Repeated:Left,Right{};
__attribute__((noinline)) static Left *down(Root *p){return dynamic_cast<Left *>(p);}
__attribute__((noinline)) static Other *cross(Root *p){return dynamic_cast<Other *>(p);}
__attribute__((noinline)) static Diamond *diamond(Root *p){return dynamic_cast<Diamond *>(p);}
__attribute__((noinline)) static VirtualRight *side(VirtualLeft *p){return dynamic_cast<VirtualRight *>(p);}
__attribute__((noinline)) static Repeated *repeated(Root *p){return dynamic_cast<Repeated *>(p);}
__attribute__((noinline)) static Root *ambiguous(Other *p){return dynamic_cast<Root *>(p);}
struct Ambiguous:Left,Right,Other{};
extern "C" int ss_rtti_run(void){Root root;Left left;Right right;Multiple multiple;Diamond d;Repeated r;Ambiguous a;
 if(down(0)||down(&root)||down(&right)||down(&left)!=&left||down(static_cast<Left *>(&multiple))!=static_cast<Left *>(&multiple))exit(42);
 if(cross(&left)||cross(static_cast<Left *>(&multiple))!=static_cast<Other *>(&multiple))exit(43);
 if(diamond(static_cast<Root *>(&d))!=&d||side(static_cast<VirtualLeft *>(&d))!=static_cast<VirtualRight *>(&d))exit(44);
 if(repeated(static_cast<Left *>(&r))!=&r||repeated(static_cast<Right *>(&r))!=&r||ambiguous(static_cast<Other *>(&a)))exit(45);
 puts("SS_GNU_RTTI_ACTUAL_DOWN_CROSS_VIRTUAL_DIAMOND_REPEATED_AMBIGUOUS_NULL_PASS");return 0;}
