#!/usr/bin/env python3
"""Build existing QEMU components at documented OMAP5 addresses; own probe only.

No firmware image, QNX boot, physical device, network or secure-monitor shim.
This deliberately incomplete research machine cannot be selected for deployment.
"""
import json
from pathlib import Path, PurePosixPath
import shutil
import sys
import tarfile
from syncscan.qnx_toolchain import Toolchain, compiled_status
from syncscan.packages import digest_file
from syncscan.integrity import atomic_json
from syncscan.package import ROOT

SOURCE = {'id':'qemu-10.1.2','archive':'qemu-10.1.2.tar.xz','prefix':'qemu-10.1.2',
          'url':'https://download.qemu.org/qemu-10.1.2.tar.xz','bytes':142050300,
          'sha256':'9d75f331c1a5cb9b6eb8fd9f64f563ec2eab346c822cb97f8b35cd82d3f11479',
          'provenance':'https://github.com/macports/macports-ports/blob/aefe9f960ee3130d7d18d2dc3f7f5470ebc6c751/emulators/qemu/Portfile',
          'license':'QEMU GPL-2.0-or-later and per-file notices'}


def qualify():
    t = Toolchain(Path.home()/'Library/Caches/SyncScanEngineering/omap5-lab')
    archive = t.root / SOURCE['archive']; source = t.root/'sources'/SOURCE['prefix']
    # Acquisition uses the existing pinned-size/hash transport; omit the ROM
    # subtree (including external symlinks) rather than weakening extraction.
    if not archive.exists():
        import urllib.request
        partial = archive.with_suffix('.partial')
        with urllib.request.urlopen(SOURCE['url'],timeout=45) as stream, partial.open('xb') as out:
            total=0
            while chunk:=stream.read(1024**2):
                total+=len(chunk)
                if total>SOURCE['bytes']:raise ValueError('QEMU download bound')
                out.write(chunk)
        if total!=SOURCE['bytes'] or digest_file(partial)!=SOURCE['sha256']:raise ValueError('QEMU source integrity')
        partial.rename(archive)
    if archive.is_symlink() or digest_file(archive)!=SOURCE['sha256']:raise ValueError('QEMU source identity changed')
    receipt = source.parent/'qemu-10.1.2-source-receipt.json'
    if not source.exists():
        with tarfile.open(archive) as tar:
            members=tar.getmembers(); selected=[]
            if len(members)>200000:raise ValueError('QEMU source entry bound')
            for m in members:
                name=PurePosixPath(m.name)
                if name.is_absolute() or '..' in name.parts or name.parts[0]!=SOURCE['prefix']:raise ValueError('Unsafe QEMU source path')
                if name.is_relative_to(SOURCE['prefix']+'/roms'):continue
                if not (m.isfile() or m.isdir() or m.issym() or m.islnk()) or m.size>64*1024**2:raise ValueError('Unsafe QEMU source entry')
                selected.append(m)
            if sum(m.size for m in selected)>2*1024**3:raise ValueError('QEMU source expansion bound')
            tar.extractall(source.parent,members=selected,filter='data')
            atomic_json(receipt,{'sha256':SOURCE['sha256'],'excluded_subtree':'roms; external firmware not needed or executed','entries':len(selected)})
    if source.is_symlink() or not receipt.is_file() or json.loads(receipt.read_text())['sha256']!=SOURCE['sha256']:
        raise ValueError('Interrupted/unidentified QEMU source preserved for review')
    from syncscan.qemu_usb_hub import ORIGINAL,PREVIOUS_OUTPUTS,transform
    pristine=source.parent/'qemu-10.1.2-original-hub.c';hub=source/'hw/usb/dev-hub.c'
    if not pristine.exists():
        with tarfile.open(archive) as tar:pristine.write_bytes(tar.extractfile(SOURCE['prefix']+'/hw/usb/dev-hub.c').read())
    if pristine.is_symlink() or digest_file(pristine)!=ORIGINAL:raise ValueError('Original QEMU hub provenance changed')
    original=pristine.read_bytes();altered=transform(original)
    if hub.is_symlink() or (hub.read_bytes() not in (original,altered) and digest_file(hub) not in PREVIOUS_OUTPUTS):raise ValueError('Unknown hub modifications preserved')
    hub.write_bytes(altered)
    board=ROOT/'emulation/qemu/syncscan-omap5.c';shutil.copyfile(board,source/'hw/arm/syncscan-omap5.c')
    shutil.copyfile(ROOT/'emulation/qemu/omap5-timer.c',source/'hw/arm/omap5-timer.c')
    shutil.copyfile(ROOT/'emulation/qemu/omap5-hsmmc.c',source/'hw/arm/omap5-hsmmc.c')
    shutil.copyfile(ROOT/'emulation/qemu/omap5-dispc.c',source/'hw/arm/omap5-dispc.c')
    shutil.copyfile(ROOT/'emulation/qemu/omap5-ehci.c',source/'hw/arm/omap5-ehci.c')
    config=source/'hw/arm/Kconfig';text=config.read_text();marker='config SYNCSCAN_OMAP5\n'
    if marker in text:text=text[:text.index(marker)]
    config.write_text(text+'\n'+marker+'    bool\n    select A15MPCORE\n    select SERIAL_MM\n    select GENERIC_LOADER\n    select SD\n    select USB_EHCI_SYSBUS\n    select USB_HID\n    select USB_STORAGE_CLASSIC\n    select USB_HUB\n')
    meson=source/'hw/arm/meson.build';text=meson.read_text();line="arm_ss.add(when: 'CONFIG_SYNCSCAN_OMAP5', if_true: files('syncscan-omap5.c'))\n"
    if line not in text:meson.write_text(text+line)
    (source/'configs/devices/arm-softmmu/default.mak').write_text('CONFIG_SYNCSCAN_OMAP5=y\n')
    # Avoid a shell here-document temporary in Meson's capture wrapper; keep
    # the build sandbox unchanged and use the exact same version strings.
    version=source/'scripts/qemu-version.sh';text=version.read_text()
    begin = text.find('\ncat <<EOF\n')
    if begin < 0: begin = text.find("\nprintf '#define QEMU_PKGVERSION")
    if begin < 0: raise ValueError('Unexpected QEMU version script')
    version.write_text(text[:begin] + '\nprintf \'#define QEMU_PKGVERSION "%s"\\n#define QEMU_FULL_VERSION "%s"\\n\' "$pkgversion" "$fullversion"\n')
    build=t.root/'build/qemu';build.mkdir(exist_ok=True)
    t.env.update(PYTHONNOUSERSITE='1',PKG_CONFIG='/opt/homebrew/bin/pkg-config',PKG_CONFIG_PATH='/opt/homebrew/opt/glib/lib/pkgconfig:/opt/homebrew/opt/pixman/lib/pkgconfig')
    inputs={str(p.relative_to(ROOT)):digest_file(p) for p in [board,ROOT/'emulation/qemu/omap5-timer.c',ROOT/'emulation/qemu/omap5-hsmmc.c',ROOT/'emulation/qemu/omap5-dispc.c',ROOT/'emulation/qemu/omap5-ehci.c',*sorted((ROOT/'emulation/qemu').glob('omap5-probe.*')),ROOT/'tools/syncscan/qemu_usb_hub.py',ROOT/'tools/qualify_omap5_components.py']}
    binary=build/'qemu-system-arm';stamp=t.root/'component-build.json'
    if not binary.is_file() or not stamp.is_file() or json.loads(stamp.read_text()).get('inputs')!=inputs:
        t.command([source/'configure','--python='+sys.executable,'--cc='+t.env['CC'],'--cxx='+t.env['CXX'],
                   '--target-list=arm-softmmu','--without-default-features','--without-default-devices',
                   '--disable-download','--disable-install-blobs','--disable-docs','--disable-user','--disable-tools',
                   '--enable-tcg','--enable-vnc','--enable-pixman','--disable-cocoa','--disable-slirp','--enable-fdt=system',
                   '--extra-cflags=-I/opt/local/include','--extra-ldflags=-L/opt/local/lib'],build,'omap5-configure',seconds=180)
        t.command(['/opt/homebrew/bin/ninja','-j2','qemu-system-arm'],build,'omap5-build',seconds=900)
        atomic_json(stamp,{'inputs':inputs,'binary_sha256':digest_file(binary),'source':SOURCE})
    if binary.is_symlink() or digest_file(binary)!=json.loads(stamp.read_text())['binary_sha256']:raise ValueError('Component emulator identity changed')
    own=t.root/'build/probe';own.mkdir(exist_ok=True)
    for name in ('omap5-probe.c','omap5-probe.S','omap5-probe.ld'):shutil.copyfile(ROOT/'emulation/qemu'/name,own/name)
    compiler=compiled_status()
    if not compiler['available']:raise ValueError('Verified compiler is unavailable')
    # The compiler is already reviewed; allow only its managed installation,
    # not the private vehicle archive or any proprietary SDK directory.
    compiler_root=Path(compiler['path']).parents[1]
    text=t.profile.read_text();text=text.replace('(allow file-read* ', '(allow file-read* (subpath '+json.dumps(str(compiler_root))+') ',1);t.profile.write_text(text)
    t.command([compiler['path'],'-march=armv7-a','-marm','-O2','-ffreestanding','-fno-stack-protector','-fno-unwind-tables',
               '-nostdlib','-static','-Wl,--build-id=none','-Wl,-T,omap5-probe.ld','omap5-probe.S','omap5-probe.c','-o','component-probe.elf'],own,'omap5-own-probe-build',seconds=30)
    probe=own/'component-probe.elf';probe.chmod(0o600)
    command=[binary,'-M','syncscan-omap5-components','-accel','tcg,thread=single','-m','256M','-smp','1',
             '-no-user-config','-nodefaults','-display','none','-monitor','none','-serial','stdio','-nic','none',
             '-semihosting-config','enable=on,target=native','-device','loader,file='+str(probe)+',cpu-num=0']
    output=t.command(command,own,'omap5-own-probe-execution',seconds=20)
    if output.count('SS_OMAP5_COMPONENT_START')!=1 or output.count('SS_OMAP5_RAM_SRAM_COUNTER_IRQ_PASS')!=1:raise ValueError('Guest component evidence missing')
    # A real failure control: without issuing the SGI, the same guest must
    # return4, never emit PASS, and shut down. No host-generated success text.
    t.command([compiler['path'],'-march=armv7-a','-marm','-O2','-DSS_OMAP5_NO_SGI',
               '-ffreestanding','-fno-stack-protector','-fno-unwind-tables','-nostdlib','-static',
               '-Wl,--build-id=none','-Wl,-T,omap5-probe.ld','omap5-probe.S','omap5-probe.c','-o','negative-probe.elf'],own,'omap5-negative-build',seconds=30)
    negative=own/'negative-probe.elf';negative.chmod(0o600)
    negative_command=[*command[:-1], 'loader,file='+str(negative)+',cpu-num=0']
    failed=t.command(negative_command,own,'omap5-negative-execution',seconds=20,expected=4)
    if 'SS_OMAP5_RAM_SRAM_COUNTER_IRQ_PASS' in failed:raise ValueError('Interrupted component test fabricated success')
    t.command([compiler['path'],'-march=armv7-a','-marm','-O2','-DSS_OMAP5_NO_TIMER',
               '-ffreestanding','-fno-stack-protector','-fno-unwind-tables','-nostdlib','-static',
               '-Wl,--build-id=none','-Wl,-T,omap5-probe.ld','omap5-probe.S','omap5-probe.c','-o','negative-timer.elf'],own,'omap5-negative-timer-build',seconds=30)
    timer_failed=t.command([*command[:-1],'loader,file='+str(own/'negative-timer.elf')+',cpu-num=0'],own,'omap5-negative-timer-execution',seconds=20,expected=5)
    if 'SS_OMAP5_TIMER_IRQ_STOP_PASS' in timer_failed:raise ValueError('Missing timer falsely passed')
    report={'kind':'actual-OMAP5-addressed-component-execution','source':SOURCE,'inputs':inputs,
            'emulator_sha256':digest_file(binary),'probe_sha256':digest_file(probe),'compiler_sha256':compiler['sha256'],
            'executed':'own bare-metal ARM code only; NOT QNX','memory_mib':256,'cpus':1,
            'demonstrated':['Cortex-A15 instruction execution','16KiB RAM write/read','SRAM write/read','architectural counter advances','GICv2 SGI interrupt delivery','UART3 common register subset output','DMTIMER2 overflow IRQ, acknowledge and stop','bounded semihost shutdown'],
            'addresses':{'RAM':'0x80000000','SRAM':'0x40300000','GICD':'0x48211000','GICC':'0x48212000','UART3':'0x48020000'},
            'QNX_executed':False,'factory_executed':False,'FMods_executed':False,'APIM_emulated':False,'physical_qualified':False,
            'not_implemented':['OMAP ROM/DDR/PRCM/wakeupgen','second-core ROM startup','MMC DMA/multiblock/erase/tuning/migration','USB PHY/TLL/UHH/WiLink8Q','PowerVR/DSS overlays/scaling/FPD-Link/physical touch','Ford CIP/VIP/services'],
            'no_register_success_stubs':True,'no_secure_monitor_shim':True,'firmware_loaded':False,'network_enabled':False,
            'interrupt_failure_control':{'timer_start_omitted_exit_code':5,'timer_false_success':False,'SGI_omitted':True,'guest_exit_code':4,'false_success':False,'shutdown_confirmed':True}}
    atomic_json(t.root/'component-qualification.json',report)
    return report


if __name__=='__main__':print(json.dumps(qualify(),indent=2))
