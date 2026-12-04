#!/usr/bin/env python3
"""Private inert link experiment using an already retained QNX runtime object.

No SDK acquisition, target execution, deployment or redistribution. Restores
only stripped ELF section descriptions for BFD; no substitute libc functions.
"""
import json
from pathlib import Path
import shutil
from syncscan.qnx_toolchain import Toolchain, compiled_status
from syncscan.elf_dynamic import linker_section_view, dynamic_view, observed_symbols
from syncscan.compatibility_analysis import inspect_symbols
from syncscan.reference_packages import inspect_elf
from syncscan.integrity import atomic_json
from syncscan.packages import digest_file
from syncscan.package import ROOT

IFS_SHA = '0c84baebdd57a3f39429c3285c38a2e297fb20fec01852a328c0548f68e677c9'
LIBC_SHA = 'cbed630ef214f5b9e5bae857e1f2ffd0d0cb353d174e9e8895f5c761fde273ae'


def qualify():
    status = compiled_status()
    if not status['available']: raise ValueError('Verified community compiler is required')
    t = Toolchain(); folder = t.root / 'build/runtime-link'; folder.mkdir(exist_ok=True)
    source = ROOT / 'apps/syncscan/qnx/link_probe.c'
    retained = Path.home() / 'Library/Caches/SyncScanEngineering/ifs-tools'
    catalog_path = retained / 'nested-analysis.json'
    if catalog_path.is_symlink() or catalog_path.stat().st_size > 2*1024**2:
        raise ValueError('Runtime provenance catalog rejected')
    image = json.loads(catalog_path.read_text())['images']['outer/QNX-IFS']
    if image['source_sha256'] != IFS_SHA or image['checksum']['valid'] is not True:
        raise ValueError('Updater identity/checksum changed')
    row = next(r for r in image['entries'] if r['path'] == 'proc/boot/libc.so.3')
    if row['sha256'] != LIBC_SHA or row['elf'] != '21.elf': raise ValueError('Runtime association changed')
    original = retained / 'build/images' / ('objects-' + IFS_SHA[:16]) / row['elf']
    if original.is_symlink() or digest_file(original) != LIBC_SHA:
        raise ValueError('Retained runtime integrity failed')
    runtime = original.read_bytes(); observed = observed_symbols(dynamic_view(runtime))
    if not {'write', '_exit'} <= set(observed['exports']): raise ValueError('Required real runtime exports unavailable')
    view = folder / 'libc-link-view.so.3'; view.write_bytes(linker_section_view(runtime)); view.chmod(0o600)
    probe = folder / 'probe.c'; shutil.copyfile(source, probe)
    executable = folder / 'syncscan-link-probe'
    flags = ['-std=c99', '-O2', '-Wall', '-Wextra', '-Werror', '-ffreestanding',
             '-fno-stack-protector', '-nostdlib', '-Wl,-e,syncscan_link_entry', '-Wl,--no-undefined']
    t.command([status['path'], *flags, probe, '-L' + str(folder), '-Wl,--no-as-needed',
               '-l:libc-link-view.so.3', '-Wl,-Map,' + str(folder/'link.map'), '-o', executable],
              folder, 'native-runtime-link', seconds=30)
    executable.chmod(0o600)  # Never make a research target accidentally runnable.
    abi = inspect_elf(executable); symbols = inspect_symbols(executable)
    if (abi['elf_type'], abi['bits'], abi['architecture'], abi['endianness'], abi['arm_eabi_version'], abi['interpreter'], abi['needed']) != (2,32,'ARM','little',5,'/usr/lib/ldqnx.so.2',['libc.so.3']):
        raise ValueError('Native executable structure mismatch')
    if set(symbols['imports']) != {'write','_exit'}: raise ValueError('Unexpected native runtime imports')
    # A symbol not present in the real library must fail. No ignore-unresolved
    # flags, fake implementations, stubs or guessed functions are permitted.
    bad = folder/'undefined.c'; bad.write_text('extern void syncscan_not_a_real_runtime_export(void);\nvoid syncscan_link_entry(void){syncscan_not_a_real_runtime_export();}\n')
    t.command([status['path'], *flags, bad, '-L' + str(folder), '-l:libc-link-view.so.3',
               '-o', folder/'must-not-link'], folder, 'native-runtime-negative-link', seconds=30, expected=1)
    if digest_file(original) != LIBC_SHA: raise ValueError('Original runtime changed')
    report = {'kind':'inert-QNX-runtime-link-qualification','compiler_sha256':status['sha256'],
              'target':status['target'],'source_sha256':{str(source.relative_to(ROOT)):digest_file(source),
              'tools/qualify_qnx_link.py':digest_file(ROOT/'tools/qualify_qnx_link.py'),
              'tools/syncscan/elf_dynamic.py':digest_file(ROOT/'tools/syncscan/elf_dynamic.py')},
              'runtime_provenance':{'updater_ifs_sha256':IFS_SHA,'original_libc_sha256':LIBC_SHA,
                                    'original_unchanged':True,'source':'already retained23188 updater; static analysis only'},
              'linker_view':{'derived_private_only':True,'generated_functions':False,'code_and_data_preserved':True,'ELF_section_bookkeeping_changed':True,'sha256':digest_file(view),'exported_names_observed':len(observed['exports'])},
              'executable':{'sha256':digest_file(executable),'bytes':executable.stat().st_size,'structure':abi,'imports':symbols['imports'],'undefined_symbol_negative_control_passed':True},
              'stages':{'native_executable_link':'demonstrated; custom entry/no normal CRT initialization',
                        'runtime_api_link':'demonstrated against actual retained libc exports, not stub functions',
                        'standard_console_startup':'blocked: authorized matching CRT/runtime initialization',
                        'shared_engine':'blocked: matching hosted C headers/runtime',
                        'production_application':'blocked: hosted sysroot and target lifecycle',
                        'native_graphics':'blocked: Screen headers/runtime, touch and factory display priority'},
              'QNX_executed':False,'factory_executed':False,'deployable':False,'physical_qualified':False,
              'limitations':['Linking is static analysis, not execution authorization or proof','Nonstandard entry is not a replacement for crt1/libc initialization','No QNX SDK, TLS, errno, thread or C++ ABI qualification','Updater library is not presumed identical to normal radio runtime','No firmware library or generated target is included in deployment packages']}
    atomic_json(t.root/'runtime-link-qualification.json',report)
    return report


if __name__ == '__main__': print(json.dumps(qualify(),indent=2))
