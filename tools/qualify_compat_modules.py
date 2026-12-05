#!/usr/bin/env python3
"""Execute own ARM application plus two real dependent ARM shared libraries.
No proprietary constructors/runtime execute; loader uses existing bounded parser.
"""
import json,shutil,struct
from qualify_runtime_services import RuntimeExperiment
from syncscan.package import ROOT
from syncscan.packages import digest_file
from syncscan.integrity import atomic_json
from syncscan.boot_trace import summarize

def qualify():
 ex=RuntimeExperiment();paths={}
 inc=ex.folder/'module-include';shutil.copytree(ROOT/'emulation/compat/include',inc,dirs_exist_ok=True)
 ex.flags[ex.flags.index('-I'):ex.flags.index('-I')]=['-I',inc]
 for name in ('dso_leaf.c','dso_middle.c','dso_client.c','modules.c'):shutil.copyfile(ROOT/'emulation/compat'/name,ex.folder/name)
 for name,source,deps in [('libssleaf.so.1','dso_leaf.c',[]),('libssmiddle.so.1','dso_middle.c',['libssleaf.so.1'])]:
  path=ex.folder/name;ex.t.command([*ex.flags,'-fPIC','-shared','-Wl,-soname,'+name,'-Wl,--no-undefined',source,*[ex.folder/p for p in deps],ex.link_folder/'libc-link-view.so.3','-o',path],ex.folder,'module-build-'+name,seconds=30);paths[name]=path
 program=ex.program(ex.folder/'dso_client.c','module-client',[paths['libssmiddle.so.1'],paths['libssleaf.so.1']])
 first=ex.execute(program,ex.runtime(True),80,'module-first-failure')
 if 'ss_middle_getSS_COMPAT_REJECT:unsupported import' not in first:raise ValueError('Actual single-image dependency failure missing')
 runtime=ex.folder/'multi-runtime.elf';ex.t.command([*ex.flags,'-static','-Wl,--build-id=none','-Wl,-T,runtime.ld','start.S','runtime.c','-DSS_COMPAT_SERVICES','-DSS_COMPAT_MULTI','-o',runtime],ex.folder,'module-runtime-build',seconds=30)
 identities={p:digest_file(p) for p in [program,*paths.values()]}
 def execute(name,expected=0,changes=None):
  for p,sha in identities.items():
   if digest_file(p)!=sha:raise ValueError('Only unchanged own compiled objects are admitted')
  libs=[paths['libssmiddle.so.1'].read_bytes(),paths['libssleaf.so.1'].read_bytes()]
  if changes:libs=changes(libs)
  args=[ex.qemu,'-M','syncscan-omap5-components','-m','256M','-smp','1','-accel','tcg,thread=single','-nodefaults','-nic','none','-display','none','-monitor','none','-serial','stdio','-d','int,unimp,guest_errors','-semihosting-config','enable=on,target=native','-device','loader,file='+str(runtime)+',cpu-num=0','-device','loader,file='+str(program)+',addr=0x82000000,force-raw=on','-device','loader,addr=0x81fff000,data='+str(program.stat().st_size)+',data-len=4']
  for i,data in enumerate(libs):
   if data:
    path=ex.folder/('module-input-'+str(i)+'.elf');path.write_bytes(data);args+=['-device','loader,file='+str(path)+',addr='+hex(0x82400000+i*0x200000)+',force-raw=on']
   args+=['-device','loader,addr='+hex(0x81fff100+i*4)+',data='+str(len(data))+',data-len=4']
  out=ex.t.command(args,ex.folder,'module-'+name,seconds=15,expected=expected)
  return {'output':out,'trace':summarize(out.encode()),'exit_code':expected}
 success=execute('actual-linked-code');sequence=['LEAF_INIT','MIDDLE_INIT','MAIN_INIT','SS_DSO_REAL_CODE_AND_DATA_PASS','MAIN_FINI','MIDDLE_FINI','LEAF_FINI','SS_COMPAT_PROCESS_EXIT']
 indices=[success['output'].index(s) for s in sequence]
 if indices!=sorted(indices):raise ValueError('Dependency lifecycle ordering failed')
 repeated=execute('repeat');negative={}
 def unaligned(a):
  data=bytearray(a[1]);start=struct.unpack_from('<I',data,32)[0];count=struct.unpack_from('<H',data,48)[0]
  for i in range(count):
   at=start+40*i
   if struct.unpack_from('<I',data,at+4)[0]==9:
    target=struct.unpack_from('<I',data,at+16)[0];value=struct.unpack_from('<I',data,target)[0];struct.pack_into('<I',data,target,value+1);return [a[0],bytes(data)]
  raise ValueError('No actual relocation to mutate')
 cycle=ex.folder/'cycle-leaf.so.1'
 ex.t.command([*ex.flags,'-fPIC','-shared','-Wl,-soname,libssleaf.so.1','-Wl,--no-as-needed','dso_leaf.c',paths['libssmiddle.so.1'],ex.link_folder/'libc-link-view.so.3','-o',cycle],ex.folder,'module-cycle-fixture-build',seconds=30)
 for name,change,reason in [('missing-leaf',lambda a:[a[0],b''],'missing module dependency'),('missing-middle',lambda a:[b'',a[1]],'missing module dependency'),('wrong-soname',lambda a:[a[0],a[1].replace(b'libssleaf.so.1\0',b'libssfake.so.1\0')],'dependency soname mismatch'),('missing-symbol',lambda a:[a[0],a[1].replace(b'ss_leaf_get\0',b'ss_leaf_bad\0')],'unsupported import'),('wrong-class',lambda a:[a[0],a[1][:4]+b'\2'+a[1][5:]],'ELF identity'),('unaligned-relocation',unaligned,'relocation target'),('dependency-cycle',lambda a:[a[0],cycle.read_bytes()],'dependency cycle unsupported')]:
  row=execute(name,80,change)
  if reason not in row['output'] or any(s in row['output'] for s in ('MAIN_INIT','LEAF_INIT','SS_COMPAT_PROCESS_EXIT')):raise ValueError('Malformed module executed or was not refused')
  negative[name]=row
 report={'kind':'actual-own-dependent-ARM-shared-library-execution','before':{'output':first,'trace':summarize(first.encode())},'after':success,'repeated':repeated,'negative_controls':negative,'verified_lifecycle':sequence,'objects':{p.name:{'sha256':sha,'bytes':p.stat().st_size} for p,sha in identities.items()},'runtime_sha256':digest_file(runtime),'QNX':False,'factory':False,'original_libc':False,'physical':False,'interfaces':['bounded three-object dependency graph','actual code and data symbol resolution','ARM ABS32, GLOB_DAT, JUMP_SLOT and RELATIVE','dependency-first initialization and reverse finalization','exact own-source admission, unknown dependencies/symbols observable'],'source_sha256':{str(p.relative_to(ROOT)):digest_file(p) for p in [ROOT/'emulation/compat'/n for n in ['runtime.c','start.S','runtime.ld','modules.c','dso_leaf.c','dso_middle.c','dso_client.c']]+[ROOT/'platforms/qnx/startup.S',ROOT/'platforms/qnx/startup.c',ROOT/'tools/qualify_runtime_services.py',__import__('pathlib').Path(__file__)]}}
 atomic_json(ex.t.root/'modules-qualification.json',report);return report
if __name__=='__main__':print(json.dumps(qualify(),indent=2))
