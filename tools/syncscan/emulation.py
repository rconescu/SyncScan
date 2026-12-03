"""Read-only host emulation feasibility receipt, no firmware acquisition."""
import shutil
import subprocess
from .integrity import atomic_json


def inspect(output):
    qemu = shutil.which("qemu-system-arm")
    receipt = {"schema_version": 1, "kind": "emulation-feasibility", "qemu": qemu,
        "target_os": "unknown until physical discovery", "target_architecture": "unknown until physical discovery",
        "qnx_compiler": shutil.which("qcc"), "actual_target_binary_executed": False,
        "full_apim_emulation": "unimplemented; requires board, VIP/CIP and peripheral evidence",
        "runtime_blocker": "No licensed matching QNX runtime or compiler supplied", "machines": []}
    if qemu:
        receipt["qemu_version"] = subprocess.run([qemu, "--version"], check=True, text=True, capture_output=True, timeout=10).stdout.splitlines()[0]
        machines = subprocess.run([qemu, "-machine", "help"], check=True, text=True, capture_output=True, timeout=10).stdout
        receipt["machines"] = [line for line in machines.splitlines() if line.split() and line.split()[0] in ("sabrelite", "virt", "vexpress-a9", "vexpress-a15")]
    atomic_json(output, receipt)
    print(output)
