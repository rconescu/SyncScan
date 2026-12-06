#!/usr/bin/env python3
"""Actual own ARM caller of privately linked free GNU/newlib standard streams.
No QNX claim, physical devices, host files, sockets, or vendor runtime execution.
"""
import json,shutil,struct,sys
from pathlib import Path
from qualify_large_modules import prepare
from build_gnu_streams import build_streams
from syncscan.package import ROOT
from syncscan.packages import digest_file
from syncscan.integrity import atomic_json

def qualify(build_only=False,time_support=False):
 ex=prepare();library=build_streams(ex,time_support=time_support)
 if build_only:return {'kind':'linked-free-standard-stream-runtime','bytes':library.stat().st_size,'sha256':digest_file(library),'provenance':ex.stream_provenance,'executed':False}
 source=ex.folder/'streams-client.c';source.write_text('''extern int printf(const char *,...);extern int ss_stream_probe(void);
extern void init(void *) __asm__("_ZNSt8ios_base4InitC1Ev");
extern void fini(void *) __asm__("_ZNSt8ios_base4InitD1Ev");
extern void wi(void *) __asm__("_ZNSt6_WinitC1Ev");
extern void wf(void *) __asm__("_ZNSt6_WinitD1Ev");
int main(void){unsigned char object[64];unsigned i,j;for(i=0;i<64;i++)object[i]=0xa7;for(j=0;j<10;j++){init(object);wi(object);wf(object);fini(object);}for(i=0;i<64;i++)if(object[i]!=0xa7)return 11;int r=ss_stream_probe();if(r){printf("SS_REAL_STREAM_PROBE_FAILURE:%d\\n",r);return 12;}printf("SS_REAL_GNU_STREAM_FORMAT_PARSE_INPUT_LIFECYCLE_PASS\\n");return 0;}
''')
 program=ex.program(source,'streams-client',[library,ex.folder/'stream-import-view.so.1']);rt=ex.folder/'streams-runtime.elf'
 for name in ['threads.c','threads.S']:shutil.copyfile(ROOT/'emulation/compat'/name,ex.folder/name)
 ex.t.command([*ex.flags,'-static','-Wl,--build-id=none','-Wl,-T,runtime.ld','start.S','runtime.c','threads.S','-DSS_COMPAT_SERVICES','-DSS_COMPAT_LARGE_LOADER','-DSS_COMPAT_MULTI','-DSS_COMPAT_MODULE_TABLE','-DSS_COMPAT_CXX','-DSS_COMPAT_THREADS','-DSS_COMPAT_THREAD_CXX','-DSS_COMPAT_GNU_STREAMS','-o',rt],ex.folder,'streams-runtime',seconds=30)
 table=ex.folder/'streams-module-table.bin';row=struct.pack('<4I64s',0x88000000,library.stat().st_size,0xa00000,0,b'libsyncscan-cxx-streams.so.1');table.write_bytes(struct.pack('<4I',0x31504d53,1,1,96)+row)
 outputs=[]
 for i in range(3):
  args=[ex.qemu,'-M','syncscan-omap5-components','-m','256M','-smp','1','-accel','tcg,thread=single','-nodefaults','-nic','none','-display','none','-monitor','none','-serial','stdio','-d','int,unimp,guest_errors','-semihosting-config','enable=on,target=native','-device','loader,file='+str(rt)+',cpu-num=0','-device','loader,file='+str(program)+',addr=0x82000000,force-raw=on','-device','loader,addr=0x81fff000,data='+str(program.stat().st_size)+',data-len=4','-device','loader,file='+str(table)+',addr=0x81fff200,force-raw=on','-device','loader,file='+str(library)+',addr=0x88000000,force-raw=on']
  out=ex.t.command(args,ex.folder,'streams-execution-'+str(i),seconds=20)
  if not all(s in out for s in ['SS_GNU_REAL_STREAM_OUTPUT:17\n','SS_GNU_REAL_STREAM_ERROR:19\n','SS_GNU_REAL_WIDE_OUTPUT:23\n','SS_REAL_GNU_STREAM_FORMAT_PARSE_INPUT_LIFECYCLE_PASS','SS_COMPAT_PROCESS_EXIT']):raise ValueError('Actual GNU stream behavior absent')
  outputs.append(out)
 report={'kind':'actual-ARM-free-GNU-newlib-stream-execution','outputs':outputs,'provenance':ex.stream_provenance,'program_sha256':digest_file(program),'runtime_sha256':digest_file(rt),'QNX':False,'full_vendor_CPP_ABI':False,'private_single_context_only':True,'original_QML_executed':False};atomic_json(ex.t.root/'gnu-streams-qualification.json',report);return report
if __name__=='__main__':print(json.dumps(qualify('--build' in sys.argv,'--timezone' in sys.argv),indent=2))
