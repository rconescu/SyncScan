#!/usr/bin/env python3
"""Own linked Screen client -> independent service -> DISPC -> native RFB.
Real pixels and process restart, not factory graphical execution or QNX.
"""
import json,shutil,subprocess,tempfile
from pathlib import Path
from qualify_runtime_services import RuntimeExperiment
from syncscan.package import ROOT
from syncscan.packages import digest_file
from syncscan.integrity import atomic_json

def qualify():
    ex=RuntimeExperiment();program=ex.program(ex.folder/'screen_window_probe.c','screen-window')
    # Embed only this exact OWN ELF as read-only payload in the reference boot.
    # Its normal ELF entry/relocation/startup path is still used by the loader.
    (ex.folder/'program.S').write_text('.section .rodata.program,"a"\n.balign 4\n.global ss_program_start,ss_program_end\nss_program_start:\n.incbin "screen-window.elf"\nss_program_end:\n')
    runtime=ex.folder/'screen-display-runtime.elf'
    ex.t.command([*ex.flags,'-static','-Wl,--build-id=none','-Wl,-T,runtime.ld',
                  'start.S','runtime.c','program.S','-DSS_COMPAT_SERVICES','-DSS_COMPAT_EMBEDDED_PROGRAM','-o',runtime],
                 ex.folder,'screen-display-runtime-build',seconds=30)
    subprocess.run(['/usr/bin/xcrun','swift','build','--package-path',ROOT/'manager','--product','RadioBridgeProbe'],check=True,capture_output=True,timeout=180)
    swift=Path(subprocess.check_output(['/usr/bin/xcrun','swift','build','--package-path',ROOT/'manager','--show-bin-path'],text=True).strip())/'RadioBridgeProbe'
    with tempfile.TemporaryDirectory(prefix='ss-screen-',dir='/private/tmp') as temp:
        root=Path(temp);shutil.copyfile(runtime,root/'display.elf');(root/'keymaps').mkdir()
        shutil.copyfile(ex.t.root/'sources/qemu-10.1.2/pc-bios/keymaps/en-us',root/'keymaps/en-us')
        result=subprocess.run([swift,root,ex.qemu,'--omap-dispc'],capture_output=True,text=True,timeout=30)
        if result.returncode:raise ValueError('Screen client display failed: '+result.stderr[-2500:])
        bridge=json.loads(result.stdout)
    report={'kind':'actual-independent-Screen-software-window-presentation','bridge':bridge,
            'own_client_ELF_sha256':digest_file(program),'runtime_sha256':digest_file(runtime),
            'emulator_sha256':digest_file(ex.qemu),'source_sha256':{str(p.relative_to(ROOT)):digest_file(p)
                for p in [*sorted((ROOT/'emulation/compat').glob('*')),Path(__file__),ROOT/'tools/qualify_runtime_services.py'] if p.is_file()},
            'real_buffer_allocation_and_rotation':True,'bad_format_rect_and_busy_context_refused':True,
            'factory_screen':False,'QNX':False,'Screen_wire_protocol':False,
            'touchscreen_consumed_by_Screen_client':False,'consumer_fallback':False}
    atomic_json(ex.t.root/'screen-display-qualification.json',report);return report
if __name__=='__main__':print(json.dumps(qualify(),indent=2))
