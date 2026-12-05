#!/usr/bin/env python3
"""Actual own large ARM DSOs cross loader limits observed in retained QtCore.
Only owned generated images execute. This is not Qt or factory execution.
The small default runtime remains unchanged; larger bounds are opt-in research.
"""
import json,shutil,struct,sys
from pathlib import Path
from qualify_runtime_services import RuntimeExperiment
from syncscan.package import ROOT
from syncscan.packages import digest_file
from syncscan.integrity import atomic_json
from syncscan.elf_dynamic import dynamic_view

def prepare():
 ex=RuntimeExperiment();inc=ex.folder/'module-include';shutil.copytree(ROOT/'emulation/compat/include',inc,dirs_exist_ok=True);ex.flags[ex.flags.index('-I'):ex.flags.index('-I')]=['-I',inc]
 for name in ['modules.c','dso_leaf.c','dso_client.c']:shutil.copyfile(ROOT/'emulation/compat'/name,ex.folder/name)
 return ex
def build(ex):
 source=ex.folder/'large-middle.c';source.write_text('''/* Independently authored loader boundary workload. */
#include <unistd.h>
extern int ss_leaf_get(void);
typedef int (*callback)(void);
static int ready;
static const volatile unsigned char payload[5*1024*1024]={[0]=17,[5*1024*1024-1]=73};
'''+''.join('int ss_large_fn_%d(void){return %d;}\n'%(i,i) for i in range(7000))+'''
static callback volatile callbacks[]={'''+','.join('ss_large_fn_'+str(i) for i in range(1200))+'''};
static void begin(void) __attribute__((constructor));
static void end(void) __attribute__((destructor));
static void begin(void){ready=ss_leaf_get()==9;write(1,"MIDDLE_INIT\\n",12);}
static void end(void){write(1,"MIDDLE_FINI\\n",12);}
int ss_middle_get(void){unsigned i;if(!ready||payload[0]!=17||payload[sizeof(payload)-1]!=73)return -1;for(i=0;i<1200;i++)if(callbacks[i]()!=(int)i)return -2;return ss_leaf_get()+3;}
''')
 leaf=ex.folder/'large-leaf.so.1';middle=ex.folder/'large-middle.so.1'
 for path,name,source,deps in [(leaf,'libssleaf.so.1',ex.folder/'dso_leaf.c',[]),(middle,'libssmiddle.so.1',source,[leaf])]:
  ex.t.command([*ex.flags,'-fPIC','-shared','-Wl,-soname,'+name,'-Wl,--no-undefined',source,*deps,ex.link_folder/'libc-link-view.so.3','-o',path],ex.folder,'large-module-build-'+name,seconds=30)
 program=ex.program(ex.folder/'dso_client.c','large-module-client',[middle,leaf]);return [program,middle,leaf]
def runtime(ex,large):
 target=ex.folder/('large-module-runtime.elf' if large else 'small-module-runtime.elf')
 ex.t.command([*ex.flags,'-static','-Wl,--build-id=none','-Wl,-T,runtime.ld','start.S','runtime.c','-DSS_COMPAT_SERVICES','-DSS_COMPAT_MULTI',*(['-DSS_COMPAT_LARGE_LOADER'] if large else []),'-o',target],ex.folder,'large-loader-runtime-'+str(large),seconds=30);return target
def execute(ex,paths,rt,label,expected=0,change=None):
 program,middle,leaf=paths;data=[middle.read_bytes(),leaf.read_bytes()]
 if change:data=change(data)
 args=[ex.qemu,'-M','syncscan-omap5-components','-m','256M','-smp','1','-accel','tcg,thread=single','-nodefaults','-nic','none','-display','none','-monitor','none','-serial','stdio','-d','int,unimp,guest_errors','-semihosting-config','enable=on,target=native','-device','loader,file='+str(rt)+',cpu-num=0','-device','loader,file='+str(program)+',addr=0x82000000,force-raw=on','-device','loader,addr=0x81fff000,data='+str(program.stat().st_size)+',data-len=4']
 for i,content in enumerate(data):
  path=ex.folder/('large-input-'+str(i)+'.elf');path.write_bytes(content)
  args+=['-device','loader,file='+str(path)+',addr='+hex(0x88000000+i*0x800000)+',force-raw=on','-device','loader,addr='+hex(0x81fff100+i*4)+',data='+str(len(content))+',data-len=4']
 return ex.t.command(args,ex.folder,label,seconds=30,expected=expected)
