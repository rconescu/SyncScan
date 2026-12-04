#!/usr/bin/env python3
"""Link the real shared engine without adopting an unverified community SDK.

Independent ISO C declarations plus GNU-provided types are enough for the engine's
small C library boundary. This is inert analysis, not ordinary executable startup,
a sysroot, a callable-ABI claim, target execution or deployment authorization.
"""
import json
from pathlib import Path
import shutil

from qualify_qnx_link import qualify as qualify_runtime
from generate_catalog import generate
from syncscan.qnx_toolchain import Toolchain, compiled_status
from syncscan.elf_dynamic import dynamic_view, observed_symbols, observed_relocations
from syncscan.reference_packages import inspect_elf
from syncscan.integrity import atomic_json
from syncscan.packages import digest_file
from syncscan.package import ROOT


def qualify():
    runtime_report = qualify_runtime()  # Revalidates the actual retained runtime.
    compiler = compiled_status()
    toolchain = Toolchain()
    folder = toolchain.root / 'build/engine-link'
    folder.mkdir(exist_ok=True)
    paths = sorted((ROOT / 'core/src').glob('*.c'))
    paths += sorted((ROOT / 'core/include').rglob('*.h'))
    paths += sorted((ROOT / 'platforms/qnx/analysis-include').glob('*.h'))
    paths += [ROOT / 'platforms/simulation/virtual_vehicle.c', ROOT / 'platforms/simulation/virtual_vehicle.h']
    for source in paths:
        destination = folder / source.relative_to(ROOT)
        destination.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(source, destination)
    catalog = generate(folder / 'catalog.c')
    # Compiler-only builds omit installed stdint.h; reuse GCC's own RLE header.
    integer_header = toolchain.root / 'sources' / toolchain.spec['sources'][1]['prefix'] / 'gcc/ginclude/stdint-gcc.h'
    shutil.copyfile(integer_header, folder / 'platforms/qnx/analysis-include/stdint-gcc.h')
    flags = ['-std=c99', '-O2', '-Wall', '-Wextra', '-Wpedantic', '-Werror', '-fPIC',
             '-ffreestanding', '-fno-stack-protector', '-DSYNCSCAN_INERT_LINK_ANALYSIS=1',
             '-nostdinc', '-isystem', str(toolchain.root / 'prefix/lib/gcc' / compiler['target'] / '11.2.0/include'),
             '-I' + str(folder / 'platforms/qnx/analysis-include'),
             '-I' + str(folder / 'core/include'), '-I' + str(folder / 'platforms/simulation')]
    objects = []
    for source in [*(folder / 'core/src').glob('*.c'), folder / 'platforms/simulation/virtual_vehicle.c', catalog]:
        output = folder / (source.stem + '.o')
        toolchain.command([compiler['path'], *flags, '-c', source, '-o', output], folder,
                          'engine-compile-' + source.stem, seconds=30)
        objects.append(output)
    runtime = toolchain.root / 'build/runtime-link/libc-link-view.so.3'
    output = folder / 'libsyncscan-analysis.so'
    toolchain.command([compiler['path'], '-shared', '-nostdlib', '-Wl,--no-undefined',
                       '-Wl,-soname,libsyncscan-analysis.so', *objects, runtime,
                       '-Wl,-Map,' + str(folder / 'engine.map'), '-o', output], folder,
                      'engine-runtime-link', seconds=30)
    output.chmod(0o600)
    abi = inspect_elf(output)
    symbols = observed_symbols(dynamic_view(output.read_bytes()))
    exports = observed_symbols(dynamic_view(runtime.read_bytes()))['exports']
    if abi['elf_type'] != 3 or abi['architecture'] != 'ARM' or abi['arm_eabi_version'] != 5 or abi['needed'] != ['libc.so.3']:
        raise ValueError('Unexpected engine target/dependencies')
    if not set(symbols['imports']) <= set(exports):
        raise ValueError('Engine imports are not supplied by retained runtime')
    if not {'ss_app_create', 'ss_app_destroy', 'ss_motion_check', 'ss_storage_preflight',
            'ss_runtime_boot', 'ss_security_class_check'} <= set(symbols['exports']):
        raise ValueError('Production engine surface missing')
    # The declarations deliberately cannot be used as a production SDK.
    denied = folder / 'production-headers-must-fail.c'
    denied.write_text('#include <stdio.h>\nint main(void){return 0;}\n')
    toolchain.command([compiler['path'], '-I' + str(folder / 'platforms/qnx/analysis-include'),
                       '-fsyntax-only', denied], folder, 'engine-header-deployment-denial', seconds=30, expected=1)
    provenance = paths + [ROOT/'tools/qualify_qnx_engine.py',ROOT/'tools/qualify_qnx_link.py',
                          ROOT/'tools/generate_catalog.py', ROOT/'data/application.json',ROOT/'data/knowledge.json']
    report = {'kind':'inert-QNX-production-engine-link', 'compiler_sha256': compiler['sha256'],
              'source_sha256': {str(p.relative_to(ROOT)): digest_file(p) for p in provenance},
              'runtime_provenance': runtime_report['runtime_provenance'],
              'engine': {'bytes':output.stat().st_size, 'sha256':digest_file(output), 'structure':abi,
                         'dynamic_relocations':observed_relocations(output.read_bytes()),
                         'source_units':len(objects), 'exports':symbols['exports'], 'imports':symbols['imports'],
                         'all_imports_observed_in_retained_libc':True},
              'compiler_integer_header_sha256':digest_file(integer_header),
              'SDK_copied':False, 'headers':'Independent ISO C99 declarations; GNU compiler supplies target types/varargs',
              'standard_startup_linked':False, 'QNX_executed':False, 'deployable':False,
              'physical_qualified':False, 'deployment_header_denial_passed':True,
              'limitations':['Shared library needs no process CRT; ordinary executable startup is still unavailable',
                             'No QNX SDK or community runtime acquired, installed or executed',
                             'Symbol resolution does not qualify runtime behavior, calling signatures or float ABI',
                             'Production simulator implementation is compiled unchanged; no physical provider is qualified',
                             'No SDL/Screen or POSIX filesystem ABI is supplied by the ISO C subset']}
    atomic_json(toolchain.root / 'engine-link-qualification.json', report)
    return report


if __name__ == '__main__':
    print(json.dumps(qualify(), indent=2))
