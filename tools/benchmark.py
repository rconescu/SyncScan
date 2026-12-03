#!/usr/bin/env python3
"""Host measurements only. No baseline or target performance claim."""
import json
from pathlib import Path
import platform
import resource
import socket
import subprocess
import sys
import time
from urllib.request import urlopen

from syncscan.integrity import atomic_json
from syncscan.model import Simulator
from syncscan.package import ROOT

native = json.loads(subprocess.run([str(ROOT / "build/core_benchmark")], check=True, capture_output=True, text=True).stdout)
model = Simulator()
start = time.perf_counter()
for _ in range(1000):
    model.step()
simulation_time = time.perf_counter() - start
# Reserve a loopback ephemeral port; the short handoff is adequate for a benchmark,
# never used as an authorization primitive. A bind failure is a failed measurement.
with socket.socket() as sock:
    sock.bind(("127.0.0.1", 0))
    port = sock.getsockname()[1]
start = time.perf_counter()
process = subprocess.Popen([sys.executable, "-c", f"import sys;sys.path.insert(0,'tools');from syncscan.server import create_server;from syncscan.model import Simulator;create_server({port},Simulator()).serve_forever()"], cwd=ROOT, stdout=subprocess.DEVNULL, stderr=subprocess.PIPE)
try:
    while True:
        try:
            with urlopen(f"http://127.0.0.1:{port}/api/state", timeout=0.2) as response:
                json.load(response)
            startup = time.perf_counter() - start
            break
        except OSError:
            if process.poll() is not None or time.perf_counter() - start > 10:
                raise RuntimeError("Benchmark server failed to start")
            time.sleep(0.01)
finally:
    process.terminate()
    process.communicate(timeout=3)
rss = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss
report = {"schema_version": 1, "kind": "host-performance", "machine": platform.machine(),
    "platform": platform.platform(), "python": platform.python_version(), "build": "Release",
    "native": native, "simulation_ticks": 1000, "simulation_wall_seconds": simulation_time,
    "fresh_process_initial_http_seconds": startup, "process_peak_rss_bytes": rss if sys.platform == "darwin" else rss * 1024,
    "shared_library_bytes": next((ROOT / "build").glob("libsyncscan.*")).stat().st_size,
    "discovery_zip_bytes": (ROOT / "dist/SyncScan-discovery-0.1.0.zip").stat().st_size,
    "limitations": "One host run. OS caches not cleared. Python bridge/model overhead included. No APIM budget or before/after comparison.",
    "hardware_validated": False}
atomic_json(ROOT / "var/qa/performance.json", report)
print(json.dumps(report, indent=2))
