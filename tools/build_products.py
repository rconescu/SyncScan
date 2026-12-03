#!/usr/bin/env python3
"""Build all portable product targets with a host compiler; no QNX claim."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys

from generate_catalog import generate

ROOT = Path(__file__).resolve().parents[1]
CORE = ["core/src/offline.c", "core/src/protocol.c", "core/src/safety.c", "core/src/transport.c",
        "core/src/runtime.c", "core/src/diagnostics.c", "core/src/obdlink.c", "core/src/assurance.c", "core/src/security.c", "core/src/application.c", "platforms/simulation/virtual_vehicle.c"]
PLATFORM = ["platforms/portable/endurance.c", "platforms/portable/platform.c", "platforms/portable/runner.c", "platforms/qnx/platform.c"]


def build_portable(destination=None):
    destination = Path(destination or ROOT / "build/portable").resolve()
    destination.mkdir(parents=True, exist_ok=True)
    catalog = generate(destination / "catalog.c")
    compiler = ["/usr/bin/xcrun", "clang"] if sys.platform == "darwin" else [shutil.which("cc") or "cc"]
    flags = ["-std=c99", "-O2", "-Wall", "-Wextra", "-Wpedantic", "-Werror", "-I", str(ROOT / "core/include"), "-I", str(ROOT / "platforms/simulation")]
    def compile(extra, output, shared=False):
        args = compiler + flags + (["-dynamiclib"] if shared and sys.platform == "darwin" else ["-shared", "-fPIC"] if shared else []) + [str(ROOT / p) for p in CORE + extra] + [str(catalog), "-o", str(output)]
        result = subprocess.run(args, capture_output=True, text=True, timeout=120)
        if result.returncode:
            raise RuntimeError("Native compilation stopped: " + result.stderr[-4000:])
    library = destination / ("libsyncscan.dylib" if sys.platform == "darwin" else "libsyncscan.so")
    compile([], library, shared=True)
    products = {}
    for name, entry in (("syncscan_app", "apps/syncscan/main.c"), ("syncscan_simulator", "apps/simulator/main.c")):
        binary = destination / name; compile(PLATFORM + [entry], binary)
        result = subprocess.run([str(binary), "--snapshot"], check=True, capture_output=True, text=True, timeout=10)
        state = json.loads(result.stdout)
        if state["hardware_validated"] is not False or state["live_execution"] is not False:
            raise ValueError("Portable build unexpectedly claims live qualification")
        products[name] = {"path": str(binary), "sha256": hashlib.sha256(binary.read_bytes()).hexdigest(), "simulated": state["simulated"], "menus": state["menus"]}
    paths = CORE + PLATFORM + ["apps/syncscan/main.c", "apps/simulator/main.c", "data/application.json", "data/knowledge.json", "tools/generate_catalog.py"]
    paths += [str(p.relative_to(ROOT)) for p in (ROOT / "core/include").rglob("*.h")]
    paths += ["platforms/simulation/virtual_vehicle.h", "tools/build_products.py"]
    receipt = {"schema_version": 1, "kind": "portable-product-build", "host": os.uname().machine,
               "compiler": compiler, "source_sha256": {p: hashlib.sha256((ROOT / p).read_bytes()).hexdigest() for p in sorted(paths)},
               "products": products, "qnx_build": False, "hardware_validated": False}
    (destination / "products.json").write_text(json.dumps(receipt, indent=2, sort_keys=True)+"\n")
    return receipt


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--portable", action="store_true", help="Build C targets only")
    parser.add_argument("--install", action="store_true", help="Install native Mac products")
    args = parser.parse_args()
    result = build_portable()
    if not args.portable:
        command = [sys.executable, str(ROOT / "tools/build_manager.py"), "--product", "all"]
        if args.install: command.append("--install")
        subprocess.run(command, check=True)
    print(json.dumps(result, sort_keys=True))
