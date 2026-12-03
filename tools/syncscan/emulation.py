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
    receipt = {"schema_version": 1, "kind": "emulation-feasibility", "qemu": qemu,
        "target_os": "unknown until physical discovery", "target_architecture": "unknown until physical discovery",
        "qnx_compiler": shutil.which("qcc"), "actual_target_binary_executed": False,
        "full_apim_emulation": "unimplemented; requires board, VIP/CIP and peripheral evidence",
        "runtime_blocker": "No licensed matching QNX runtime or compiler supplied", "machines": []}
    receipt["fidelity_levels"] = {"application_simulation": "shared production engine with virtual ECU routing", "matching_qnx_runtime": "not executed", "partial_apim_hardware": "unimplemented", "full_apim_hardware": "unimplemented", "physical_hardware": "not qualified"}
    if qemu:
        receipt["qemu_version"] = subprocess.run([qemu, "--version"], check=True, text=True, capture_output=True, timeout=10).stdout.splitlines()[0]
        machines = subprocess.run([qemu, "-machine", "help"], check=True, text=True, capture_output=True, timeout=10).stdout
        receipt["machines"] = [line for line in machines.splitlines() if line.split() and line.split()[0] in ("sabrelite", "virt", "vexpress-a9", "vexpress-a15")]
    atomic_json(output, receipt)
    print(output)
