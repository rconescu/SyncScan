#!/usr/bin/env python3
"""Inert updater runtime inventory, kept separate from normal-radio evidence."""
import json
from pathlib import Path
import re
import time
from syncscan.compatibility_analysis import inspect_symbols, dependency_graph
from syncscan.packages import digest_file
from syncscan.integrity import atomic_json
from qualify_qnx_link import IFS_SHA, LIBC_SHA


def analyze():
    root=Path.home()/'Library/Caches/SyncScanEngineering/ifs-tools'
    catalog=root/'nested-analysis.json'
    if catalog.is_symlink() or catalog.stat().st_size>2*1024**2:raise ValueError('Runtime catalog bound')
    image=json.loads(catalog.read_text())['images']['outer/QNX-IFS']
    if image['source_sha256']!=IFS_SHA or image['checksum']['valid'] is not True:raise ValueError('Expected verified updater image')
    objects={};limitations=[];started=time.monotonic();kernel_marker=False
    folder=root/'build/images'/('objects-'+IFS_SHA[:16])
    if len(image['entries'])>8192:raise ValueError('Runtime inventory entry bound')
    for row in image['entries']:
        if time.monotonic()-started>60:raise ValueError('Runtime inventory deadline')
        if not row.get('elf'):continue
        if not re.fullmatch(r'[0-9]+\.elf',row['elf']):raise ValueError('Unsafe retained object path')
        binary=folder/row['elf']
        if binary.is_symlink() or binary.stat().st_size>64*1024**2 or digest_file(binary)!=row['sha256']:raise ValueError('Retained runtime identity changed')
        if row['path']=='proc/boot/procnto-smp-instr':kernel_marker=b'6.5.0\0' in binary.read_bytes()
        try:objects['/'+row['path']]={'sha256':row['sha256'],**inspect_symbols(binary)}
        except ValueError as error:limitations.append({'sha256':row['sha256'],'reason':str(error)[:200]})
        if digest_file(binary)!=row['sha256']:raise ValueError('Runtime changed during inspection')
    libc=objects['/proc/boot/libc.so.3']
    if libc['sha256']!=LIBC_SHA:raise ValueError('Wrong C runtime')
    graph=dependency_graph(objects)
    private={'kind':'inert-updater-runtime-analysis','objects':objects,'dependencies':graph,'limitations':limitations,'executed':False}
    atomic_json(root/'updater-runtime-analysis.json',private)
    return {'kind':'inert-updater-runtime-summary','ifs_sha256':IFS_SHA,'libc_sha256':LIBC_SHA,
            'objects_inspected':len(objects),'inspection_limitations':limitations,
            'program_header_symbol_tables':sum(o.get('symbol_source','').startswith('PT_DYNAMIC') for o in objects.values()),
            'libc_symbols_observed':libc['symbols_observed'],'libc_exports_observed':len(libc['exports']),
            'libc_unused_stack_marker_excluded':libc.get('invalid_symbol_addresses',0),
            'kernel_version_marker':'6.5.0' if kernel_marker else None,'exact_kernel_build':None,'service_pack':None,
            'graphics_service_present':'/sbin/screen' in objects,'storage_driver_present':'/sbin/devb-sdmmc-omap5evm' in objects,
            'missing_dependency_names':graph['absent_from_inspected_namespace'],'ambiguous_dependency_names':graph['ambiguous_namespace_names'],
            'loader_note':'Legacy QNX documents runtime linker inside libc with ldqnx.so.2 alias; normal-radio alias/startup and execution remain unverified',
            'QNX_executed':False,'factory_executed':False,'normal_radio_runtime_qualified':False,'personal_apim_chipset':None,
            'scope':'Updater observations only; graph names do not prove service, symbol version or driver compatibility'}


if __name__=='__main__':print(json.dumps(analyze(),indent=2))
