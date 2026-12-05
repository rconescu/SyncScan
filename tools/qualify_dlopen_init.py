#!/usr/bin/env python3
"""Actual on-demand initialization of owned catalog DSOs absent from DT_NEEDED.
The owned images are staged, parsed and relocated before main. New file loading,
unmapping and genuine QNX/Qt execution are explicitly not demonstrated.
"""
import json,shutil,sys
from pathlib import Path
from qualify_large_modules import prepare,execute
from syncscan.package import ROOT
from syncscan.packages import digest_file
from syncscan.integrity import atomic_json
def build(ex):
 libs=[]
 for source,path,name in [('dso_leaf.c','dl-init-leaf.so.1','libssleaf.so.1'),('dso_middle.c','dl-init-middle.so.1','libssmiddle.so.1')]:
  shutil.copyfile(ROOT/'emulation/compat'/source,ex.folder/source);target=ex.folder/path
  ex.t.command([*ex.flags,'-fPIC','-shared','-Wl,-soname,'+name,'-Wl,--no-undefined',ex.folder/source,*libs,ex.link_folder/'libc-link-view.so.3','-o',target],ex.folder,'dl-init-build-'+name,seconds=30);libs.append(target)
 source=ROOT/'emulation/compat/dlopen_init_probe.c';shutil.copyfile(source,ex.folder/source.name);p=ex.program(ex.folder/source.name,'dl-init-client');return [p,libs[1],libs[0]]
def runtime(ex,enabled):
 target=ex.folder/('dl-init-runtime.elf' if enabled else 'dl-init-before-runtime.elf');ex.t.command([*ex.flags,'-static','-Wl,--build-id=none','-Wl,-T,runtime.ld','start.S','runtime.c','-DSS_COMPAT_SERVICES','-DSS_COMPAT_MULTI','-DSS_COMPAT_LARGE_LOADER','-DSS_COMPAT_CXX','-DSS_COMPAT_DLOPEN',*(['-DSS_COMPAT_DLOPEN_INIT'] if enabled else []),'-o',target],ex.folder,'dl-init-runtime-'+str(enabled),seconds=30);return target
def before():
 ex=prepare();record_path=ex.t.root/'dlopen-init-before.json'
 if record_path.exists():
  record=json.loads(record_path.read_text())
  if any(digest_file(ex.folder/n)!=row['sha256'] for n,row in record['objects'].items()) or digest_file(ROOT/'emulation/compat/dlopen_init_probe.c')!=record['source_sha256']:raise ValueError('Frozen on-demand library caller changed')
  return record
 objects=build(ex);out=execute(ex,objects,runtime(ex,False),'dl-init-before',2)
 if 'SS_ON_DEMAND_INIT_REFUSED:Library is not initialized' not in out or 'MIDDLE_INIT' in out or 'LEAF_INIT' in out:raise ValueError('Actual uninitialized-library refusal absent')
 record={'kind':'actual-own-ARM-uninitialized-catalog-library-refusal','objects':{p.name:{'bytes':p.stat().st_size,'sha256':digest_file(p)} for p in objects},'source_sha256':digest_file(ROOT/'emulation/compat/dlopen_init_probe.c'),'output':out,'QNX':False,'factory_SYNC':False};atomic_json(ex.t.root/'dlopen-init-before.json',record);return record
def after():
 ex=prepare();record=json.loads((ex.t.root/'dlopen-init-before.json').read_text());objects=[ex.folder/n for n in ['dl-init-client.elf','dl-init-middle.so.1','dl-init-leaf.so.1']]
 if any(digest_file(p)!=record['objects'][p.name]['sha256'] for p in objects) or digest_file(ROOT/'emulation/compat/dlopen_init_probe.c')!=record['source_sha256']:raise ValueError('Frozen on-demand library client changed')
 rt=runtime(ex,True);outputs=[]
 for i in range(3):
  out=execute(ex,objects,rt,'dl-init-after-'+str(i));sequence=['LEAF_INIT','MIDDLE_INIT','SS_ON_DEMAND_REAL_CONSTRUCTORS_DEPENDENCY_AND_PINNED_REOPEN_PASS','MIDDLE_FINI','LEAF_FINI','SS_COMPAT_PROCESS_EXIT'];at=[out.index(s) for s in sequence]
  if at!=sorted(at) or out.count('MIDDLE_INIT')!=1 or out.count('LEAF_INIT')!=1:raise ValueError('Actual on-demand dependency lifecycle failed')
  outputs.append(out)
 # Demonstrate the caller did not link either image as a startup dependency.
 needed=ex.t.command([ex.prefix/'bin'/(ex.t.target+'-readelf'),'-d',objects[0]],ex.folder,'dl-init-main-needed',seconds=30)
 if any(name in needed for name in ['libssmiddle.so.1','libssleaf.so.1']):raise ValueError('On-demand images were actually startup-linked')
 cycle=ex.folder/'dl-init-cycle-leaf.so.1';ex.t.command([*ex.flags,'-fPIC','-shared','-Wl,-soname,libssleaf.so.1','-Wl,--no-as-needed',ex.folder/'dso_leaf.c',objects[1],ex.link_folder/'libc-link-view.so.3','-o',cycle],ex.folder,'dl-init-cycle-build',seconds=30)
 negatives={}
 for label,change,reason in [('missing-dependency',lambda data:[data[0].replace(b'libssleaf.so.1\0',b'libssvoid.so.1\0'),data[1]],'Library dependency is unavailable'),('dependency-cycle',lambda data:[data[0],cycle.read_bytes()],'Library dependency cycle is unsupported')]:
  out=execute(ex,objects,rt,'dl-init-negative-'+label,2,change)
  if reason not in out or 'MIDDLE_INIT' in out or 'LEAF_INIT' in out:raise ValueError('Dependency preflight did not refuse before constructors: '+label)
  negatives[label]=out
 if any(digest_file(p)!=record['objects'][p.name]['sha256'] for p in objects):raise ValueError('Original on-demand images changed')
 report={'kind':'actual-own-on-demand-resident-ARM-library-initialization','same_original_failing_objects':True,'before':record,'outputs':outputs,'negative_controls':negatives,'main_dynamic_entries':needed,'runtime_sha256':digest_file(rt),'new_ELF_file_loading':False,'memory_unmapping':False,'images_remain_pinned_until_shutdown':True,'QNX':False,'Qt':False,'factory_SYNC':False,'source_sha256':{str(p.relative_to(ROOT)):digest_file(p) for p in [ROOT/'emulation/compat'/n for n in ['runtime.c','modules.c','dl.c','dlopen_init_probe.c']]+[Path(__file__)]}};atomic_json(ex.t.root/'dlopen-init-qualification.json',report);return report
if __name__=='__main__':print(json.dumps(after() if '--after' in sys.argv else before(),indent=2))
