#!/usr/bin/env python3
"""Deterministic QTest MMIO/clock validation; no CPU, firmware or physical I/O."""
import json,os,signal,subprocess
from pathlib import Path
from syncscan.qnx_toolchain import Toolchain
from syncscan.integrity import atomic_json
from syncscan.package import ROOT
from syncscan.packages import digest_file

def qualify():
    t=Toolchain(Path.home()/'Library/Caches/SyncScanEngineering/omap5-lab')
    qemu=t.root/'build/qemu/qemu-system-arm'
    commands=['readl 0x48032038','writel 0x4803203c 0xffffff00','writel 0x4803202c 2','writel 0x48032038 1','clock_step 20000','readl 0x48032024','readl 0x48032028','writel 0x48032028 2','readl 0x48032024','readl 0x48032038',
              'writel 0x48032040 0xffff0000','writel 0x48032044 0','readl 0x4803203c','writel 0x48032038 3','clock_step 10000000','readl 0x48032024','writel 0x48032038 0','readl 0x4803203c','clock_step 1000000','readl 0x4803203c',
              'writel 0x48032010 1','readl 0x48032024','readl 0x4803202c','writel 0x480b4208 0','writel 0x480b420c 0x26020000','readl 0x480b4230','writel 0x480b4230 0xffffffff','readl 0x480b4230']
    commands += ['readl 0x4a064c00','readl 0x4a064c04','readl 0x4a064c54','writel 0x5800107c 0xffffffff','writel 0x580010a0 31','writel 0x58001040 1','clock_step 20000000','readl 0x58001018','writel 0x58001010 2','readl 0x58001018']
    commands += ['writel 0x5800107c 0','writel 0x58001080 0x83000000','writel 0x580010a0 31','writel 0x58001040 1','clock_step 20000000','readl 0x58001018','writel 0x58001018 0xffffffff','writel 0x580010a0 17','clock_step 20000000','readl 0x58001018','writel 0x58001040 0','readl 0x58001040']
    args=['/usr/bin/sandbox-exec','-f',str(t.profile),str(qemu),'-M','syncscan-omap5-components','-accel','qtest','-m','256M','-nodefaults','-display','none','-serial','null','-monitor','none','-nic','none','-qtest','stdio','-d','guest_errors,unimp']
    child=subprocess.Popen(args,cwd=t.root/'build',env=t.env,stdin=subprocess.PIPE,stdout=subprocess.PIPE,stderr=subprocess.PIPE,start_new_session=True)
    try:
        try:out,err=child.communicate(('\n'.join(commands)+'\n').encode(),timeout=2)
        except subprocess.TimeoutExpired:
            os.killpg(child.pid,signal.SIGTERM);out,err=child.communicate(timeout=5)
    finally:
        if child.poll() is None:os.killpg(child.pid,signal.SIGKILL);child.wait(timeout=5)
    if len(out)>32768 or len(err)>65536:raise ValueError('QTest trace bound')
    lines=out.decode().splitlines()
    if len(lines)!=len(commands) or any(not s.startswith('OK') for s in lines):raise ValueError('QTest commands failed: '+err.decode()[-2000:]+out.decode()[-1000:])
    def value(i):return int(lines[i].split()[1],0)
    assert value(0)==0 and value(5)==2 and value(6)==2 and value(8)==0 and value(9)==0
    assert value(12)==0xffff0000 and value(15)==2 and value(17)==value(19)
    assert value(21)==0 and value(22)==0 and value(25)&0x18000==0x18000 and value(27)==0
    assert value(28)&255==0x10 and value(29)&15==3 and value(30)&1==0
    assert value(35)&64 and not (value(35)&3) and value(37)==0
    assert value(43)&64 and not (value(43)&3) and value(47)==3 and value(49)==0
    report={'kind':'actual-QTest-OMAP5-device-execution','commands':len(commands),'timer_overflow_mask_ack_stop_reload_reset':True,'EHCI_capabilities_and_disconnected_port':True,'DISPC_invalid_configuration_error_and_reset':True,'documented_XRGB8888_format8_accepted_and_old_format15_rejected':True,'virtual_clock_control':True,'unsupported_MMC_erase_rejected':True,'process_reaped':True,'guest_OS_executed':False,'QNX':False,'factory_SYNC':False,'trace_bytes':len(out)+len(err),'trace':[{'command':c,'reply':r} for c,r in zip(commands,lines)],'unsupported_deduplicated':sorted(set(x for x in err.decode().splitlines() if 'SS_MMIO_UNSUPPORTED' in x)),'source_sha256':{str(p.relative_to(ROOT)):digest_file(p) for p in [ROOT/'tools/qualify_omap5_qtest.py',*sorted((ROOT/'emulation/qemu').glob('*.c'))]}}
    atomic_json(t.root/'qtest-qualification.json',report);return report
if __name__=='__main__':print(json.dumps(qualify(),indent=2))
