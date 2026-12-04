#!/usr/bin/env python3
"""Source-bound Mac companion qualification; never qualifies vehicle hardware."""
import hashlib
import json
from pathlib import Path
import subprocess
import sys
import tempfile

from qualify import inputs
from syncscan.integrity import atomic_json
from syncscan.package import ROOT


def main():
    before = inputs()
    checks = []
    app = Path("/Applications/SyncScan Manager.app")
    if not app.parent.is_dir() or not app.parent.stat().st_mode & 0o200:
        app = Path.home() / "Applications/SyncScan Manager.app"
    resources = app / "Contents/Resources"
    worker = [str(resources / "runtime/python/bin/python3"), "-I", "-B", str(resources / "engine/tools/manager_worker.py")]
    try:
        for args in (["/usr/bin/xcrun", "swift", "test", "--package-path", "manager"],
                     [sys.executable, "tools/build_manager.py", "--product", "all", "--install"],
                     ["/usr/bin/codesign", "--verify", "--deep", "--strict", str(app)],
                     ["/usr/bin/codesign", "--verify", "--strict", str(app / "Contents/Library/LoginItems/SyncScan Import Agent.app")]):
            print("Running:", " ".join(args), flush=True)
            result = subprocess.run(args, cwd=ROOT, capture_output=True, text=True, timeout=600)
            checks.append({"command": args, "exit_code": result.returncode, "stdout": result.stdout.replace(str(ROOT), "<repository>"), "stderr": result.stderr.replace(str(ROOT), "<repository>")})
            print((result.stdout + result.stderr)[-2500:], flush=True)
            if result.returncode:
                raise RuntimeError("Manager qualification command failed")
        simulator = app.parent / "SYNC 3 Simulator.app"
        subprocess.run(["/usr/bin/codesign", "--verify", "--deep", "--strict", str(simulator)], check=True, capture_output=True)
        checks.append({"check": "standalone-simulator-signature", "exit_code": 0, "application": str(simulator)})
        sim_resources = simulator / "Contents/Resources"
        sim_manifest = json.loads((sim_resources / "components.json").read_text())
        for relative, expected in sim_manifest.items():
            if hashlib.sha256((sim_resources / relative).read_bytes()).hexdigest() != expected:
                raise ValueError("Standalone simulator component integrity failed")
        checks.append({"check": "standalone-simulator-components", "count": len(sim_manifest), "exit_code": 0})
        if any((sim_resources/p).exists() for p in ("runtime","engine","SyncScan Native.app")):
            raise ValueError("Legacy simulation resources remain in the radio product")
        receipt=json.loads((sim_resources/"source-receipt.json").read_text())
        if not receipt["source_sha256"] or any(hashlib.sha256((ROOT/p).read_bytes()).hexdigest()!=h for p,h in receipt["source_sha256"].items()):
            raise ValueError("Installed radio source identity mismatch")
        linked=subprocess.check_output(["/usr/bin/otool","-L",str(simulator/"Contents/MacOS/SyncScanSimulator")],text=True)
        if "WebKit" in linked: raise ValueError("Radio product links the discarded browser interface")
        checks.append({"check":"native-radio-only-product","exit_code":0,"browser_or_Python_runtime":False,"QNX_booted":False,"factory_SYNC_booted":False})
        manifest = json.loads((resources / "components.json").read_text())
        for relative, expected in manifest.items():
            if hashlib.sha256((resources / relative).read_bytes()).hexdigest() != expected:
                raise ValueError("Installed component failed integrity: " + relative)
        checks.append({"check": "installed-component-sha256", "count": len(manifest), "exit_code": 0})
        for product_resources in (resources,):
            product_manifest = json.loads((product_resources / "engine/build/products.json").read_text())
            for binary in product_manifest["products"].values():
                if hashlib.sha256((product_resources / binary["path"]).read_bytes()).hexdigest() != binary["sha256"]:
                    raise ValueError("Final signed portable product identity differs")
            args = ["--scenario", "driving", "--steps", "10", "--menu", "Gauges"]
            target = json.loads(subprocess.check_output([str(product_resources / "engine/build/syncscan_app"), "--simulate", *args], timeout=10))
            sim = json.loads(subprocess.check_output([str(product_resources / "engine/build/syncscan_simulator"), *args], timeout=10))
            if target != sim or target["engine"] != "shared-C99":
                raise ValueError("Packaged products do not share application behavior")
            checks.append({"check": "installed-portable-products-share-engine", "resources": str(product_resources), "exit_code": 0})
        with tempfile.TemporaryDirectory(prefix="syncscan-bundled-worker-") as temporary:
            for action in ("state", "verify", "refresh", "assurance-report", "lab-report"):
                result = subprocess.run(worker + ["--home", temporary], input=json.dumps({"action": action}), text=True, capture_output=True, check=True, timeout=60)
                response = json.loads(result.stdout)
                if response.get("ok") is not True:
                    raise ValueError("Bundled worker action failed")
                if action == "verify" and (response["result"]["architecture"] != "arm64" or response["result"]["native_decode"] != 1726):
                    raise ValueError("Bundled architecture/native decoder check failed")
                checks.append({"check": "installed-worker-" + action, "exit_code": 0, "result": response["result"] if action == "verify" else "isolated state and JSON lifecycle passed"})
        with tempfile.TemporaryDirectory(prefix='syncscan-twin-worker-') as temporary:
            def request(value):
                run=subprocess.run(worker+['--home',temporary],input=json.dumps(value),text=True,capture_output=True,check=True,timeout=60)
                response=json.loads(run.stdout)
                if response.get('ok') is not True:raise ValueError('Bundled Twin lifecycle failed')
                return response['result']
            profile=request({'action':'profile','name':'Qualification fixture','model':'Generic simulated APIM'})[0]['id']
            for environment in ('stock','homebrew'):
                twin=request({'action':'digital-twin-build','profile':profile,'environment':environment})
                if twin['deployment_ready'] or twin['headless_qualification']['result']!='passed':raise ValueError('Bundled APIM-only scope/fidelity failed')
            knowledge=request({'action':'knowledge-report','query':'','platform':'','module':'','hardware':'','firmware':''})
            if knowledge['statistics']['unique_definitions']!=316 or knowledge['statistics']['hardware_qualified']!=0:raise ValueError('Bundled knowledge qualification counts invalid')
            compact=request({'action':'knowledge-build','profile':profile,'deployment':True})
            if compact['definition_count']!=0:raise ValueError('Unqualified knowledge leaked into compact deployment')
            checks.append({'check':'installed-twin-stock-homebrew-and-knowledge','exit_code':0,'real_definitions':316,'research_notes':18,'qualified_compact_definitions':0,'external_ecu_requests':0})
        for name in ("SyncScan Manager.app","SYNC 3 Simulator.app"):
            budget=json.loads((ROOT/"dist"/(name+".budget.json")).read_text())
            if budget["apparent_installed_bytes"]>budget["ceiling_bytes"]:raise ValueError("Native bundle storage regression")
            checks.append({"check":"native-bundle-storage-budget","exit_code":0,"measurement":budget})
        agent = app / "Contents/Library/LoginItems/SyncScan Import Agent.app/Contents/MacOS/SyncScanAgent"
        process = subprocess.Popen([str(agent)], stdout=subprocess.PIPE, stderr=subprocess.PIPE)
        try:
            process.communicate(timeout=3)
            raise RuntimeError("Background agent exited before its event loop was stopped")
        except subprocess.TimeoutExpired:
            process.terminate()
            _, errors = process.communicate(timeout=10)
            checks.append({"check": "optional-agent-start-and-owned-stop", "exit_code": 0, "process_exit": process.returncode, "stderr": errors.decode(errors="replace"), "login_item_enabled": False})
    except (OSError, ValueError, RuntimeError, subprocess.SubprocessError) as error:
        checks.append({"check": "qualification-error", "exit_code": 1, "error": str(error)})
    stable = before == inputs()
    receipt = {"schema_version": 1, "kind": "native-manager-host-qualification", "source_sha256": before,
               "sources_unchanged_during_checks": stable, "checks": checks,
               "result": "passed" if stable and all(c["exit_code"] == 0 for c in checks) else "failed",
               "installed_application": str(app), "installed_simulator": str(app.parent / "SYNC 3 Simulator.app"), "hardware_validated": False,
               "owner_usb_formatted": False, "login_item_enabled_by_qualification": False,
               "sync_screen_qualification": "documented mechanism; physical APIM qualification pending"}
    atomic_json(ROOT / "docs/manager-verification.json", receipt)
    print("Manager qualification:", receipt["result"], flush=True)
    return 0 if receipt["result"] == "passed" else 1


if __name__ == "__main__":
    raise SystemExit(main())
