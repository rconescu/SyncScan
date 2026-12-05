#!/usr/bin/env python3
"""Actual owned C++ shared-object constructors and DSO-scoped destruction.
Uses independently authored tiny CRT identity/finalization, not vendor objects.
"""
import json,sys
from pathlib import Path
from qualify_large_modules import prepare,execute
from syncscan.package import ROOT
from syncscan.packages import digest_file
from syncscan.integrity import atomic_json

def build(ex):
 crt=ex.folder/'own-cxx-dso-crt.c';crt.write_text('extern void __cxa_finalize(void *);\n__attribute__((visibility("hidden"))) void *__dso_handle=&__dso_handle;\nstatic void finish(void) __attribute__((destructor));\nstatic void finish(void){__cxa_finalize(__dso_handle);}\n')
 crtobj=ex.folder/'own-cxx-dso-crt.o';ex.t.command([*ex.flags,'-fPIC','-c',crt,'-o',crtobj],ex.folder,'cxx-dso-crt',seconds=30)
 leaf=ex.folder/'cxx-leaf.cpp';leaf.write_text('''extern "C" {int printf(const char *,...);}
static int ready,destroyed;
struct Leaf {Leaf(){ready=9;printf("CXX_LEAF_CTOR\\n");}~Leaf(){ready=0;destroyed++;printf("CXX_LEAF_DTOR\\n");}};
static Leaf leaf;
extern "C" int ss_leaf_get(void){return ready;}
static void finish(void) __attribute__((destructor));
static void finish(void){if(destroyed!=1)__builtin_trap();printf("CXX_LEAF_FINI\\n");}
''')
 middle=ex.folder/'cxx-middle.cpp';middle.write_text('''extern "C" {int printf(const char *,...);int ss_leaf_get(void);void __cxa_finalize(void *);extern void *__dso_handle;}
static int ready,destroyed;
struct Middle {Middle(){ready=ss_leaf_get()==9;printf("CXX_MIDDLE_CTOR\\n");}~Middle(){if(ss_leaf_get()!=9)__builtin_trap();ready=0;destroyed++;printf("CXX_MIDDLE_DTOR\\n");}};
static Middle middle;
extern "C" int ss_middle_get(void){return ready?ss_leaf_get()+3:-1;}
extern "C" int ss_middle_finish(void){__cxa_finalize(__dso_handle);return destroyed;}
static void finish(void) __attribute__((destructor));
static void finish(void){if(destroyed!=1)__builtin_trap();printf("CXX_MIDDLE_FINI\\n");}
''')
 main=ex.folder/'cxx-dso-client.c';main.write_text('extern int printf(const char *,...);extern int ss_leaf_get(void),ss_middle_get(void),ss_middle_finish(void);int main(void){if(ss_middle_get()!=12||ss_leaf_get()!=9)return 1;if(ss_middle_finish()!=1||ss_middle_finish()!=1||ss_middle_get()!=-1||ss_leaf_get()!=9)return 2;printf("SS_REAL_CXX_DSOS_SCOPED_DESTRUCTION_PASS\\n");return 0;}\n')
 flags=[str(x) for x in ex.flags];flags[0]=str(ex.prefix/'bin'/(ex.t.target+'-g++'));flags[flags.index('-std=c99')]='-std=c++11'
 libs=[]
 for path,source,name in [(ex.folder/'cxx-leaf.so.1',leaf,'libssleaf.so.1'),(ex.folder/'cxx-middle.so.1',middle,'libssmiddle.so.1')]:
  obj=source.with_suffix('.o');ex.t.command([*flags,'-fPIC','-fno-exceptions','-fno-rtti','-fuse-cxa-atexit','-c',source,'-o',obj],ex.folder,'cxx-dso-compile-'+name,seconds=30)
  # The genuine libc metadata-only view advertises __aeabi_atexit. Other
  # lifecycle symbols use the own import-only view from the earlier experiment.
  ex.t.command([*ex.flags,'-shared','-Wl,-soname,'+name,'-Wl,--no-undefined',obj,crtobj,*libs,ex.folder/'libsyncscan-cxx.so.1',ex.link_folder/'libc-link-view.so.3','-o',path],ex.folder,'cxx-dso-link-'+name,seconds=30);libs.append(path)
 program=ex.program(main,'cxx-dso-client',[*libs,ex.folder/'libsyncscan-cxx.so.1']);return [program,libs[1],libs[0]]
