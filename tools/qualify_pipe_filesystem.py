#!/usr/bin/env python3
"""Actual shared descriptor ownership on fresh owned virtual media only."""
import json,shutil,tempfile
from pathlib import Path
from qualify_compat_fs import experiment,execute_media
from build_compat_fs import build
from syncscan.integrity import atomic_json
from syncscan.package import ROOT
from syncscan.packages import digest_file

def qualify():
    ex,_=experiment();src=ROOT/'emulation/compat/pipe_fs_probe.c'
    for p in [src,ROOT/'emulation/compat/pipes_api.h']:shutil.copyfile(p,ex.folder/p.name)
    program=ex.program(ex.folder/src.name,'pipe-filesystem-client',[ex.folder/'libsyncscan-compat-fs.so.1'])
    runtime=build(ex,pipes=True)
    shutil.copyfile(ROOT/'emulation/compat/fs_format_probe.c',ex.folder/'fs_format_probe.c')
    formatter=ex.program(ex.folder/'fs_format_probe.c','pipe-filesystem-formatter',[ex.folder/'libsyncscan-compat-fs.so.1'])
    format_runtime=build(ex,formatter=True)
    folder=Path(tempfile.mkdtemp(prefix='pipe-fs-',dir=ex.t.root/'build'));disk=folder/'owned-state.raw'
    with disk.open('xb') as f:f.truncate(64*1024**2)
    records={'format':execute_media(ex,formatter,format_runtime,disk,'pipe-fs-format')}
    for i in range(2):
        row=execute_media(ex,program,runtime,disk,'pipe-fs-cold-boot-'+str(i))
        if 'SS_ARM_PIPE_FILESYSTEM_DISTINCT_FDS_REUSE_REAL_STORAGE_COLD_BOOT_PASS' not in row['output']:raise ValueError('Actual descriptor ownership/persistence absent')
        records['cold_boot_'+str(i)]=row
    report={'kind':'actual-ARM-FIFO-littlefs-descriptor-integration','records':records,'program_sha256':digest_file(program),'runtime_sha256':digest_file(runtime),'owned_sparse_disk_bytes':disk.stat().st_size,'disk_sha256':digest_file(disk),'QNX':False,'physical_media_modified':False,'source_sha256':{str(p.relative_to(ROOT)):digest_file(p) for p in [src,ROOT/'emulation/compat/pipes.c',ROOT/'emulation/compat/filesystem.c',ROOT/'tools/build_compat_fs.py',Path(__file__)]}}
    atomic_json(ex.t.root/'pipe-filesystem-qualification.json',report);return report

if __name__=='__main__':print(json.dumps(qualify(),indent=2))
