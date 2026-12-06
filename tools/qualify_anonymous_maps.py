#!/usr/bin/env python3
"""Actual ARM small-page memory protection, allocation and fault controls."""
import json,shutil,sys
from pathlib import Path
from qualify_runtime_services import RuntimeExperiment
from syncscan.package import ROOT
from syncscan.packages import digest_file
from syncscan.integrity import atomic_json

def qualify():
 ex=RuntimeExperiment()
 for name in ['threads.c','threads.S','memory_maps.c']:shutil.copyfile(ROOT/'emulation/compat'/name,ex.folder/name)
 source=ex.folder/'anonymous-map-client.c';source.write_text('''extern void *mmap(void *,unsigned,int,int,int,unsigned);extern int munmap(void *,unsigned);extern int printf(const char *,...);extern int *__get_errno_ptr(void);extern int __cxa_guard_acquire(unsigned *);extern void __cxa_guard_release(unsigned *);
#ifndef EDGE
#define EDGE 0
#endif
int main(void){unsigned i;volatile unsigned char *p=mmap(0,8193,0x300,0x80002,-1,0);if(p==(void *)-1||((unsigned)p&4095))return 1;for(i=0;i<12288;i++)if(p[i])return 2;p[0]=19;p[8192]=73;p[12287]=31;if(munmap((void *)p,8193))return 3;
 if(EDGE==1)return p[8192];
 p=mmap(0,4096,EDGE==2?0x100:EDGE==3?0:0x300,0x80002,-1,0);if(p==(void *)-1)return 4;
 if(EDGE==2){p[0]=1;return 90;}if(EDGE==3)return p[0];
 if(EDGE==4||EDGE==5){
  if(munmap((void *)p,4096))return 20;p=mmap(0,12288,0x300,0x80002,-1,0);
  if(mmap((void *)p,4096,0,0x80012,-1,0)!=(void *)p||mmap((void *)(p+8192),4096,0,0x80012,-1,0)!=(void *)(p+8192))return 21;
  p[4096]=29;if(p[4096]!=29)return 22;return p[EDGE==4?0:8192];
 }
 if(p[0])return 5;if(__cxa_guard_acquire((unsigned *)p)!=1)return 14;__cxa_guard_release((unsigned *)p);if(__cxa_guard_acquire((unsigned *)p)!=0)return 15;if(munmap((void *)p,4096))return 6;
 if(mmap(0,0,0x300,0x80002,-1,0)!=(void *)-1||*__get_errno_ptr()!=22)return 7;
 if(mmap(0,4096,0x300,0x80002,4,0)!=(void *)-1||*__get_errno_ptr()!=89)return 8;
 if(mmap(0,4096,0x700,0x80002,-1,0)!=(void *)-1||*__get_errno_ptr()!=89)return 9;
 if(munmap((void *)p,4096)!=-1||*__get_errno_ptr()!=22)return 10;
 p=mmap(0,12288,0x300,0x80002,-1,0);if(p==(void *)-1)return 23;
 if(mmap((void *)p,4096,0,0x80012,-1,0)!=(void *)p||mmap((void *)(p+8192),4096,0,0x80012,-1,0)!=(void *)(p+8192))return 24;
 p[4096]=29;if(p[4096]!=29)return 25;
 if(mmap((void *)(p+1),4096,0,0x80012,-1,0)!=(void *)-1||*__get_errno_ptr()!=22)return 26;
 if(mmap((void *)0x80001000,4096,0,0x80012,-1,0)!=(void *)-1||*__get_errno_ptr()!=22)return 27;
 if(mmap((void *)(p+4096),4096,0x100,0x80012,-1,0)!=(void *)(p+4096)||p[4096])return 28;
 if(munmap((void *)p,12288))return 29;
 p=mmap(0,32*1024*1024,0x300,0x80002,-1,0);if(p==(void *)-1)return 11;
 if(mmap(0,4096,0x300,0x80002,-1,0)!=(void *)-1||*__get_errno_ptr()!=12)return 12;
 p[32*1024*1024-1]=23;if(p[32*1024*1024-1]!=23||munmap((void *)p,32*1024*1024))return 13;
 printf("SS_ACTUAL_ANONYMOUS_RAM_PAGE_ROUND_ZERO_REUSE_QUOTA_UNMAP_PASS\\n");return 0;}
''')
 rt=ex.folder/'anonymous-map-runtime.elf';ex.t.command([*ex.flags,'-static','-Wl,--build-id=none','-Wl,-T,runtime.ld','start.S','runtime.c','threads.S','-DSS_COMPAT_SERVICES','-DSS_COMPAT_THREADS','-DSS_COMPAT_THREAD_CXX','-DSS_COMPAT_CXX','-DSS_COMPAT_ANON_MAPS','-o',rt],ex.folder,'anonymous-map-runtime',seconds=30)
 view=ex.folder/'map-guard-import.S';view.write_text('.syntax unified\n.text\n'+''.join('.global '+name+'\n.type '+name+',%function\n'+name+':\nbx lr\n' for name in ['__cxa_guard_acquire','__cxa_guard_release']))
 library=ex.folder/'map-guard-import.so.1';ex.t.command([*ex.flags,'-shared','-Wl,-soname,libsyncscan-map-guard.so.1',view,'-o',library],ex.folder,'map-guard-import-view',seconds=30)
 outputs=[];controls={}
 for edge in range(6):
  ex.flags.append('-DEDGE='+str(edge));program=ex.program(source,'anonymous-map-client-'+str(edge),[library]);ex.flags.pop()
  for i in range(3 if not edge else 1):
   out=ex.execute(program,rt,91 if edge else 0,'anonymous-map-'+str(edge)+'-'+str(i))
   if edge:
    expected_fault='dfar=04002000' if edge in (1,5) else 'dfar=04000000'
    if expected_fault not in out or 'SS_COMPAT_EXCEPTION' not in out:raise ValueError('Required actual MMU fault absent')
    controls[str(edge)]=out
   elif 'SS_ACTUAL_ANONYMOUS_RAM_PAGE_ROUND_ZERO_REUSE_QUOTA_UNMAP_PASS' not in out:raise ValueError('Actual mapping behavior absent')
   else:outputs.append(out)
 report={'kind':'actual-ARM-anonymous-RAM-small-page-protection','outputs':outputs,'actual_MMU_fault_controls':controls,'arena_reserved_bytes':32*1024*1024,'runtime_sha256':digest_file(rt),'QNX':False,'file_backed':False,'device_maps':False,'execution_mapping':False,'fixed_owned_guard_remaps':True,'fixed_outside_arena':False,'source_sha256':{str(p.relative_to(ROOT)):digest_file(p) for p in [ROOT/'emulation/compat/runtime.c',ROOT/'emulation/compat/memory_maps.c',Path(__file__)]}};atomic_json(ex.t.root/'anonymous-map-qualification.json',report);return report
if __name__=='__main__':print(json.dumps(qualify(),indent=2))