def before():
 ex=prepare();objects=build(ex)
 # The views name an independently provided runtime binding, not another DSO
 # needing code loading. The loader must explicitly recognize that namespace.
 rt=ex.folder/'cxx-dso-before-runtime.elf';ex.t.command([*ex.flags,'-static','-Wl,--build-id=none','-Wl,-T,runtime.ld','start.S','runtime.c','-DSS_COMPAT_SERVICES','-DSS_COMPAT_MULTI','-DSS_COMPAT_LARGE_LOADER','-DSS_COMPAT_CXX','-o',rt],ex.folder,'cxx-dso-before-runtime',seconds=30)
 out=execute(ex,objects,rt,'cxx-dso-before',80)
 if 'libsyncscan-cxx.so.1SS_COMPAT_REJECT:missing module dependency' not in out:raise ValueError('Actual named runtime dependency gap absent')
 record={'kind':'actual-own-CXX-DSO-runtime-dependency-failure','objects':{p.name:{'sha256':digest_file(p),'bytes':p.stat().st_size} for p in objects},'output':out,'QNX':False,'Qt':False};atomic_json(ex.t.root/'cxx-modules-before.json',record);return record
def after():
 ex=prepare();objects=[ex.folder/n for n in ['cxx-dso-client.elf','cxx-middle.so.1','cxx-leaf.so.1']];record=json.loads((ex.t.root/'cxx-modules-before.json').read_text())
 if any(digest_file(p)!=record['objects'][p.name]['sha256'] for p in objects):raise ValueError('Frozen own C++ modules changed')
 rt=ex.folder/'cxx-dso-runtime.elf';ex.t.command([*ex.flags,'-static','-Wl,--build-id=none','-Wl,-T,runtime.ld','start.S','runtime.c','-DSS_COMPAT_SERVICES','-DSS_COMPAT_MULTI','-DSS_COMPAT_LARGE_LOADER','-DSS_COMPAT_CXX','-o',rt],ex.folder,'cxx-dso-runtime',seconds=30)
 outputs=[];sequence=['CXX_LEAF_CTOR','CXX_MIDDLE_CTOR','CXX_MIDDLE_DTOR','SS_REAL_CXX_DSOS_SCOPED_DESTRUCTION_PASS','CXX_LEAF_DTOR','CXX_MIDDLE_FINI','CXX_LEAF_FINI','SS_COMPAT_PROCESS_EXIT']
 for i in range(3):
  out=execute(ex,objects,rt,'cxx-dso-after-'+str(i));at=[out.index(s) for s in sequence]
  if at!=sorted(at) or out.count('CXX_MIDDLE_DTOR')!=1 or out.count('CXX_LEAF_DTOR')!=1:raise ValueError('Actual C++ DSO destructor order/count failed')
  outputs.append(out)
 report={'kind':'actual-own-ARM-CXX-dependent-library-lifecycle','before':record,'same_original_failing_objects':True,'outputs':outputs,'runtime_sha256':digest_file(rt),'actual_CXX_DSO_constructors_and_destructors':True,'QNX':False,'Qt':False,'dlopen_implemented':False,'exceptions_implemented':False,'source_sha256':{str(p.relative_to(ROOT)):digest_file(p) for p in [ROOT/'emulation/compat/runtime.c',ROOT/'emulation/compat/cxx.c',ROOT/'emulation/compat/modules.c',Path(__file__)]}};atomic_json(ex.t.root/'cxx-modules-qualification.json',report);return report
if __name__=='__main__':print(json.dumps(after() if '--after' in sys.argv else before(),indent=2))
