#!/usr/bin/env python3
"""Write actual, source-bound host qualification receipts. Never qualifies hardware."""
import argparse
import hashlib
import json
from pathlib import Path
import re
import subprocess
import sys

from syncscan.integrity import atomic_json
from syncscan.package import ROOT


def inputs():
    paths = {ROOT / name for name in ("CMakeLists.txt", "AGENTS.md", "README.md", "Start Simulator.command", "Start USB Import.command", "docs/USB-GUIDE.md", ".github/workflows/check.yml")}
    for folder in ("core", "cmake", "data", "discovery", "simulator", "tools", "tests", "manager", "apps", "platforms", "assets", "emulation"):
        for path in (ROOT / folder).rglob("*"):
            if path.is_file() and not {"__pycache__", ".build", ".swiftpm"}.intersection(path.parts):
                paths.add(path)
    return {str(path.relative_to(ROOT)): hashlib.sha256(path.read_bytes()).hexdigest() for path in sorted(paths)}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--browser", action="store_true")
    parser.add_argument("--sanitizers", action="store_true")
    args = parser.parse_args()
    commands = [["sh", "tools/check.sh"]]
    if args.sanitizers:
        commands += [["cmake", "-S", ".", "-B", "build-sanitized", "-DSYNCSCAN_SANITIZERS=ON", "-DCMAKE_BUILD_TYPE=Debug"],
                     ["cmake", "--build", "build-sanitized"], ["ctest", "--test-dir", "build-sanitized", "--output-on-failure"]]
    if args.browser:
        commands += [["node", "tests/ui.cjs"]]
    commands += [[sys.executable, "tools/benchmark.py"]]
    before = inputs()
    results = []
    for command in commands:
        print("Running:", " ".join(command), flush=True)
        result = subprocess.run(command, cwd=ROOT, capture_output=True, text=True, timeout=1800)
        stdout = result.stdout.replace(str(ROOT), "<repository>")
        stderr = result.stderr.replace(str(ROOT), "<repository>")
        results.append({"command": command, "exit_code": result.returncode, "stdout": stdout, "stderr": stderr})
        print(stdout[-2000:] + stderr[-1500:], flush=True)
        if result.returncode:
            break
    stable = before == inputs()
    package = ROOT / "dist/SyncScan-discovery-0.1.0.zip"
    output = {
        "schema_version": 1, "kind": "host-qualification", "source_sha256": before,
        "git_head_at_run": subprocess.run(["git", "rev-parse", "HEAD"], cwd=ROOT, check=True, capture_output=True, text=True).stdout.strip(),
        "source_revision_method": "SHA-256 build/test/package input manifest; Git HEAD may precede uncommitted work",
        "sources_unchanged_during_checks": stable, "checks": results,
        "result": "passed" if stable and len(results) == len(commands) and all(r["exit_code"] == 0 for r in results) else "failed",
        "hardware_validated": False, "target_binary_executed": False, "remote_ci_executed": False,
    }
    combined = "\n".join(r["stdout"] + r["stderr"] for r in results)
    count = re.search(r"Ran (\d+) tests", combined)
    output["python_tests"] = int(count[1]) if count else None
    count = re.search(r"(\d+) browser checks passed", combined)
    output["browser_checks"] = int(count[1]) if count else None
    if package.is_file():
        output["discovery_package"] = {"path": str(package.relative_to(ROOT)), "bytes": package.stat().st_size,
                                       "sha256": hashlib.sha256(package.read_bytes()).hexdigest()}
    perf = ROOT / "var/qa/performance.json"
    if perf.is_file() and results[-1]["command"][-1] == "tools/benchmark.py" and results[-1]["exit_code"] == 0:
        output["host_measurement"] = json.loads(perf.read_text())
    resources=ROOT/"var/qa/resource-budget.json"
    if resources.is_file():output["resource_budget"]=json.loads(resources.read_text())
    atomic_json(ROOT / "docs/verification.json", output)
    print(f"Qualification {output['result']}: docs/verification.json", flush=True)
    return 0 if output["result"] == "passed" else 1


if __name__ == "__main__":
    raise SystemExit(main())
