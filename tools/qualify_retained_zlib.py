#!/usr/bin/env python3
"""Exact reviewed open-source zlib API execution; never a Ford/QNX boot claim."""
import json,shutil,re,hashlib,zlib
from pathlib import Path
from qualify_runtime_services import RuntimeExperiment
from syncscan.package import ROOT
from syncscan.integrity import atomic_json
from syncscan.packages import digest_file
from syncscan.boot_trace import summarize

def qualify():
    ex=RuntimeExperiment();review=json.loads((ROOT/'data/compatibility-component-review.json').read_text())
    catalog_root=Path.home()/'Library/Caches/SyncScanEngineering/ifs-tools'
    image=json.loads((catalog_root/'nested-analysis.json').read_text())['images'][review['container']]
    row=next(x for x in image['entries'] if x['path']==review['path'])
    source=catalog_root/'build/images'/('objects-'+image['source_sha256'][:16])/row['elf']
    if source.is_symlink() or digest_file(source)!=review['sha256'] or row['sha256']!=review['sha256']:
        raise ValueError('Reviewed open-source component identity mismatch')
    binary=ex.folder/'reviewed-zlib.elf';shutil.copyfile(source,binary);binary.chmod(0o600)
    # This narrow exception is the reviewed component, not a general ELF runner.
    ex.owned[binary]=review['sha256']
    runtime=ex.folder/'zlib-api-runtime.elf'
    ex.t.command([*ex.flags,'-static','-Wl,--build-id=none','-Wl,-T,runtime.ld',
                  'start.S','runtime.c','-DSS_COMPAT_SERVICES','-DSS_COMPAT_ZLIB_API','-o',runtime],
                 ex.folder,'zlib-api-runtime-build',seconds=30)
    output=ex.execute(binary,runtime,0,'retained-zlib-api')
    if 'SS_ZLIB_ACTUAL_ROUNDTRIP_CHECKSUM_AND_OOM_PASS' not in output:
        raise ValueError('Actual component API acceptance absent')
    compressed=bytes.fromhex(re.search(r'SS_ZLIB_COMPRESSED_HEX:([0-9a-f]+)',output)[1])
    expected=bytes((i*i+17*i)&255 for i in range(4096))
    if zlib.decompress(compressed)!=expected:raise ValueError('Host interoperability verification failed')
    if digest_file(source)!=review['sha256']:raise ValueError('Retained original changed')
    report={'kind':'actual-retained-open-source-ARM-component-API-execution','component_sha256':review['sha256'],
            'component':'zlib1.2.3, retained Ford distribution; not Ford HMI',
            'original_unchanged':True,'real_compression_and_decompression':True,
            'real_checksum_failure_and_OOM_observed':True,'host_interoperability':True,
            'compressed_bytes':len(compressed),'owned_input_sha256':hashlib.sha256(expected).hexdigest(),
            'trace':summarize(output.encode()),'module_constructors_executed':False,
            'QNX_booted':False,'proprietary_libc_executed':False,'factory_HMI_executed':False,
            'emulator_sha256':digest_file(ex.qemu),'runtime_sha256':digest_file(runtime),
            'source_sha256':{str(p.relative_to(ROOT)):digest_file(p) for p in
                             [*sorted((ROOT/'emulation/compat').glob('*')),Path(__file__),ROOT/'tools/qualify_runtime_services.py',ROOT/'data/compatibility-component-review.json'] if p.is_file()}}
    atomic_json(ex.t.root/'retained-zlib-qualification.json',report);return report
if __name__=='__main__':print(json.dumps(qualify(),indent=2))
