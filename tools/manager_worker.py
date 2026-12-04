#!/usr/bin/env python3
"""Private bundled JSON worker for the native app; never executes imported code."""
import argparse
import fcntl
import json
import os
from pathlib import Path
import shutil
import sqlite3
import sys
import signal
import subprocess

sys.path.insert(0, str(Path(__file__).resolve().parent))
from syncscan.integrity import atomic_json, unique_object
from syncscan.manager import Manager


def main():
    # GUI-launched children can inherit blocked/ignored termination signals.
    # Restore them before starting an owned server or worker.
    if hasattr(signal,'pthread_sigmask'):signal.pthread_sigmask(signal.SIG_SETMASK, [])
    signal.signal(signal.SIGTERM, signal.SIG_DFL)
    parser = argparse.ArgumentParser()
    parser.add_argument("--home", required=True, type=Path)
    parser.add_argument("--repository", type=Path)
    parser.add_argument("--job", type=Path)
    parser.add_argument("--simulator", action="store_true")
    parser.add_argument("--profile")
    parser.add_argument("--context-home",type=Path)
    parser.add_argument("--apim-only",action="store_true")
    parser.add_argument("--environment",choices=("stock","homebrew"),default="stock")
    parser.add_argument("--authorized-format")
    parser.add_argument("--qualification-image",action='store_true')
    args = parser.parse_args()
    if args.authorized_format:
        # Invoked only by the native macOS administrator authorization dialog.
        # This entry point cannot run arbitrary commands or choose a system disk.
        import sqlite3
        from syncscan.manager import valid_id
        from syncscan.manager_disks import MacDisks, guard
        if os.geteuid() != 0:
            raise ValueError("macOS administrator authorization is required")
        valid_id(args.authorized_format)
        db = sqlite3.connect((args.home / "manager.sqlite3").as_uri() + "?mode=ro", uri=True)
        db.row_factory = sqlite3.Row
        row = db.execute("SELECT body FROM plans WHERE id=?", (args.authorized_format,)).fetchone()
        if row is None:
            raise ValueError("Missing device authorization plan")
        import time
        plan = json.loads(row["body"])
        if plan.get("housekeeping_authorized") is not True or not plan["needs_format"] or time.time() > plan["expires"]:
            raise ValueError("Formatting authorization is unavailable or expired")
        manager = Manager.__new__(Manager)
        manager.home = args.home
        class ReadOnlyStore:
            def __init__(self,db):self.db=db
            def setting(self,key,default=None):
                row=self.db.execute('SELECT value FROM settings WHERE key=?',(key,)).fetchone()
                return json.loads(row[0]) if row else default
        manager.store = ReadOnlyStore(db)
        manager.disks = MacDisks()
        disk = manager.disks.snapshot(plan["device"])
        guard(disk, plan["fingerprint"])
        manager.protect_results(disk)
        manager.disks.format(plan["device"], plan["fingerprint"],plan.get('filesystem','FAT32'))
        print(json.dumps({"ok": True, "plan": plan["id"], "formatted": True}))
        return 0
    if args.simulator:
        from syncscan.model import Simulator
        from syncscan.server import create_server
        manager = Manager(args.home, args.repository)
        source=Manager(args.context_home) if args.context_home else manager
        try:
            context=source.simulation_context(args.profile)
            if args.profile and context is None:raise ValueError('This vehicle has no saved radio scan. Select Reference fixtures explicitly to use synthetic data.')
        finally:
            if source is not manager:source.store.close()
        suffix=('/'+args.profile) if args.profile else ''
        if args.apim_only:
            from syncscan.apim_simulation import APIMSimulator
            model=APIMSimulator(args.home/("apim-simulator/"+args.environment+suffix),target_context=context,environment=args.environment)
        else:model=Simulator(args.home / ('simulator'+suffix+'/state.json'), target_context=context)
        server = create_server(0, model)
        print(json.dumps({"url": f"http://127.0.0.1:{server.server_port}"}), flush=True)
        def stop(_signal, _frame):raise SystemExit(0)
        signal.signal(signal.SIGTERM,stop)
        signal.signal(signal.SIGINT,stop)
        # Parent-death pipe: EOF means the owning native session exited, even
        # after a crash. No polling or orphaned loopback server is required.
        if os.environ.get('SYNCSCAN_OWNED_SESSION')=='1':
            import threading
            def lifetime():
                while os.read(0,4096):pass
                os.kill(os.getpid(),signal.SIGTERM)
            threading.Thread(target=lifetime,daemon=True).start()
        try:server.serve_forever()
        finally:
            server.server_close();model.close();manager.store.close()
        return 0
    owned_request=os.environ.get('SYNCSCAN_OWNED_REQUEST')=='1'
    raw = sys.stdin.buffer.readline(1_048_577) if owned_request else sys.stdin.buffer.read(1_048_577)
    if len(raw) > 1_048_576:
        raise ValueError("Manager request exceeds limit")
    request = json.loads(raw, object_pairs_hook=unique_object)
    if not isinstance(request, dict) or not isinstance(request.get("action"), str):
        raise ValueError("Invalid Manager request")
    if owned_request:
        import threading
        def request_lifetime():
            while os.read(0,4096):pass
            os.kill(os.getpid(),signal.SIGTERM)
        threading.Thread(target=request_lifetime,daemon=True).start()
    def progress(completed, total, activity):
        if args.job:
            atomic_json(args.job, {"completed": completed, "total": total, "activity": activity})
    action = request["action"]
    args.home.mkdir(parents=True, exist_ok=True)
    # Agent and GUI share one event-driven import/preparation coordinator lock.
    # The independent ARM lab has its own process lock and cache locks. Holding
    # the USB coordinator throughout a guest run would block normal Mac use.
    coordinates_usb = action not in ("state", "lab-report", "lab-qualify", "simulation-profiles", "simulation-select", "simulation-context")
    lock = args.home / "operation.lock"
    with lock.open("a+") as stream:
        if coordinates_usb:
            fcntl.flock(stream, fcntl.LOCK_EX)
        manager = Manager(args.home, args.repository, progress=progress)
        if args.qualification_image:
            from syncscan.qualification_disks import QualificationDisks
            manager.disks=QualificationDisks(args.home)
        if coordinates_usb:
            # Owning the coordinator lock proves no copy worker is still active.
            with manager.store.db:
                manager.store.db.execute("UPDATE preparations SET state='interrupted' WHERE state='preparing'")
        if action == "preparation-target" and set(request)=={"action","plan"}:
            from syncscan.manager_disks import guard
            from syncscan.manager import valid_id
            import time
            valid_id(request['plan'])
            row=manager.store.db.execute('SELECT body FROM plans WHERE id=?',(request['plan'],)).fetchone()
            if row is None:raise ValueError('Preparation authorization is missing')
            plan=json.loads(row['body'])
            if time.time()>plan['expires']:raise ValueError('Preparation confirmation expired')
            result=manager.disks.snapshot(plan['device']);guard(result,plan['fingerprint']);manager.protect_results(result)
        elif action == "state":
            result = manager.state()
        elif action == "simulation-profiles" and set(request)=={'action'}:
            imported={r['profile'] for r in manager.store.setting('ford-scans',[])}|{r['profile'] for r in manager.store.rows('imports')}
            choices=[{**p,'has_context':p['id'] in imported} for p in manager.profiles()]
            selected=manager.store.setting('simulator-profile',None)
            result={'profiles':choices,'selected':selected if selected is not None else (manager.store.setting('ford-scans',[{}]) or [{}])[0].get('profile','')}
        elif action == 'simulation-select' and set(request)=={'action','profile'}:
            if request['profile']!='':manager.profile(request['profile'])
            manager.store.set_setting('simulator-profile',request['profile']);result={'selected':request['profile']}
        elif action == 'simulation-context' and set(request)=={'action','profile'}:
            result=manager.simulation_context(request['profile'])
            if result is None:raise ValueError('Scan this vehicle first, or select reference data.')
        elif action == "refresh":
            imported = manager.auto_import()
            result = {"state": manager.state(), "detected_imports": imported, "provider_imports":manager.import_provider_downloads()}
        elif action == "plan" and set(request) in ({"action", "device", "profile","housekeeping_authorized"},{"action","device","profile","housekeeping_authorized","kind"}):
            result = manager.plan(request["device"], request["profile"],request["housekeeping_authorized"],request.get("kind","discovery"))
        elif action == "prepare" and set(request) == {"action", "plan", "erase_authorized", "already_formatted", "housekeeping_authorized"}:
            result = manager.prepare(request["plan"], request["erase_authorized"], request["already_formatted"],request["housekeeping_authorized"])
        elif action in ('lab-report','lab-qualify') and set(request) in ({'action'},{'action','profile','memory_mib','cpus'}):
            if (action=='lab-report' and set(request)!={'action'}) or (action=='lab-qualify' and set(request)!={'action','profile','memory_mib','cpus'}):raise ValueError('Invalid Lab fields')
            from syncscan.native_lab import NativeLab
            lab=NativeLab(manager.home,progress)
            try:result=lab.report() if action=='lab-report' else lab.qualify(request['profile'],request['memory_mib'],request['cpus'])
            finally:lab.close()
        elif action in ('qualification-report','qualification-run') and set(request)==({'action'} if action=='qualification-report' else {'action','memory_mib','cpus'}):
            from syncscan.qualification import QualificationCenter
            center=QualificationCenter(manager.home,manager.repository,progress)
            try:result=center.report() if action=='qualification-report' else center.run(request['memory_mib'],request['cpus'])
            finally:center.close()
        elif action=='factory-report' and set(request)=={'action','profile'}:
            manager.profile(request['profile'])
            from syncscan.factory_provider import FactoryProvider
            result=FactoryProvider(manager.home).report(request['profile'])
        elif action=='factory-import' and set(request)=={'action','profile','file','source'}:
            manager.profile(request['profile'])
            from syncscan.factory_provider import FactoryProvider
            result=FactoryProvider(manager.home).import_file(request['profile'],request['file'],request['source'])
        elif action=='cache-report' and set(request)=={'action'}:
            from syncscan.cache_maintenance import audit
            result=audit(manager.home)
        elif action=='offline-plan' and set(request)=={'action','profile','category'}:
            manager.profile(request['profile'])
            from syncscan.offline_deployment import plan
            result=plan(manager.home,request['profile'],request['category'])
        elif action == "digital-twin-report" and set(request)=={"action"}:
            result=manager.digital_twin_report()
        elif action in ("digital-twin-build","packages-acquire") and set(request)=={"action","profile","environment"}:
            result=manager.digital_twin_build(request['profile'],request['environment'],acquire=action=='packages-acquire')
        elif action == "packages-import" and set(request)=={"action","file"}:
            result=manager.package_import(request['file'])
        elif action == "interrogator-import" and set(request)=={"action","file","profile","environment"}:
            try:result=manager.interrogator_import(request['file'],request['profile'],request['environment'])
            except (OSError,ValueError) as error:
                review=manager.ford_review(Path(request['file']).parent,error,source=request['file'])
                message=str(error) if 'vehicle' in str(error).lower() else ('This scan could not be imported. Its original is saved on this Mac. Open Import results to review it.' if review['source_archived'] else 'This scan could not be opened. Keep the USB connected and try Import results again.')
                raise ValueError(message) from error
        elif action == "ford-saved-import" and set(request)=={"action","id","profile"}:
            result=manager.import_saved_ford_scan(request['id'],request['profile'])
        elif action == "knowledge-report" and set(request)=={"action","query","platform","module","hardware","firmware"}:
            result=manager.knowledge_report(**{k:v for k,v in request.items() if k!='action'})
        elif action == "knowledge-build" and set(request)=={"action","profile","deployment"}:
            result=manager.knowledge_build(request['profile'],request['deployment'])
        elif action == "knowledge-import" and set(request)=={"action","file","source"}:
            result=manager.knowledge_import(request['file'],request['source'])
        elif action == "assurance-report" and set(request)=={"action"}:
            result=manager.assurance_report()
        elif action == "rescue-plan" and set(request)=={"action","profile"}:
            result=manager.rescue_plan(request["profile"])
        elif action == "profile" and set(request) == {"action", "name", "model"}:
            result = manager.save_profile(request["name"], request["model"])
        elif action == "vehicle-onboard" and set(request)=={"action","profile","vin","authorized"}:
            result=manager.vehicle_onboarding(request['profile'],request['vin'],request['authorized'])
        elif action == "vehicle-onboarding-report" and set(request)=={"action","profile"}:
            result=manager.vehicle_onboarding(request['profile'])
        elif action == "build-products" and set(request) == {"action"}:
            import subprocess
            script = manager.repository / "tools/build_products.py" if manager.repository else None
            if script is None or not (manager.repository / ".git").exists() or not script.is_file():
                raise ValueError("The canonical development checkout is unavailable")
            completed = subprocess.run([sys.executable, str(script), "--portable"], cwd=manager.repository, capture_output=True, text=True, timeout=180)
            if completed.returncode:
                raise ValueError("Portable build stopped: " + completed.stderr[-3000:])
            result = json.loads(completed.stdout)
            manager.store.event("Portable application products built", "Host builds and smoke tests only; QNX and hardware qualification remain pending")
        elif action == "emulation-probe" and set(request) == {"action"}:
            from syncscan.emulation import probe_virtual_can, probe_sabrelite
            result = probe_virtual_can(manager.home / "reports/emulation-probe.json")
            result["sabrelite"]=probe_sabrelite(manager.home/"reports/sabrelite-probe.json")
            manager.store.event("Emulation environment inspected", result["status"] + "; no QNX image or APIM was executed")
        elif action == "verify":
            from syncscan.native import Native
            core = Native()
            result = {"runtime": sys.version.split()[0], "architecture": os.uname().machine,
                      "native_decode": core.decode([0x41, 0x0c, 0x1a, 0xf8]),
                      "qemu": next((str(p) for p in (Path("/opt/local/bin/qemu-system-arm"), Path("/opt/homebrew/bin/qemu-system-arm")) if p.is_file()), None),
                      "qnx_compiler": shutil.which("qcc"), "target_runtime_executed": False}
        elif action == "compare" and set(request) == {"action", "factory", "current", "vin"}:
            from syncscan.asbuilt import compare
            output = manager.home / "reports/asbuilt-comparison.json"
            result = compare(request["factory"], request["current"], request["vin"], output)
            manager.store.event("Offline configuration comparison created", "VIN association checked; no restoration command was issued")
        elif action == "replay" and set(request) == {"action", "file"}:
            from syncscan.capture import replay_file
            result = replay_file(request["file"], manager.home / "reports/receive-replay.json")
            manager.store.event("Receive recording replayed", "Offline sensor payloads only; no vehicle requests")
        elif action == "handoff":
            path=manager.handoff_path()
            result = {"path": str(path) if path else None, "available": path is not None}
        else:
            raise ValueError("Unknown Manager action or unexpected fields")
    print(json.dumps({"ok": True, "result": result}, allow_nan=False))
    return 0


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except (OSError, ValueError, KeyError, TypeError, RuntimeError, sqlite3.Error, subprocess.SubprocessError) as error:
        print(json.dumps({"ok": False, "error": str(error)}))
        raise SystemExit(1)
