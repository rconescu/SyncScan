#!/usr/bin/env python3
"""Execute eight owned dependent ARM DSOs from a bounded staging descriptor.

This private engineering descriptor is compiled-image input, not USB authority,
an arbitrary filesystem loader, a QNX loader or factory execution permission.
"""
import json,shutil,struct,sys
from pathlib import Path
from qualify_large_modules import prepare,runtime
from syncscan.package import ROOT
from syncscan.packages import digest_file
from syncscan.integrity import atomic_json
COUNT=8

def paths(ex):return [ex.folder/'table-client.elf',*[ex.folder/('table-chain-'+str(i)+'.so.1') for i in range(COUNT)]]
def soname(i):return 'libsschain'+str(i)+'.so.1'
def build(ex):
 objects=paths(ex)
 for i,path in enumerate(objects[1:]):
  src=ex.folder/('table-chain-'+str(i)+'.c');expected=i*(i+1)//2
  src.write_text('#include <unistd.h>\n'+('extern int ss_chain_'+str(i-1)+'(void);\n' if i else '')+'static int ready;\nstatic void begin(void) __attribute__((constructor));\nstatic void end(void) __attribute__((destructor));\nstatic void begin(void){ready='+('ss_chain_'+str(i-1)+'()=='+str(expected) if i else '1')+';write(1,"CHAIN'+str(i)+'_INIT\\n",12);}\nstatic void end(void){write(1,"CHAIN'+str(i)+'_FINI\\n",12);}\nint ss_chain_'+str(i)+'(void){return ready?'+str(i+1)+(' +ss_chain_'+str(i-1)+'()' if i else '')+':-900;}\n')
  ex.t.command([*ex.flags,'-fPIC','-shared','-Wl,-soname,'+soname(i),'-Wl,--no-undefined',src,*([objects[i]] if i else []),ex.link_folder/'libc-link-view.so.3','-Wl,-rpath-link,'+str(ex.folder),'-o',path],ex.folder,'table-build-'+str(i),seconds=30)
  # GNU ld's transitive name lookup is confined to these owned build outputs.
  alias=ex.folder/soname(i);shutil.copyfile(path,alias)
 src=ex.folder/'table-client.c';src.write_text('#include <unistd.h>\nextern int ss_chain_7(void);\nint main(void){if(ss_chain_7()!=36)return 42;write(1,"SS_EIGHT_DSO_REAL_CALL_CHAIN_PASS\\n",33);return 0;}\n')
 ex.program(src,'table-client',list(objects[1:]));return objects
def descriptor(objects):
 rows=[]
 for i,p in enumerate(objects[1:]):rows.append(struct.pack('<IIII64s',0x88000000+i*0x800000,p.stat().st_size,0x400000+i*0x200000,0,soname(i).encode()))
 return struct.pack('<IIII',0x31504d53,1,len(rows),16+80*len(rows))+b''.join(rows)
def execute(ex,objects,rt,label,expected=0,transform=None):
 raw=descriptor(objects)
 if transform:raw=transform(bytearray(raw))
 table=ex.folder/'owned-module-table.bin';table.write_bytes(raw);program=objects[0]
 args=[ex.qemu,'-M','syncscan-omap5-components','-m','256M','-smp','1','-accel','tcg,thread=single','-nodefaults','-nic','none','-display','none','-monitor','none','-serial','stdio','-d','int,unimp,guest_errors','-semihosting-config','enable=on,target=native','-device','loader,file='+str(rt)+',cpu-num=0','-device','loader,file='+str(program)+',addr=0x82000000,force-raw=on','-device','loader,addr=0x81fff000,data='+str(program.stat().st_size)+',data-len=4','-device','loader,file='+str(table)+',addr=0x81fff200,force-raw=on']
 for i,p in enumerate(objects[1:]):args+=['-device','loader,file='+str(p)+',addr='+hex(0x88000000+i*0x800000)+',force-raw=on']
 return ex.t.command(args,ex.folder,label,seconds=30,expected=expected)