def before():
 ex=prepare();paths=build(ex);output=execute(ex,paths,runtime(ex,False),'large-module-before',80)
 if 'module image limit' not in output:raise ValueError('Actual first loader size failure absent')
 report={'kind':'actual-own-large-ARM-DSO-loader-failure','objects':{p.name:{'sha256':digest_file(p),'bytes':p.stat().st_size} for p in paths},'output':output,'QNX':False,'Qt':False};atomic_json(ex.t.root/'large-modules-before.json',report);return report
def after():
 ex=prepare();record=json.loads((ex.t.root/'large-modules-before.json').read_text());paths=[ex.folder/n for n in ['large-module-client.elf','large-middle.so.1','large-leaf.so.1']]
 if any(digest_file(p)!=record['objects'][p.name]['sha256'] for p in paths):raise ValueError('Frozen owned large DSOs changed')
 rt=runtime(ex,True);outputs=[]
 for i in range(3):
  out=execute(ex,paths,rt,'large-module-after-'+str(i));sequence=['LEAF_INIT','MIDDLE_INIT','MAIN_INIT','SS_DSO_REAL_CODE_AND_DATA_PASS','MAIN_FINI','MIDDLE_FINI','LEAF_FINI','SS_COMPAT_PROCESS_EXIT'];at=[out.index(s) for s in sequence]
  if at!=sorted(at):raise ValueError('Actual large DSO lifecycle failed')
  outputs.append(out)
 def outside(data):
  b=bytearray(data[0]);offset=struct.unpack_from('<I',b,28)[0];count=struct.unpack_from('<H',b,44)[0]
  for i in range(count):
   at=offset+i*32
   if struct.unpack_from('<I',b,at)[0]==1:struct.pack_into('<I',b,at+8,0x2000000);break
  return [bytes(b),data[1]]
 def excessive_symbols(data):
  b=bytearray(data[0]);view=dynamic_view(bytes(b));struct.pack_into('<I',b,view['hash_at']+4,16385);return [bytes(b),data[1]]
 def excessive_relocations(data):
  b=bytearray(data[0]);view=dynamic_view(bytes(b));start=view['dynamic']['offset']
  for at in range(start,start+view['dynamic']['filesz'],8):
   tag=struct.unpack_from('<I',b,at)[0]
   if tag==18:struct.pack_into('<I',b,at+4,262152)
   # Otherwise the larger REL range first hits the independent overlap guard.
   # Disable the fixture's PLT range to exercise the size guard specifically.
   if tag==2:struct.pack_into('<I',b,at+4,0)
  return [bytes(b),data[1]]
 negatives={}
 for label,change,reason in [('range',outside,'ELF segment'),('symbols',excessive_symbols,'ELF hash counts'),('relocations',excessive_relocations,'relocation table')]:
  out=execute(ex,paths,rt,'large-module-refusal-'+label,80,change)
  if reason not in out or 'LEAF_INIT' in out:raise ValueError('Malformed large object reached execution: '+label)
  negatives[label]=out
 if any(digest_file(p)!=record['objects'][p.name]['sha256'] for p in paths):raise ValueError('Input images changed during execution')
 view=dynamic_view(paths[1].read_bytes());metrics={'file_bytes':paths[1].stat().st_size,'dynamic_symbols':len(view['symbols']),'REL_bytes':view['tags'].get(18,0),'PLT_REL_bytes':view['tags'].get(2,0),'mapped_bytes':sum(p['memsz'] for p in view['loads'])}
 if metrics['file_bytes']<=1048576 or metrics['dynamic_symbols']<=4096 or metrics['REL_bytes']<=8192:raise ValueError('Actual workload did not cross the prior loader bounds')
 report={'kind':'actual-own-large-ARM-DSO-loader-execution','same_original_failing_objects':True,'before':record,'outputs':outputs,'negative_controls':negatives,'runtime_sha256':digest_file(rt),'actual_large_ELF_metrics':metrics,'workload':{'exported_functions':7000,'function_pointer_relocations':1200,'initialized_data_bytes':5*1024*1024},'QNX':False,'Qt':False,'factory_SYNC':False,'source_sha256':{str(p.relative_to(ROOT)):digest_file(p) for p in [ROOT/'emulation/compat/runtime.c',ROOT/'emulation/compat/modules.c',Path(__file__)]}}
 atomic_json(ex.t.root/'large-modules-qualification.json',report);return report
if __name__=='__main__':print(json.dumps(after() if '--after' in sys.argv else before(),indent=2))
