#!/usr/bin/env python3
"""Actual constructor-time dynamic initialization and teardown ordering.
Owned ELF only. A startup DSO opens an otherwise-unused catalog dependency.
"""
import json,shutil,sys
from pathlib import Path
from qualify_large_modules import prepare,execute
from qualify_dlopen_init import runtime
from syncscan.package import ROOT
from syncscan.packages import digest_file
from syncscan.integrity import atomic_json
def build(ex):
 leaf=ex.folder/'startup-dl-leaf.so.1';shutil.copyfile(ROOT/'emulation/compat/dso_leaf.c',ex.folder/'dso_leaf.c')
 ex.t.command([*ex.flags,'-fPIC','-shared','-Wl,-soname,libssleaf.so.1','-Wl,--no-undefined',ex.folder/'dso_leaf.c',ex.link_folder/'libc-link-view.so.3','-o',leaf],ex.folder,'startup-dl-leaf-build',seconds=30)
 source=ex.folder/'startup-dl-middle.c';source.write_text('''extern void *dlopen(const char *,int);extern void *dlsym(void *,const char *);extern int printf(const char *,...);
static int (*value)(void);
static void begin(void) __attribute__((constructor));static void end(void) __attribute__((destructor));
static void begin(void){void *handle=dlopen("libssleaf.so.1",2);if(handle)value=(int (*)(void))dlsym(handle,"ss_leaf_get");printf("STARTUP_MIDDLE_INIT\\n");}
static void end(void){printf("STARTUP_MIDDLE_FINI\\n");}
int ss_middle_get(void){return value?value():-1;}
''');middle=ex.folder/'startup-dl-middle.so.1';ex.t.command([*ex.flags,'-fPIC','-shared','-Wl,-soname,libssmiddle.so.1','-Wl,--no-undefined',source,ex.link_folder/'libc-link-view.so.3','-o',middle],ex.folder,'startup-dl-middle-build',seconds=30)
 source=ex.folder/'startup-dl-client.c';source.write_text('extern int ss_middle_get(void);extern int printf(const char *,...);int main(void){int actual=ss_middle_get();printf("SS_STARTUP_DYNAMIC_CONSTRUCTOR_VALUE:%d\\n",actual);if(actual!=9)return 42;printf("SS_STARTUP_DYNAMIC_CONSTRUCTOR_PASS\\n");return 0;}\n');p=ex.program(source,'startup-dl-client',[middle]);return [p,middle,leaf]
def before():
 ex=prepare();record_path=ex.t.root/'startup-dlopen-before.json'
 if record_path.exists():
  record=json.loads(record_path.read_text())
  if any(digest_file(ex.folder/n)!=row['sha256'] for n,row in record['objects'].items()):raise ValueError('Frozen constructor-load images changed')
  return record
 objects=build(ex);rt=runtime(ex,True);out=execute(ex,objects,rt,'startup-dl-before',42);saved=ex.folder/'startup-dl-before-runtime.elf';shutil.copyfile(rt,saved)
 if 'SS_STARTUP_DYNAMIC_CONSTRUCTOR_VALUE:11' not in out or out.count('LEAF_INIT')!=2:raise ValueError('Actual duplicate constructor failure absent')
 record={'kind':'actual-own-ARM-constructor-time-load-order-failure','objects':{p.name:{'bytes':p.stat().st_size,'sha256':digest_file(p)} for p in objects},'runtime_sha256':digest_file(saved),'source_sha256':{str(p.relative_to(ROOT)):digest_file(p) for p in [ROOT/'emulation/compat/modules.c',ROOT/'emulation/compat/dl.c']},'output':out,'QNX':False,'factory_SYNC':False};atomic_json(record_path,record);return record
def after():
 ex=prepare();record=json.loads((ex.t.root/'startup-dlopen-before.json').read_text());objects=[ex.folder/n for n in ['startup-dl-client.elf','startup-dl-middle.so.1','startup-dl-leaf.so.1']]
 if any(digest_file(p)!=record['objects'][p.name]['sha256'] for p in objects):raise ValueError('Frozen constructor-load caller changed')
 rt=runtime(ex,True);outputs=[]
 for i in range(3):
  out=execute(ex,objects,rt,'startup-dl-after-'+str(i));sequence=['LEAF_INIT','STARTUP_MIDDLE_INIT','SS_STARTUP_DYNAMIC_CONSTRUCTOR_VALUE:9','SS_STARTUP_DYNAMIC_CONSTRUCTOR_PASS','STARTUP_MIDDLE_FINI','LEAF_FINI','SS_COMPAT_PROCESS_EXIT'];at=[out.index(s) for s in sequence]
  if at!=sorted(at) or out.count('LEAF_INIT')!=1:raise ValueError('Actual constructor initialization/destruction order failed')
  outputs.append(out)
 report={'kind':'actual-own-ARM-constructor-time-dynamic-initialization','same_original_failing_objects':True,'before':record,'outputs':outputs,'runtime_sha256':digest_file(rt),'QNX':False,'Qt':False,'factory_SYNC':False,'source_sha256':{str(p.relative_to(ROOT)):digest_file(p) for p in [ROOT/'emulation/compat/modules.c',ROOT/'emulation/compat/dl.c',Path(__file__),ROOT/'tools/qualify_dlopen_init.py']}};atomic_json(ex.t.root/'startup-dlopen-qualification.json',report);return report
if __name__=='__main__':print(json.dumps(after() if '--after' in sys.argv else before(),indent=2))
