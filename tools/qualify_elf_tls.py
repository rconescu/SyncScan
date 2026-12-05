#!/usr/bin/env python3
"""Existing Apple Clang emits real ARM PT_TLS; community GNU ld links it.
No downloaded compiler, SDK, GNU emutls helper or proprietary startup code.
"""
import json, shutil, struct, sys
from pathlib import Path
from qualify_mutexes import prepare as base_prepare
from syncscan.package import ROOT
from syncscan.packages import digest_file
from syncscan.integrity import atomic_json

def prepare():
    ex,_=base_prepare();src=ROOT/'emulation/compat/elf_tls_probe.c'
    shutil.copyfile(src,ex.folder/src.name)
    return ex,src

def runtime(ex,enabled):
    rt=ex.folder/('elf-tls-runtime.elf' if enabled else 'elf-tls-before-runtime.elf')
    if enabled:shutil.copyfile(ROOT/'emulation/compat/elf_tls.c',ex.folder/'elf_tls.c')
    ex.t.command([*ex.flags,'-static','-Wl,--build-id=none','-Wl,-T,runtime.ld','start.S','runtime.c','threads.S','-DSS_COMPAT_SERVICES','-DSS_COMPAT_THREADS',*(['-DSS_COMPAT_ELF_TLS'] if enabled else []),'-o',rt],ex.folder,'elf-tls-runtime-'+str(enabled),seconds=30)
    return rt

def before():
    ex,src=prepare();obj=ex.folder/'native-elf-tls.o'
    clang=Path('/Library/Developer/CommandLineTools/usr/bin/clang')
    version=ex.t.command([clang,'--version'],ex.folder,'elf-tls-clang-version',seconds=10)
    ex.t.command([clang,'-target','armv7-none-eabi','-march=armv7-a','-mfpu=neon','-mfloat-abi=softfp','-marm','-mtp=cp15','-fno-emulated-tls','-ftls-model=local-exec','-O2','-ffreestanding','-fno-stack-protector','-c',ex.folder/src.name,'-o',obj],ex.folder,'elf-tls-clang-native-build',seconds=30)
    imports=ex.t.command([ex.prefix/'bin'/(ex.t.target+'-nm'),'-u',obj],ex.folder,'elf-tls-object-imports',seconds=10)
    if '__emutls' in imports:raise ValueError('Native TLS caller unexpectedly uses emulation helper')
    dummy=ex.folder/'elf-tls-link-empty.c';dummy.write_text('int ss_owned_native_tls_object;\n')
    p=ex.program(dummy,'elf-tls-client',[obj]);raw=p.read_bytes();phoff=struct.unpack_from('<I',raw,28)[0];num=struct.unpack_from('<H',raw,44)[0]
    tls=[struct.unpack_from('<8I',raw,phoff+i*32) for i in range(num) if struct.unpack_from('<I',raw,phoff+i*32)[0]==7]
    if len(tls)!=1 or tls[0][4]<=0 or tls[0][5]<=tls[0][4] or tls[0][7]!=32:raise ValueError('Actual initialized/zero/aligned PT_TLS missing')
    output=ex.execute(p,runtime(ex,False),80,'elf-tls-before')
    if 'SS_COMPAT_REJECT:ELF headers' not in output:raise ValueError('Actual ELF TLS header-count failure absent')
    record={'kind':'actual-native-ELF-TLS-initialization-failure','program_sha256':digest_file(p),'source_sha256':digest_file(src),'clang_version':version,'clang_sha256':digest_file(clang.resolve()),'undefined_object_symbols':imports,'PT_TLS':list(tls[0]),'output':output,'QNX':False}
    atomic_json(ex.t.root/'elf-tls-before.json',record);return record

def after():
    ex,src=prepare();record=json.loads((ex.t.root/'elf-tls-before.json').read_text());p=ex.folder/'elf-tls-client.elf'
    if digest_file(p)!=record['program_sha256'] or digest_file(src)!=record['source_sha256']:raise ValueError('Frozen native ELF TLS caller changed')
    # Isolate the next concrete failure after accepting PT_TLS's extra header.
    # Change exactly the main-context preparation in an owned private copy;
    # never weaken executable identity or modify the frozen caller.
    runtime_source=ex.folder/'runtime.c';original=runtime_source.read_text()
    needle='if(ss_elf_tls_prepare(0))fail("main ELF TLS allocation");ss_elf_tls_activate(0);'
    if original.count(needle)!=1:raise ValueError('TLS initialization fault control changed')
    runtime_source.write_text(original.replace(needle,'/* Intentional missing-init negative control. */'))
    try:
        missing=runtime(ex,True)
        ex.owned[p]=digest_file(p)
        missing_output=ex.execute(p,missing,91,'elf-tls-after-headers-before-initialization')
        if 'SS_COMPAT_EXCEPTION' not in missing_output:raise ValueError('Actual missing native TP failure absent')
    finally:runtime_source.write_text(original)
    rt=runtime(ex,True);ex.owned[p]=digest_file(p);outputs=[ex.execute(p,rt,0,'elf-tls-after-'+str(i)) for i in range(3)]
    if not all('SS_ARM_COMPILER_NATIVE_ELF_TLS_INITIALIZED_ZERO_ALIGNED_CONSTRUCTOR_THREADS_REUSE_PASS' in s for s in outputs):raise ValueError('Actual compiler TLS execution failed')
    raw=p.read_bytes();phoff=struct.unpack_from('<I',raw,28)[0];num=struct.unpack_from('<H',raw,44)[0]
    tls_at=next(phoff+i*32 for i in range(num) if struct.unpack_from('<I',raw,phoff+i*32)[0]==7)
    controls={}
    for name,word,value in [('zero-align',7,0),('nonpower-align',7,3),('over-align',7,8192),('oversized',5,65537),('file-over-memory',5,1),('invalid-file-offset',1,len(raw)+8)]:
        bad=bytearray(raw);struct.pack_into('<I',bad,tls_at+word*4,value)
        candidate=ex.folder/('elf-tls-'+name+'.elf');candidate.write_bytes(bad);ex.owned[candidate]=digest_file(candidate)
        output=ex.execute(candidate,rt,80,'elf-tls-refuse-'+name)
        if 'SS_COMPAT_REJECT:ELF TLS' not in output:raise ValueError('Malformed TLS template did not refuse: '+name)
        controls[name]={'program_sha256':digest_file(candidate),'output':output}
    report={'kind':'actual-ARM-compiler-native-ELF-TLS-execution','same_original_failing_caller':True,'before':record,'after_headers_missing_TP':missing_output,'outputs':outputs,'negative_controls':controls,'program_sha256':digest_file(p),'runtime_sha256':digest_file(rt),'native_thread_pointer':True,'GNU_emutls':False,'local_exec_main_image_only':True,'QNX':False,'Qt':False,'source_sha256':{str(p.relative_to(ROOT)):digest_file(p) for p in [src,ROOT/'emulation/compat/elf_tls.c',ROOT/'emulation/compat/threads.c',ROOT/'emulation/compat/runtime.c',Path(__file__)]}}
    atomic_json(ex.t.root/'elf-tls-qualification.json',report);return report

if __name__=='__main__':print(json.dumps(after() if '--after' in sys.argv else before(),indent=2))
