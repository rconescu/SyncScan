#!/usr/bin/env python3
"""Isolated API execution of the exact retained MIT libxml2 component only.
No original module constructors, libc, Ford process or arbitrary ELF authority.
"""
import json, shutil, sys
from pathlib import Path
from qualify_runtime_services import RuntimeExperiment
from syncscan.elf_dynamic import observed_relocations
from syncscan.integrity import atomic_json
from syncscan.package import ROOT
from syncscan.packages import digest_file

SHA='328297f7194f32c2d23d2b93c9a22651b5278ffefd89aeb544e3a6d8c4844c8e'

def prepare():
    ex=RuntimeExperiment()
    review=json.loads((ROOT/'data/libxml2-component-review.json').read_text())
    base=Path.home()/'Library/Caches/SyncScanEngineering/ifs-tools'
    image=json.loads((base/'nested-analysis.json').read_text())['images'][review['container']]
    entry=next(e for e in image['entries'] if e.get('sha256')==SHA)
    original=base/'build/images'/('objects-'+image['source_sha256'][:16])/entry['elf']
    if original.is_symlink() or digest_file(original)!=SHA:raise ValueError('Exact reviewed component changed')
    for filename,row in review['upstream_review'].items():
        source=Path.home()/'Library/Caches/SyncScanEngineering/libxml2-review'/filename
        if source.is_symlink() or digest_file(source)!=row['sha256']:raise ValueError('License/source review changed')
    binary=ex.folder/'reviewed-libxml2.elf';shutil.copyfile(original,binary);binary.chmod(0o600);ex.owned[binary]=SHA
    return ex,binary,original,review

def runtime(ex,enabled,parser=False,libc=False):
    rt=ex.folder/('libxml2-api-runtime.elf' if enabled else 'libxml2-before-runtime.elf')
    if enabled:shutil.copyfile(ROOT/'emulation/compat/xml_api.c',ex.folder/'xml_api.c')
    if libc:
        for name in ['xml_libc.c','environment.c','component_prng.c']:shutil.copyfile(ROOT/'emulation/compat'/name,ex.folder/name)
    ex.t.command([*ex.flags,'-static','-Wl,--build-id=none','-Wl,-T,runtime.ld','start.S','runtime.c','-DSS_COMPAT_SERVICES',*(['-DSS_COMPAT_LIBXML_API','-DSS_COMPAT_LARGE_LOADER'] if enabled else []),*(['-DSS_COMPAT_LIBXML_PARSER'] if parser else []),*(['-DSS_COMPAT_LIBXML_LIBC'] if libc else []),'-o',rt],ex.folder,'libxml2-runtime-'+str(enabled),seconds=30)
    return rt

def before():
    ex,binary,original,review=prepare()
    output=ex.execute(binary,runtime(ex,False),80,'libxml2-before')
    if 'SS_COMPAT_REJECT:' not in output:raise ValueError('Actual first component failure missing')
    report={'kind':'actual-retained-libxml2-first-refusal','component_sha256':SHA,'review':review,'output':output,'relocations':observed_relocations(binary.read_bytes()),'factory_HMI':False,'QNX':False}
    atomic_json(ex.t.root/'libxml2-before.json',report);return report

def parser_before():
    ex,binary,original,review=prepare();rt=runtime(ex,True,True);output=ex.execute(binary,rt,80,'libxml2-parser-before')
    if 'timeSS_COMPAT_REJECT:unsupported import called' not in output:raise ValueError('Actual next parser service failure absent')
    report={'kind':'actual-retained-libxml2-parser-first-service-failure','component_sha256':SHA,'output':output,'runtime_sha256':digest_file(rt),'source_sha256':digest_file(ROOT/'emulation/compat/xml_api.c')};atomic_json(ex.t.root/'libxml2-parser-before.json',report);return report

def after(parser=False):
    ex,binary,original,review=prepare();before=json.loads((ex.t.root/'libxml2-before.json').read_text())
    if before['component_sha256']!=SHA:raise ValueError('Original component pairing changed')
    rt=runtime(ex,True,parser,parser);outputs=[ex.execute(binary,rt,0,'libxml2-api-'+str(i)) for i in range(3)]
    if not all('SS_ACTUAL_RETAINED_LIBXML2_UTF8_MEMORY_APIS_PASS' in s for s in outputs):raise ValueError('Real component memory APIs not established')
    if digest_file(original)!=SHA:raise ValueError('Original component changed')
    report={'kind':'actual-retained-MIT-libxml2-ARM-memory-API-execution','component_sha256':SHA,'component_bytes':binary.stat().st_size,'review':review,'before':before,'outputs':outputs,'runtime_sha256':digest_file(rt),'module_constructors_executed':False,'original_libc_executed':False,'factory_HMI':False,'QNX':False,'source_sha256':{str(p.relative_to(ROOT)):digest_file(p) for p in [ROOT/'emulation/compat/runtime.c',ROOT/'emulation/compat/start.S',ROOT/'emulation/compat/xml_api.c',ROOT/'emulation/compat/xml_libc.c',ROOT/'emulation/compat/component_prng.c',ROOT/'emulation/compat/environment.c',ROOT/'data/libxml2-component-review.json',Path(__file__)]}}
    if parser:
        if not all('SS_ACTUAL_RETAINED_LIBXML2_MEMORY_PARSE_TREE_ENTITY_UTF8_CLEANUP_PASS' in s for s in outputs):raise ValueError('Actual parser execution absent')
        report['parser_before']=json.loads((ex.t.root/'libxml2-parser-before.json').read_text());report['actual_parser']=True
    atomic_json(ex.t.root/('libxml2-parser-qualification.json' if parser else 'libxml2-qualification.json'),report);return report

if __name__=='__main__':print(json.dumps(parser_before() if '--parser-before' in sys.argv else after('--parser' in sys.argv) if '--after' in sys.argv else before(),indent=2))
