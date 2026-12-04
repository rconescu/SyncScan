"""Read-only host emulation feasibility receipt, no firmware acquisition."""
import shutil
import subprocess
import json
from pathlib import Path
from .integrity import atomic_json


def find_qemu():
    return shutil.which("qemu-system-arm") or next((str(p) for p in (Path("/opt/local/bin/qemu-system-arm"), Path("/opt/homebrew/bin/qemu-system-arm")) if p.is_file()), None)


def probe_virtual_can(output):
    """Instantiate generic, paused peripherals. No image, networking or host CAN."""
    qemu = find_qemu()
    receipt = {"schema_version": 1, "kind": "generic-qemu-peripheral-probe", "qemu": qemu,
               "qnx_runtime_executed": False, "apim_emulation": False, "hardware_validated": False,
               "host_can_connected": False, "guest_cpu_executed": False,
               "status": "unavailable", "limitation": "Generic ARM virt/CTU CAN models are not Ford APIM or FlexCAN/IPCs"}
    if qemu:
        args = [qemu, "-M", "virt", "-cpu", "cortex-a15", "-m", "128", "-S", "-nodefaults", "-display", "none", "-serial", "none", "-monitor", "none", "-qmp", "stdio", "-nic", "none",
                "-object", "can-bus,id=hscan", "-object", "can-bus,id=mscan", "-device", "ctucan_pci,canbus0=hscan,canbus1=mscan"]
        queries = [{"execute": "qmp_capabilities"}, {"execute": "query-status"}, {"execute": "qom-list", "arguments": {"path": "/objects"}}, {"execute": "human-monitor-command", "arguments": {"command-line": "info qtree"}}, {"execute": "quit"}]
        process = subprocess.Popen(args, stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
        try:
            stdout, stderr = process.communicate("\n".join(json.dumps(q) for q in queries)+"\n", timeout=15)
            if len(stdout)>1_000_000: raise ValueError("QEMU probe output exceeded bound")
            messages=[json.loads(line) for line in stdout.splitlines()]
            status=next((m["return"] for m in messages if isinstance(m.get("return"),dict) and "running" in m["return"]), {})
            tree=next((m["return"] for m in messages if isinstance(m.get("return"),str)), "")
            objects=next((m["return"] for m in messages if isinstance(m.get("return"),list)), [])
            networks={o.get("name") for o in objects}
            if process.returncode or status.get("running") is not False or not {"hscan","mscan"}.issubset(networks) or "ctucan_pci" not in tree:
                raise ValueError("Generic dual-CAN peripheral qualification failed: " + stderr[:500])
            receipt.update(status="paused-model-instantiated", command=args, guest_state=status,
                           can_networks=["hscan","mscan"], controller="ctucan_pci", qmp_version=messages[0].get("QMP",{}), stderr=stderr)
        except (OSError, ValueError, subprocess.SubprocessError) as error:
            receipt.update(status="unavailable", error=str(error))
        finally:
            if process.poll() is None:
                process.terminate(); process.communicate(timeout=5)
    atomic_json(output, receipt)
    return receipt


def inspect(output):
    qemu = find_qemu()
    from .qnx_toolchain import compiled_status
    compiler=compiled_status()
    receipt = {"schema_version": 1, "kind": "emulation-feasibility", "qemu": qemu,
        "target_os": "unknown until physical discovery", "target_architecture": "unknown until physical discovery",
        "qnx_compiler": compiler.get("path") or shutil.which("qcc"), "managed_compiler":compiler, "actual_target_binary_executed": False,
        "full_apim_emulation": "unimplemented; requires board, VIP/CIP and peripheral evidence",
        "runtime_blocker": "Authorized matching QNX headers/CRT, usable runtime, compatible board/graphics integration and execution rights remain unverified", "machines": []}
    receipt["fidelity_levels"] = {"application_simulation": "shared production engine with virtual ECU routing", "matching_qnx_runtime": "not executed", "partial_apim_hardware": "unimplemented", "full_apim_hardware": "unimplemented", "physical_hardware": "not qualified"}
    from .compatibility import database
    receipt['reference_hardware'] = database()['reference_hardware']
    receipt['sabrelite_role'] = 'Generic i.MX6 SDK experiments only; not an OMAP5/APIM model'
    if qemu:
        receipt["qemu_version"] = subprocess.run([qemu, "--version"], check=True, text=True, capture_output=True, timeout=10).stdout.splitlines()[0]
        machines = subprocess.run([qemu, "-machine", "help"], check=True, text=True, capture_output=True, timeout=10).stdout
        receipt["machines"] = [line for line in machines.splitlines() if line.split() and line.split()[0] in ("sabrelite", "virt", "vexpress-a9", "vexpress-a15")]
    atomic_json(output, receipt)
    print(output)


def probe_sabrelite(output):
    """Paused generic i.MX6 board inventory; no CPU, image or host device access."""
    qemu=find_qemu()
    receipt={'schema_version':1,'kind':'sabrelite-board-model-probe','status':'unavailable','qemu':qemu,
             'qnx_runtime_executed':False,'factory_sync_executed':False,'guest_cpu_executed':False,
             'apim_emulation':False,'hardware_validated':False,
             'limitations':['No matching licensed QNX boot image/BSP/toolchain','SabreLite board is not an APIM','No VIP/CIP or qualified graphics/audio/Bluetooth integration']}
    if qemu:
        args=[qemu,'-M','sabrelite','-cpu','cortex-a9','-smp','4','-m','128','-S','-nodefaults','-display','none','-serial','none','-monitor','none','-qmp','stdio','-nic','none']
        commands=[{'execute':'qmp_capabilities'},{'execute':'query-status'},{'execute':'query-cpus-fast'},{'execute':'human-monitor-command','arguments':{'command-line':'info qtree'}},{'execute':'quit'}]
        try:
            process=subprocess.run(args,input='\n'.join(json.dumps(q) for q in commands)+'\n',capture_output=True,text=True,timeout=15)
            if len(process.stdout)>262144 or len(process.stderr)>32768:raise ValueError('Board probe output exceeds bound')
            rows=[json.loads(line) for line in process.stdout.splitlines()]
            status=next((r['return'] for r in rows if isinstance(r.get('return'),dict) and 'running' in r['return']),{})
            cpus=next((r['return'] for r in rows if isinstance(r.get('return'),list)),[])
            tree=next((r['return'] for r in rows if isinstance(r.get('return'),str)),'')
            if process.returncode or status.get('running') is not False or len(cpus)!=4 or 'imx6' not in tree.lower():raise ValueError('Paused board/CPU model inventory failed: '+process.stderr[:500])
            receipt.update(status='paused-generic-board-instantiated',command=args,guest_state=status,cpu_count=len(cpus),qmp_version=rows[0].get('QMP',{}),peripherals={k:k in tree.lower() for k in ('imx6','usb','sdhci','i2c','fec','flexcan','uart','gic')},device_tree_sha256=__import__('hashlib').sha256(tree.encode()).hexdigest())
        except (OSError,ValueError,subprocess.SubprocessError) as error:receipt['error']=str(error)
    atomic_json(output,receipt)
    return receipt
