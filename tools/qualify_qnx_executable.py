#!/usr/bin/env python3
"""Link full research executables with independent process/libc initialization.

No vendor CRT, runtime substitutes, target execution or deployment permission.
"""
import json,shutil
from pathlib import Path
from qualify_qnx_engine import qualify as engine_link
from syncscan.qnx_toolchain import Toolchain,compiled_status
from syncscan.elf_dynamic import dynamic_view,observed_symbols,observed_relocations
from syncscan.reference_packages import inspect_elf
from syncscan.packages import digest_file
from syncscan.package import ROOT
from syncscan.integrity import atomic_json

def qualify():
    engine=engine_link();t=Toolchain();cc=compiled_status()['path'];folder=t.root/'build/engine-link'
    flags=['-std=c99','-O2','-Wall','-Wextra','-Wpedantic','-Werror','-ffreestanding','-fno-stack-protector','-DSYNCSCAN_INERT_LINK_ANALYSIS=1','-DSYNCSCAN_QNX_STARTUP_RESEARCH=1','-nostdinc','-isystem',str(t.root/'prefix/lib/gcc'/t.target/'11.2.0/include'),'-I'+str(folder/'platforms/qnx/analysis-include'),'-I'+str(folder/'core/include')]
    sources=[ROOT/'platforms/qnx/startup.S',ROOT/'platforms/qnx/startup.c',ROOT/'apps/syncscan/qnx/console.c',ROOT/'apps/syncscan/qnx/main.c']
    for n,p in enumerate(sources):
        dest=folder/('native-'+p.name);shutil.copyfile(p,dest)
        t.command([cc,*flags,'-c',dest,'-o',folder/('native-'+str(n)+'.o')],folder,'QNX-process-compile-'+str(n),seconds=30)
    runtime=t.root/'build/runtime-link/libc-link-view.so.3';actual=set(observed_symbols(dynamic_view(runtime.read_bytes()))['exports'])
    records={}
    for name,index in [('console',2),('syncscan',3)]:
        objects=[folder/'native-0.o',folder/'native-1.o',folder/('native-'+str(index)+'.o')]
        if name=='syncscan':objects += [folder/(p.stem+'.o') for p in sorted((ROOT/'core/src').glob('*.c'))]+[folder/'virtual_vehicle.o',folder/'catalog.o']
        out=folder/('syncscan-qnx-'+name)
        t.command([cc,'-nostdlib','-Wl,-e,_start','-Wl,--no-undefined',*objects,runtime,'-Wl,-Map,'+str(out)+'.map','-o',out],folder,'QNX-process-link-'+name,seconds=30)
        out.chmod(0o600);symbols=observed_symbols(dynamic_view(out.read_bytes()));abi=inspect_elf(out)
        if not set(symbols['imports'])<=actual or not {'_init_libc','atexit','exit','write'}<=set(symbols['imports']):raise ValueError('Real startup/runtime closure not established')
        if abi['elf_type']!=2 or abi['architecture']!='ARM' or abi['interpreter']!='/usr/lib/ldqnx.so.2' or abi['needed']!=['libc.so.3']:raise ValueError('Unexpected native executable format')
        records[name]={'bytes':out.stat().st_size,'sha256':digest_file(out),'structure':abi,'imports':symbols['imports'],'relocations':observed_relocations(out.read_bytes()),'normal_entry':'_start','libc_initialization_linked':True,'constructor_destructor_arrays_linked':True,'executed':False,'runtime_qualified':False}
    report={'kind':'independent-startup-QNX-executable-link','executables':records,'source_sha256':{str(p.relative_to(ROOT)):digest_file(p) for p in sources+[ROOT/'tools/qualify_qnx_executable.py']},'engine_provenance':engine,'vendor_CRT_copied':False,'QNX_executed':False,'factory_SYNC_executed':False,'deployable':False,'physical_qualified':False,'limitations':['Independent startup is a compatibility hypothesis until actual runtime execution','Initial stack/finalizer/_init_libc ABI not proven on the Owner APIM','No QNX kernel/BSP or Ford off-device execution permission supplied','Console production entry has no native graphics or physical vehicle provider','No research executable is put on USB or installed on a radio']}
    atomic_json(t.root/'executable-link-qualification.json',report);return report
if __name__=='__main__':print(json.dumps(qualify(),indent=2))