def before():
 ex=prepare();objects=build(ex);out=execute(ex,objects,runtime(ex,True),'module-table-before',80)
 if 'SS_COMPAT_REJECT:dependency count' not in out:raise ValueError('Actual first dependency-count failure absent')
 record={'kind':'actual-own-eight-DSO-dependency-count-failure','objects':{p.name:{'bytes':p.stat().st_size,'sha256':digest_file(p)} for p in objects},'output':out,'QNX':False,'factory_SYNC':False};atomic_json(ex.t.root/'module-table-before.json',record);return record
def after(cached=False):
 ex=prepare();objects=paths(ex);record=json.loads((ex.t.root/'module-table-before.json').read_text())
 if any(digest_file(p)!=record['objects'][p.name]['sha256'] for p in objects):raise ValueError('Frozen owned module chain changed')
 intermediate=execute(ex,objects,runtime(ex,True),'module-table-count-resolved',80)
 if 'missing module dependency' not in intermediate or 'dependency count' in intermediate:raise ValueError('Actual dependency-count failure not resolved before table integration')
 rt=ex.folder/'module-table-runtime.elf';ex.t.command([*ex.flags,'-static','-Wl,--build-id=none','-Wl,-T,runtime.ld','start.S','runtime.c','-DSS_COMPAT_SERVICES','-DSS_COMPAT_MULTI','-DSS_COMPAT_LARGE_LOADER','-DSS_COMPAT_MODULE_TABLE',*(['-DSS_COMPAT_RELOCATION_CACHE'] if cached else []),'-o',rt],ex.folder,'table-runtime',seconds=30)
 outputs=[];sequence=['CHAIN'+str(i)+'_INIT' for i in range(COUNT)]+['SS_EIGHT_DSO_REAL_CALL_CHAIN_PASS']+['CHAIN'+str(i)+'_FINI' for i in reversed(range(COUNT))]+['SS_COMPAT_PROCESS_EXIT']
 for i in range(3):
  out=execute(ex,objects,rt,'module-table-after-'+str(i));at=[out.index(s) for s in sequence]
  if at!=sorted(at):raise ValueError('Actual eight-DSO lifecycle order failed')
  outputs.append(out)
 def put(at,value):
  def change(raw):struct.pack_into('<I',raw,at,value);return raw
  return change
 def duplicate(raw):raw[16+80+16:16+80+80]=raw[16+16:16+80];return raw
 def no_terminator(raw):raw[32:96]=b'x'*64;return raw
 def missing(raw):raw[32:96]=b'libssabsent.so.1'.ljust(64,b'\0');return raw
 negatives={}
 for name,change,reason in [('version',put(4,2),'module table header'),('count',put(8,9),'module table count'),('length',put(12,17),'module table count'),('source',put(16,0x80000000),'module table source'),('oversize',put(20,0x800001),'module table source'),('bias',put(24,0x83000000),'module table bias'),('duplicate',duplicate,'duplicate module name'),('unterminated',no_terminator,'module table name'),('soname',missing,'dependency soname mismatch')]:
  out=execute(ex,objects,rt,'module-table-negative-'+name,80,change)
  if reason not in out or 'CHAIN0_INIT' in out or 'SS_COMPAT_PROCESS_EXIT' in out:raise ValueError('Invalid descriptor reached execution: '+name)
  negatives[name]=out
 if any(digest_file(p)!=record['objects'][p.name]['sha256'] for p in objects):raise ValueError('Original images changed')
 report={'kind':'actual-own-eight-dependent-ARM-DSO-table-execution','same_original_failing_objects':True,'before':record,'dependency_count_resolved_next_actual_failure':intermediate,'outputs':outputs,'negative_controls':negatives,'runtime_sha256':digest_file(rt),'dependencies':8,'relocation_cache':cached,'arbitrary_external_ELF_admitted':False,'QNX':False,'factory_SYNC':False,'source_sha256':{str(p.relative_to(ROOT)):digest_file(p) for p in [ROOT/'emulation/compat/runtime.c',ROOT/'emulation/compat/modules.c',Path(__file__),ROOT/'tools/qualify_large_modules.py']}};atomic_json(ex.t.root/('module-table-cache-qualification.json' if cached else 'module-table-qualification.json'),report);return report
if __name__=='__main__':print(json.dumps(after('--cached' in sys.argv) if '--after' in sys.argv else before(),indent=2))
