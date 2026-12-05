#!/usr/bin/env python3
"""Boot a pinned free reference OS on the new OMAP-addressed machine, not SYNC.
No generic virt qualification/endurance, Ford/QNX execution or consumer mode.
"""
import gzip,hashlib,json,os,tarfile,selectors,shutil,signal,stat,subprocess,time
from pathlib import Path
from syncscan.package import ROOT
from syncscan.qnx_toolchain import Toolchain
from syncscan.packages import PackageCache,digest_file
from syncscan.native_lab import cpio_read,cpio_write,gunzip,tar_entries
from syncscan.boot_trace import summarize
from syncscan.integrity import atomic_json

def qualify():
    t=Toolchain(Path.home()/'Library/Caches/SyncScanEngineering/omap5-lab');folder=t.root/'build/linux-boot';folder.mkdir(exist_ok=True)
    cache=PackageCache(Path.home()/'Library/Application Support/SyncScan Manager/package-cache')
    try:
        assets={}
        for name in ('alpine-virt-armv7-3.23.8','alpine-root-armv7-3.23.8'):
            spec=cache.providers.packages[name]
            if not cache.verified(spec['sha256']):raise ValueError('Existing pinned public guest is unavailable; no automatic new download')
            assets[name]=cache.path(spec['sha256'])
        iso=assets['alpine-virt-armv7-3.23.8'];tar=shutil.which('bsdtar') or '/usr/bin/tar'
        def extract(path):return subprocess.check_output([tar,'-xOf',iso,path],timeout=30)
        kernel=folder/'kernel';kernel.write_bytes(extract('boot/vmlinuz-virt'))
        entries=cpio_read(gunzip(extract('boot/initramfs-virt')));entries.update(tar_entries(assets['alpine-root-armv7-3.23.8'].read_bytes()))
        # The boot initramfs intentionally omits evdev. Reuse only that module
        # from the SAME verified ISO, never a downloaded kernel substitute.
        modloop=folder/'modloop';modloop.write_bytes(extract('boot/modloop-virt'))
        unpack=shutil.which('unsquashfs') or '/opt/homebrew/bin/unsquashfs'
        listing=subprocess.check_output(['/usr/bin/sandbox-exec','-f',t.profile,unpack,'-l',modloop],timeout=30,text=True)
        matches=[x.removeprefix('squashfs-root/') for x in listing.splitlines() if x.endswith('/kernel/drivers/input/evdev.ko')]
        if len(matches)!=1:raise ValueError('Exact reference input module unavailable')
        evdev=subprocess.check_output(['/usr/bin/sandbox-exec','-f',t.profile,unpack,'-cat',modloop,matches[0]],timeout=30)
        if not 0<len(evdev)<1048576:raise ValueError('Input module size bound')
        entries['usr/bin/evdev.ko']=(stat.S_IFREG|0o600,evdev,0,0)

    finally:cache.close()
    # Reuse and verify the already managed free Zig binary; no duplicate SDK.
    host_home=Path.home()/'Library/Application Support/SyncScan Manager'
    cache=PackageCache(host_home/'package-cache')
    try:
        spec=cache.providers.packages['zig-macos-arm64-0.14.1']
        if not cache.verified(spec['sha256']):raise ValueError('Pinned existing free compiler unavailable')
        zig=host_home/'native-lab/tools/zig-macos-arm64-0.14.1/zig'
        with tarfile.open(cache.path(spec['sha256'])) as archive:
            member=next(x for x in archive.getmembers() if x.name.endswith('/zig') and x.isfile())
            if digest_file(zig)!=hashlib.sha256(archive.extractfile(member).read()).hexdigest():raise ValueError('Existing compiler identity changed')
    finally:cache.close()
    t.profile.write_text(t.profile.read_text().replace('(allow file-read* ','(allow file-read* (subpath '+json.dumps(str(zig.parent))+') ',1)+'\n(allow network* (local unix-socket))\n')
    t.profile.write_text(t.profile.read_text()+'\n(allow file-read-metadata '+ ' '.join('(literal '+json.dumps(str(p))+')' for p in zig.parents)+')\n')
    t.env.update(ZIG_GLOBAL_CACHE_DIR=str(folder/'zig-cache'),ZIG_LOCAL_CACHE_DIR=str(folder/'zig-cache'))
    shutil.copyfile(ROOT/'emulation/qemu/input-probe.c',folder/'input-probe.c')
    t.command([zig,'cc','-target','arm-linux-musleabihf','-mcpu=cortex_a15','-static','-O2','-D_POSIX_C_SOURCE=200809L',folder/'input-probe.c','-o',folder/'input-probe'],folder,'OMAP-input-probe-build',seconds=120)
    entries['usr/bin/input-probe']=(stat.S_IFREG|0o755,(folder/'input-probe').read_bytes(),0,0)
    subprocess.run(['/usr/bin/xcrun','swift','build','--package-path','manager','--product','RadioBridgeProbe'],cwd=ROOT,check=True,timeout=180,capture_output=True)
    swift=Path(subprocess.check_output(['/usr/bin/xcrun','swift','build','--package-path','manager','--show-bin-path'],cwd=ROOT,text=True).strip())/'RadioBridgeProbe'
    init=b'''#!/bin/sh
mount -t proc proc /proc
mount -t sysfs sys /sys
mount -t devtmpfs dev /dev
mkdir -p /run /tmp
mount -t tmpfs tmp /run
mount -t tmpfs tmp /tmp
ln -s /usr/lib/modules /lib/modules 2>/dev/null
modprobe ehci-platform 2>/dev/null
modprobe usb-storage 2>/dev/null
modprobe usbhid 2>/dev/null
modprobe hid-generic 2>/dev/null
modprobe evdev 2>/dev/null || insmod /usr/bin/evdev.ko
modprobe sd_mod 2>/dev/null
mdev -s
i=0
while [ "$i" -lt 50 ]; do
 mdev -s
 [ -b /dev/sda ] && [ -c /dev/input/event0 ] && grep -q 'QEMU USB Tablet' /sys/bus/usb/devices/*/product 2>/dev/null && break
 i=$((i+1)); sleep 0.1
done
printf 'SS_OMAP_USB_MD5:'
[ ! -b /dev/sda ] || md5sum /dev/sda
printf 'SS_OMAP_LINUX_USERSPACE\\n'
uname -m
printf 'SS_OMAP_USB_DEVICES\\n'
for f in /sys/bus/usb/devices/*/product; do [ -f "$f" ] && head -c 120 "$f"; done
/usr/bin/input-probe
printf '\\nSS_OMAP_LINUX_READY\\n'
poweroff -f
while :; do sleep 1; done
'''
    entries['init']=(stat.S_IFREG|0o755,init,0,0);entries['dev/console']=(stat.S_IFCHR|0o600,b'',5,1)
    initrd=folder/'initrd.gz';initrd.write_bytes(cpio_write(entries))
    dtb=folder/'reference.dtb';subprocess.run([shutil.which('dtc') or '/opt/local/bin/dtc','-I','dts','-O','dtb','-o',dtb,ROOT/'emulation/qemu/reference.dts'],check=True,timeout=20,capture_output=True)
    emulator=t.root/'build/qemu/qemu-system-arm';stamp=json.loads((t.root/'component-build.json').read_text())
    if digest_file(emulator)!=stamp['binary_sha256'] or any(digest_file(ROOT/p)!=h for p,h in stamp['inputs'].items()):raise ValueError('Stale emulator build')
    usb=folder/'usb.raw';usb_bytes=b'SS_OMAP_USB_PAYLOAD\n'.ljust(1048576,b'\0');usb.write_bytes(usb_bytes);usb_before=digest_file(usb)
    socket=folder/'vnc.sock';socket.unlink(missing_ok=True);keys=folder/'keymaps';keys.mkdir(exist_ok=True);shutil.copyfile(t.root/'sources/qemu-10.1.2/pc-bios/keymaps/en-us',keys/'en-us')
    args=['/usr/bin/sandbox-exec','-f',str(t.profile),str(emulator),'-M','syncscan-omap5-components','-m','256M','-smp','1','-nodefaults','-nographic','-L',str(folder),'-vnc','unix:'+str(socket),'-monitor','none','-serial','stdio','-nic','none','-d','unimp,guest_errors','-kernel',str(kernel),'-dtb',str(dtb),'-initrd',str(initrd),'-append','console=ttyS0,115200 earlycon=uart8250,mmio32,0x48020000 rdinit=/init loglevel=5 panic=-1','-device','usb-tablet,bus=usb-bus.0,usb_version=2','-drive','if=none,id=ref-usb,file='+str(usb)+',format=raw,readonly=on','-device','usb-storage,drive=ref-usb,bus=usb-bus.0']
    child=subprocess.Popen(args,cwd=folder,env=t.env,stdin=subprocess.DEVNULL,stdout=subprocess.PIPE,stderr=subprocess.STDOUT,start_new_session=True);poll=selectors.DefaultSelector();poll.register(child.stdout,selectors.EVENT_READ);output=bytearray();start=time.monotonic();pointer=None;released=False;closed=False
    try:
        while time.monotonic()-start<45 and len(output)<=65536 and child.poll() is None:
            for key,_ in poll.select(.1):
                block=os.read(key.fileobj.fileno(),4096)
                if not block:break
                output.extend(block)
            if pointer is None and b'SS_INPUT_READY' in output:
                pointer=subprocess.Popen([swift,'--send-pointer',socket],stdin=subprocess.PIPE,stdout=subprocess.PIPE,stderr=subprocess.PIPE,start_new_session=True)
            if pointer and not released and b'SS_INPUT_DOWN' in output:
                pointer.stdin.write(b'up\n');pointer.stdin.flush();released=True
            if pointer and not closed and b'SS_INPUT_PASS' in output:
                pointer.stdin.write(b'close\n');pointer.stdin.flush();closed=True

    finally:
        poll.close()
        if pointer:
            try:pointer.wait(timeout=2)
            except subprocess.TimeoutExpired:os.killpg(pointer.pid,signal.SIGTERM);pointer.wait(timeout=5)
        if child.poll() is None:os.killpg(child.pid,signal.SIGTERM)
        try:child.wait(timeout=5)
        except subprocess.TimeoutExpired:os.killpg(child.pid,signal.SIGKILL);child.wait(timeout=5)
    (folder/'serial.txt').write_bytes(output[:65536])
    if b'SS_OMAP_LINUX_READY' not in output:raise ValueError('Reference OS boot stopped: '+output[-3500:].decode(errors='replace'))
    if digest_file(usb)!=usb_before:raise ValueError('Private source USB image changed')
    usb_read=hashlib.md5(usb_bytes).hexdigest().encode() in output
    report={'RFB_to_Linux_HID_actual_event_consumption':b'SS_INPUT_PASS' in output and released and closed and pointer.returncode==0,'USB_guest_mass_storage_read_verified':usb_read,'kind':'actual-OMAP-addressed-Linux-reference-boot','evdev_same_ISO_sha256':hashlib.sha256(evdev).hexdigest(),'guest':'Alpine3.23.8 ARMv7; NOT QNX or Ford','CPU_scheduler_MMU_GIC_timer_UART_userspace':True,'guest_run_including_input_and_shutdown_seconds':round(time.monotonic()-start,3),'guest_clean_shutdown_qualified':child.returncode==0 and b'Power down' in output,'owned_process_reaped':True,'USB_HID_enumeration_observed':b'QEMU USB Tablet' in output,'trace':summarize(bytes(output)),'emulator_sha256':digest_file(emulator),'source_sha256':{str(p.relative_to(ROOT)):digest_file(p) for p in (ROOT/'emulation/qemu/reference.dts',ROOT/'tools/qualify_omap5_linux_boot.py',ROOT/'emulation/qemu/input-probe.c',ROOT/'manager/Sources/RadioBridgeProbe/main.swift')},'QNX':False,'factory_SYNC':False,'physical_qualification':False,'limitations':['Generic ARM/8250/EHCI bindings at documented OMAP addresses; not full Linux OMAP machine/PRCM/BSP','No endurance rerun, Internet, external ECUs or factory process','Standard QEMU PSCI power for free reference guest only; not OMAP ROM/secure-boot emulation or recovery qualification']}
    atomic_json(t.root/'linux-boot.json',report);return report
if __name__=='__main__':print(json.dumps(qualify(),indent=2))
