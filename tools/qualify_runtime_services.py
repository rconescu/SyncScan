#!/usr/bin/env python3
"""Actual owned ARM/QNX executable tests for independently implemented services.
Original Screen/libc are used by the linker only, never mapped into the guest.
No path supplied by a USB result or external document is executable authority.
"""
import json
import shutil
from pathlib import Path
from syncscan.qnx_toolchain import Toolchain, compiled_status
from syncscan.package import ROOT
from syncscan.packages import digest_file
from syncscan.elf_dynamic import linker_section_view, dynamic_view, observed_symbols
from syncscan.integrity import atomic_json
from syncscan.boot_trace import summarize


class RuntimeExperiment:
    def __init__(self):
        self.t = Toolchain(Path.home()/'Library/Caches/SyncScanEngineering/omap5-lab')
        self.t.spec['resource_limits']['maximum_output_bytes'] = 65536
        self.folder = self.t.root/'build/services'
        self.folder.mkdir(exist_ok=True)
        self.cc = compiled_status()['path']; self.prefix = Path(self.cc).parents[1]
        self.link_folder = self.prefix.parent/'build/runtime-link'
        allow = ' '.join('(subpath '+json.dumps(str(p))+')' for p in (self.prefix,self.link_folder))
        self.t.profile.write_text(self.t.profile.read_text().replace('(allow file-read* ', '(allow file-read* '+allow+' ',1))
        for name in ('runtime.c','start.S','runtime.ld','services.c','services.h','pthread_keys.c','cxx.c','dl.c','screen_probe.c','screen_window_probe.c'):
            shutil.copyfile(ROOT/'emulation/compat'/name,self.folder/name)
        shutil.copyfile(ROOT/'core/include/syncscan/safety.h',self.folder/'safety.h')
        includes=self.folder/'include';shutil.copytree(ROOT/'platforms/qnx/analysis-include',includes,dirs_exist_ok=True)
        shutil.copyfile(self.prefix.parent/'build/engine-link/platforms/qnx/analysis-include/stdint-gcc.h',includes/'stdint-gcc.h')
        self.flags = [self.cc,'-nostdinc','-isystem',self.prefix/'lib/gcc'/self.t.target/'11.2.0/include',
                      '-I',self.folder,'-I',includes,
                      '-march=armv7-a','-mfpu=neon','-mfloat-abi=softfp','-marm','-O2','-std=c99',
                      '-ffreestanding','-fno-builtin','-fno-stack-protector','-nostdlib']
        self.qemu = self.t.root/'build/qemu/qemu-system-arm'
        stamp = json.loads((self.t.root/'component-build.json').read_text())
        if digest_file(self.qemu)!=stamp['binary_sha256'] or any(digest_file(ROOT/p)!=h for p,h in stamp['inputs'].items()):
            raise ValueError('Emulator is stale; qualify hardware first')
        self.owned = {}

    def screen_link_view(self):
        root=Path.home()/'Library/Caches/SyncScanEngineering/ifs-tools'
        images=json.loads((root/'nested-analysis.json').read_text())['images']
        image=images['ifs/quickapps-ifs']
        row=next(x for x in image['entries'] if x.get('inspection',{}).get('soname')=='libscreen.so.1')
        src=root/'build/images'/('objects-'+image['source_sha256'][:16])/row['elf']
        if src.is_symlink() or digest_file(src)!=row['sha256']:raise ValueError('Retained Screen identity changed')
        view=self.link_folder/'libscreen-link-view.so.1'
        view.write_bytes(linker_section_view(src.read_bytes()));view.chmod(0o600)
        return view

    def program(self,source,name,extra_libraries=()):
        for src,name_ in [(ROOT/'platforms/qnx/startup.S','process.S'),(ROOT/'platforms/qnx/startup.c','process.c')]:
            shutil.copyfile(src,self.folder/name_)
        program=self.folder/(name+'.elf')
        self.t.command([*self.flags,'-DSYNCSCAN_INERT_LINK_ANALYSIS=1','-DSYNCSCAN_QNX_STARTUP_RESEARCH=1',
                        self.folder/'process.S',self.folder/'process.c',source,
                        *extra_libraries,self.screen_link_view(),self.link_folder/'libc-link-view.so.3',
                        '-Wl,-e,_start','-Wl,--no-undefined','-o',program],self.folder,'service-link-'+name,seconds=30)
        program.chmod(0o600);self.owned[program]=digest_file(program)
        return program

    def runtime(self,enabled):
        out=self.folder/('with-services.elf' if enabled else 'without-services.elf')
        self.t.command([*self.flags,'-static','-Wl,--build-id=none','-Wl,-T,runtime.ld',
                        'start.S','runtime.c',*(['-DSS_COMPAT_SERVICES'] if enabled else []),'-o',out],
                       self.folder,'service-runtime-'+str(enabled),seconds=30)
        return out

    def execute(self,program,runtime,expected,label):
        if self.owned.get(program)!=digest_file(program):raise ValueError('Only unchanged own compiled programs execute')
        args=[self.qemu,'-M','syncscan-omap5-components','-m','256M','-smp','1','-accel','tcg,thread=single',
              '-nodefaults','-nic','none','-display','none','-monitor','none','-serial','stdio',
              '-d','int,unimp,guest_errors','-semihosting-config','enable=on,target=native',
              '-device','loader,file='+str(runtime)+',cpu-num=0',
              '-device','loader,file='+str(program)+',addr=0x82000000,force-raw=on',
              '-device','loader,addr=0x81fff000,data='+str(program.stat().st_size)+',data-len=4']
        return self.t.command(args,self.folder,label,seconds=15,expected=expected)


def qualify():
    ex=RuntimeExperiment();program=ex.program(ex.folder/'screen_probe.c','screen-context')
    missing=ex.execute(program,ex.runtime(False),80,'screen-before')
    if 'unsupported import' not in missing:raise ValueError('Original missing-interface failure absent')
    output=ex.execute(program,ex.runtime(True),0,'screen-after')
    if 'SS_SCREEN_CONTEXT_LIFETIME_PASS' not in output or 'SS_COMPAT_PROCESS_EXIT' not in output:
        raise ValueError('Actual context lifecycle incomplete')
    report={'kind':'actual-independent-Screen-service-execution','program_sha256':digest_file(program),
            'program_unchanged_between_attempts':True,'imports':observed_symbols(dynamic_view(program.read_bytes()))['imports'],
            'before':summarize(missing.encode()),'after':summarize(output.encode()),
            'real_context_allocation_lifetime_limit_and_stale_handle_refusal':True,
            'emulator_sha256':digest_file(ex.qemu),'runtime_sha256':digest_file(ex.folder/'with-services.elf'),
            'QNX':False,'factory_executed':False,'Screen_server_protocol':False,
            'source_sha256':{str(p.relative_to(ROOT)):digest_file(p) for p in
                             [*sorted((ROOT/'emulation/compat').glob('*')),Path(__file__)] if p.is_file()}}
    atomic_json(ex.t.root/'services-qualification.json',report)
    return report


if __name__=='__main__':print(json.dumps(qualify(),indent=2))
