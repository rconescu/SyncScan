#!/usr/bin/env python3
"""Demonstrate the real GNU QNX compiler without a fabricated SDK/runtime."""
import json,shutil,re
from pathlib import Path
from syncscan.qnx_toolchain import Toolchain
from syncscan.integrity import atomic_json
from syncscan.package import ROOT
from syncscan.packages import digest_file
from syncscan.compatibility_analysis import inspect_symbols

def qualify():
    t=Toolchain();r=t.root;folder=r/'build/abi-probe';folder.mkdir(exist_ok=True)
    cc=r/'prefix/bin'/(t.target+'-gcc');cpp=r/'prefix/bin'/(t.target+'-g++')
    if not cc.is_file():raise ValueError('Source-built compiler is not installed yet')
    source=folder/'probe.c';shutil.copyfile(ROOT/'tools/native/qnx-abi-probe.c',source)
    target=t.command([cc,'-dumpmachine'],folder,'probe-target',seconds=15).strip()
    if target!=t.target:raise ValueError('QNX compiler identity mismatch')
    macros=t.command([cc,'-dM','-E',source],folder,'probe-macros',seconds=15)
    if '#define __QNXNTO__ 1' not in macros or '#define __linux__' in macros:raise ValueError('Wrong compiler predefines')
    specs=t.command([cc,'-dumpspecs'],folder,'probe-link-specs',seconds=15)
    if '/usr/lib/ldqnx.so.2' not in specs:raise ValueError('Expected QNX dynamic loader not declared')
    obj=folder/'probe.o';shared=folder/'probe.so'
    t.command([cc,'-std=c99','-O2','-ffreestanding','-fPIC','-c',source,'-o',obj],folder,'probe-C',seconds=30)
    t.command([cc,'-nostdlib','-shared',obj,'-Wl,-soname,syncscan-abi-probe.so','-o',shared],folder,'probe-link',seconds=30)
    cxx=folder/'probe.cc';cxx.write_text('template<class T> T twice(T v){return v+v;}\nextern "C" unsigned syncscan_cxx_probe(unsigned v){return twice(v);}\n')
    t.command([cpp,'-ffreestanding','-fPIC','-c',cxx,'-o',folder/'probe-cxx.o'],folder,'probe-CXX',seconds=30)
    objects={p.name:inspect_symbols(p) for p in (obj,shared,folder/'probe-cxx.o')}
    for value in objects.values():
        abi=value['abi']
        if abi['bits']!=32 or abi['architecture']!='ARM' or abi['endianness']!='little' or abi['arm_eabi_version']!=5:raise ValueError('Generated QNX object ABI mismatch')
    # Compile the unmodified production platform descriptor using only compiler-
    # provided ISO headers. This is explicitly a partial object, not the full app.
    headers=folder/'include';shutil.copytree(ROOT/'core/include',headers,dirs_exist_ok=True)
    production=folder/'platform.c';shutil.copyfile(ROOT/'platforms/qnx/platform.c',production)
    # The compiler-only QNX build intentionally lacks target stdint.h. GCC's
    # own ISO integer header uses compiler built-in types; reuse that exact GPL
    # Runtime-Library-Exception header locally, never a Linux or invented SDK.
    iso=folder/'compiler-iso-headers';iso.mkdir(exist_ok=True)
    integer_header=r/'sources'/t.spec['sources'][1]['prefix']/'gcc/ginclude/stdint-gcc.h'
    shutil.copyfile(integer_header,iso/'stdint.h')
    try:
        t.command([cc,'-std=c99','-ffreestanding','-I',headers,'-isystem',iso,'-c',production,'-o',folder/'syncscan-qnx-platform.o'],folder,'probe-production-platform',seconds=30)
        partial={'compiled':True,'source_sha256':digest_file(production),'object':inspect_symbols(folder/'syncscan-qnx-platform.o')}
    except ValueError as error:partial={'compiled':False,'error':str(error)[-1500:]}
    comparison={'performed':False,'full_ABI_qualified':False,'samples':[]}
    reference=Path.home()/'Library/Application Support/SyncScan Manager/package-cache/inspection/ford-reference-e80fdbd52eb1/analysis'
    catalog=reference/'elf-analysis.json'
    if catalog.is_file() and not catalog.is_symlink() and catalog.stat().st_size<16*1024**2:
        rows=json.loads(catalog.read_text())['elfs']
        selected=[rows[0],next(row for row in rows if row.get('interpreter'))]
        keys=('architecture','bits','endianness','osabi','abi_version','arm_eabi_version')
        for row in selected:
            retained=row['retained_path']
            if not re.fullmatch(r'elf/[a-f0-9]{64}\.elf',retained):raise ValueError('Unexpected reference association')
            binary=reference/retained
            if binary.is_symlink() or digest_file(binary)!=row['sha256']:raise ValueError('Ford reference identity changed')
            observed=inspect_symbols(binary);generated=objects['probe.so']
            comparison['samples'].append({'reference_sha256':row['sha256'],
                'shared_header_fields_equal':all(observed['abi'][k]==generated['abi'][k] for k in keys),
                'header_fields':{k:observed['abi'][k] for k in keys},
                'reference_flags':observed['abi']['flags'],'generated_flags':generated['abi']['flags'],
                'reference_loader':observed['abi']['interpreter'],'ARM_attributes':observed['arm_attributes']})
        comparison.update(performed=True,scope='Two hash-verified representative Ford objects; headers/attributes only. Flags differ; full calling, symbol and runtime compatibility is not qualified.')
    report={'kind':'source-built-GNU-QNX-compiler-qualification','target':target,'host':'Apple Silicon macOS','compiler_sha256':digest_file(cc),
            'objects':objects,'Ford_comparison':comparison,'production_platform_descriptor':partial,'QNX_loader_declared':'/usr/lib/ldqnx.so.2','licensed_sysroot_supplied':False,'compiler_ISO_header_sha256':digest_file(integer_header),
            'full_SyncScan_linked':False,'QNX_executed':False,'factory_executed':False,'hardware_qualified':False,
            'source_sha256':{'probe':digest_file(source),'driver':digest_file(ROOT/'tools/qualify_qnx_compiler.py')}}
    atomic_json(r/'compiler-qualification.json',report)
    return report
if __name__=='__main__':
    r=qualify();print(json.dumps(r,indent=2))
