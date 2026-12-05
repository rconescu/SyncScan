#!/usr/bin/env python3
"""Own ARM/QNX ELF execution on OMAP5 reference + independent runtime; NEVER QNX.

Only exact reviewed OWN ELF hashes execute. All deliberately malformed derivatives
are refusal controls. Proprietary libc/kernel/Ford code is never loaded.
"""
import json,shutil,struct,sys
from pathlib import Path
from syncscan.qnx_toolchain import Toolchain,compiled_status
from syncscan.packages import digest_file
from syncscan.package import ROOT
from syncscan.integrity import atomic_json
from syncscan.boot_trace import summarize

def qualify(emmc=False):
    t=Toolchain(Path.home()/'Library/Caches/SyncScanEngineering/omap5-lab')
    t.spec['resource_limits']['maximum_output_bytes']=65536
    compiler=compiled_status();cc=compiler['path'];prefix=Path(cc).parents[1]
    t.profile.write_text(t.profile.read_text().replace('(allow file-read* ','(allow file-read* (subpath '+json.dumps(str(prefix))+') ',1))
    folder=t.root/'build/compat';folder.mkdir(exist_ok=True)
    for name in ('runtime.c','start.S','runtime.ld','services.c','services.h'):shutil.copyfile(ROOT/'emulation/compat'/name,folder/name)
    shutil.copyfile(ROOT/'core/include/syncscan/safety.h',folder/'safety.h')
    qemu=t.root/'build/qemu/qemu-system-arm';stamp=json.loads((t.root/'component-build.json').read_text())
    if digest_file(qemu)!=stamp['binary_sha256'] or any(digest_file(ROOT/p)!=h for p,h in stamp['inputs'].items()):raise ValueError('Hardware source/build identity changed; qualify components first')
    flags=[cc,'-nostdinc','-isystem',prefix/'lib/gcc'/t.target/'11.2.0/include','-march=armv7-a','-mfpu=neon','-mfloat-abi=softfp','-marm','-O2','-std=c99','-ffreestanding','-fno-builtin','-fno-stack-protector','-fno-unwind-tables','-nostdlib','-static','-Wl,--build-id=none','-Wl,-T,runtime.ld','start.S','runtime.c']
    runtime=folder/'compat.elf'
    t.command(flags+(['-DSS_COMPAT_EMMC'] if emmc else [])+['-o',runtime],folder,'compat-build',seconds=60)
    link=json.loads((ROOT/'docs/qnx-executable-qualification.json').read_text());records={};negative={}
    for manifest in (link['source_sha256'],link['engine_provenance']['source_sha256']):
        if any(digest_file(ROOT/path)!=sha for path,sha in manifest.items()):raise ValueError('Own executable source/link receipt is stale; relink first')
    def execute(data,name,expected=0,boot=runtime,media=emmc):
        image=folder/'program.elf';image.write_bytes(data);image.chmod(0o600)
        args=[qemu,'-M','syncscan-omap5-components','-accel','tcg,thread=single','-m','256M','-smp','1','-no-user-config','-nodefaults','-d','int,guest_errors,unimp','-display','none','-monitor','none','-serial','stdio','-nic','none','-semihosting-config','enable=on,target=native','-device','loader,file='+str(boot)+',cpu-num=0']
        if media:
            disk=folder/'emmc.raw'
            with disk.open('wb') as f:
                f.write(struct.pack('<II',0x4c455353,len(data)).ljust(512,b'\0'));f.write(data);f.truncate(64*1024*1024)
            before=digest_file(disk)
            args+=['-drive','if=sd,index=0,file='+str(disk)+',format=raw,snapshot=on']
        else:args+=['-device','loader,file='+str(image)+',addr=0x82000000,force-raw=on','-device','loader,addr=0x81fff000,data='+str(len(data))+',data-len=4']
        out=t.command(args,folder,'compat-'+name,seconds=15,expected=expected)
        if media and digest_file(disk)!=before:raise ValueError('Immutable media changed')
        return out
    payloads={}
    for name in ('console','syncscan','shared-engine'):
        src=prefix.parent/'build/engine-link'/('libsyncscan-analysis.so' if name=='shared-engine' else 'syncscan-qnx-'+name)
        expected_hash=link['engine_provenance']['engine']['sha256'] if name=='shared-engine' else link['executables'][name]['sha256']
        if src.is_symlink() or digest_file(src)!=expected_hash:raise ValueError('Own executable differs from reviewed link receipt')
        payloads[name]=src.read_bytes();out=execute(payloads[name],name)
        for marker in ('SS_COMPAT_UNALIGNED_NEON_NORMAL_RAM_PASS','SS_COMPAT_RUNTIME_SELFTEST_PASS','SS_COMPAT_ELF_LINKED','SS_COMPAT_PROCESS_EXIT'):
            if marker not in out:raise ValueError('Native process lifecycle evidence absent')
        if emmc and any(marker not in out for marker in ('SS_COMPAT_EMMC_BOOT','SS_COMPAT_STORAGE_WRITE_READ_RESTORE_PASS')):raise ValueError('No actual eMMC guest boot evidence')
        state=None
        if name=='shared-engine' and any(marker not in out for marker in ('SS_COMPAT_SHARED_ENGINE_EXECUTED','SS_COMPAT_SHARED_ENGINE_GUARDS_PASS checks=7')):raise ValueError('Shared library API execution absent')
        if name=='console':
            if 'SyncScan native C startup' not in out:raise ValueError('Constructor-dependent console did not execute')
        else:
            state=json.loads(out[out.index('{'):out.rindex('}')+1])
            if state['engine']!='shared-C99' or state['modules'] or state['simulated'] or state['live_execution'] or state['hardware_validated'] or len(state['menus'])!=6:raise ValueError('Production entry scope violated')
        # The second boot uses the same unchanged private image contents. No OS,
        # write persistence, snapshot or recovery qualification is inferred.
        repeated=execute(payloads[name],name+'-repeat')
        if 'SS_COMPAT_PROCESS_EXIT' not in repeated:raise ValueError('Repeat boot failed')
        records[name]={'original_ELF_sha256':digest_file(src),'original_ELF_unchanged':True,'guest_output':out,'trace':summarize(out.encode()),'snapshot':state,'exit_code':0,'runtime':'independent single-process C/ELF compatibility subset','QNX':False,'EMMC_boot':emmc,'single_block_write_read_restore':emmc,'DSO_API_execution':name=='shared-engine','actual_DSO_backend_refusal_checks':7 if name=='shared-engine' else 0,'repeated_cold_boot':True,'immutable_disk_unchanged':emmc}
    if records['shared-engine']['snapshot']!=records['syncscan']['snapshot']:raise ValueError('Shared engine and native process behavior differ')
    corrupt=bytearray(payloads['console']);corrupt[4]=2
    malformed=[('wrong-class',bytes(corrupt),'ELF identity'),('unsupported-import',payloads['console'].replace(b'_init_libc\0',b'_bad__libc\0'),'unsupported import')]
    corrupt=bytearray(payloads['console']);phoff=struct.unpack_from('<I',corrupt,28)[0];count=struct.unpack_from('<H',corrupt,44)[0]
    for i in range(count):
        off=phoff+i*32
        if struct.unpack_from('<I',corrupt,off)[0]==1:struct.pack_into('<I',corrupt,off+8,0x40000000);break
    malformed.append(('out-of-range-segment',bytes(corrupt),'ELF segment'))
    for name,data,reason in malformed:
        out=execute(data,name,expected=80)
        if reason not in out or 'SS_COMPAT_PROCESS_EXIT' in out:raise ValueError('Malformed ELF did not fail closed')
        negative[name]={'guest_exit_code':80,'reason':reason,'false_success':False,'trace':summarize(out.encode())}
    no_vfp=folder/'no-vfp.elf';t.command(flags+['-DSS_COMPAT_NO_VFP','-o',no_vfp],folder,'compat-negative-vfp-build',seconds=60)
    # Skip formatter self-test in this control so the first failure is the
    # original production instruction, not the new compatibility self-test.
    out=execute(payloads['syncscan'],'missing-vfp',expected=91,boot=no_vfp,media=False)
    if 'SS_COMPAT_EXCEPTION' not in out:raise ValueError('Missing-VFP control did not expose an exception')
    negative['missing-vfp']={'guest_exit_code':91,'actual_CPU_exception':True,'false_success':False,'trace':summarize(out.encode())}
    bad_alignment=folder/'bad-division-alignment.elf';t.command(flags+['-DSS_COMPAT_BAD_DIV_ALIGNMENT','-o',bad_alignment],folder,'compat-division-alignment-build',seconds=60)
    out=execute(payloads['console'],'bad-division-alignment',expected=80,boot=bad_alignment,media=False)
    if 'unaligned division remainder' not in out or 'SS_COMPAT_PROCESS_EXIT' in out:raise ValueError('Invalid ABI alignment was not refused')
    negative['bad-division-alignment']={'guest_exit_code':80,'actual_EABI_bridge_alignment_refused':True,'false_success':False,'trace':summarize(out.encode())}
    abort=folder/'data-abort.elf';t.command(flags+['-DSS_COMPAT_DATA_ABORT','-o',abort],folder,'compat-data-abort-build',seconds=60)
    out=execute(payloads['console'],'data-abort',expected=91,boot=abort,media=False)
    if 'SS_COMPAT_EXCEPTION' not in out or 'dfar=60000000' not in out or '[Data Abort]' not in out:raise ValueError('Actual MMU fault evidence absent')
    negative['data-abort']={'guest_exit_code':91,'actual_CPU_data_abort':True,'fault_address':'0x60000000','false_success':False,'trace':summarize(out.encode())}
    ordered=folder/'unconfigured-ram.elf';t.command(flags+['-DSS_COMPAT_UNCONFIGURED_RAM','-o',ordered],folder,'compat-negative-RAM-attributes-build',seconds=60)
    out=execute(payloads['console'],'unconfigured-ram',expected=91,boot=ordered,media=False)
    if 'SS_COMPAT_EXCEPTION' not in out or 'dfsr=00000001' not in out or 'SS_COMPAT_PROCESS_EXIT' in out:raise ValueError('Unconfigured RAM did not expose actual pre-MMU alignment fault')
    negative['unconfigured-ram']={'guest_exit_code':91,'actual_pre_MMU_NEON_alignment_fault':True,'false_success':False,'trace':summarize(out.encode())}
    if emmc:
        dirty=folder/'dirty-exit.elf';t.command(flags+['-DSS_COMPAT_EMMC','-DSS_COMPAT_DIRTY_EXIT','-o',dirty],folder,'compat-interrupted-write-build',seconds=60)
        out=execute(payloads['syncscan'],'interrupted-storage-write',expected=42,boot=dirty,media=True)
        if 'SS_COMPAT_INTERRUPTED_STORAGE_WRITE' not in out or 'SS_COMPAT_PROCESS_EXIT' in out:raise ValueError('Interrupted write control invalid')
        negative['interrupted-storage-write']={'guest_exit_code':42,'unrestored_guest_write_occurred':True,'source_disk_SHA_unchanged_after_overlay_discard':True,'false_success':False,'trace':summarize(out.encode())}
    if emmc:
        disk=folder/'emmc.raw'
        with disk.open('wb') as f:
            f.write(struct.pack('<II',0x4c455353,len(payloads['syncscan'])).ljust(512,b'\0'));f.write(payloads['syncscan']);f.truncate(64*1024*1024)
        atomic_json(folder/'vm.json',{'kind':'owned-OMAP5-reference-compatibility-VM','machine':'syncscan-omap5-components','emulator_sha256':digest_file(qemu),'boot':str(runtime),'boot_sha256':digest_file(runtime),'media':str(disk),'media_sha256':digest_file(disk),'memory_mib':256,'cpus':1,'snapshot_overlay':True,'persistent_source_unchanged':True,'QNX':False,'Ford':False,'physical_devices':False})
    sources=[*[p for p in sorted((ROOT/'emulation/compat').rglob('*')) if p.is_file()],ROOT/'tools/qualify_compat_execution.py',ROOT/'tools/syncscan/boot_trace.py',ROOT/'core/include/syncscan/safety.h']
    report={'kind':'actual-own-ARM-ELF-compatibility-execution','records':records,'negative_controls':negative,'emulator_sha256':digest_file(qemu),'compat_runtime_sha256':digest_file(runtime),'runtime_bytes':runtime.stat().st_size,'QNX_booted':False,'QNX_libc_executed':False,'Ford_executed':False,'physical_qualified':False,'source_sha256':{str(p.relative_to(ROOT)):digest_file(p) for p in sources},'limits':['Only exact own executable SHA256 allowlist; malformed own derivatives are refusal controls','No general Neutrino IPC/TLS/threads/filesystem or Screen services','Privileged single-process reference; no QNX security or APIM compatibility claim','Bounded integer/string/fixed-decimal formatter; unsupported formats fail','HSMMC single-block PIO subset with real QEMU eMMC state and disposable overlay; no DMA/multiblock/secure boot emulation','No physical transport, deployment, proprietary firmware or factory code executed']}
    atomic_json(t.root/'compat-execution.json',report);return report
if __name__=='__main__':print(json.dumps(qualify(emmc='--emmc' in sys.argv),indent=2))
