import copy
import hashlib
import json
import os
import re
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import time
import unittest
from unittest.mock import patch
import uuid

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))
from syncscan.discovery import validate_run, ingest
from syncscan.integrity import cksum, read_json
from syncscan.manager import Manager
from syncscan.manager_disks import DiskError, MacDisks, guard, prepare
from syncscan.manager_package import payload
from syncscan.package import ROOT


def fixture_v2(base, identifiers=None, graphics=True, break_integrity=False, df_script=None, expected_code=None, transform=None, inventory=False, volume=None, shell='sh'):
    base = Path(base).resolve()
    base.mkdir(parents=True, exist_ok=True)
    usb = (Path(volume) if volume else base / 'USB') / 'SyncMyMod'
    ram = base / "RAM"
    bins = base / "bin"
    usb.mkdir(parents=True, exist_ok=bool(volume))
    ram.mkdir(); bins.mkdir()
    files, manifest = payload(*(identifiers or (str(uuid.uuid4()),)), inventory=inventory)
    (ram / "identity").write_text("\n".join(manifest[k] for k in ("collection_id","package_id","profile_id"))+"\n")
    for name, raw in files.items():
        path = usb.parent / name
        path.parent.mkdir(parents=True, exist_ok=True)
        if volume:
            if path.read_bytes() != raw: raise AssertionError('Prepared production package differs from fixture identity')
        else: path.write_bytes(raw)
    scripts = {
        "uname": '#!/bin/sh\ncase "$1" in -s) echo QNX;; -r) echo 6.5.0;; -m) echo armle-v7;; *) echo fixture-build;; esac\n',
        "pidin": '#!/bin/sh\necho VS_CANShadow\n', "ls": '#!/bin/sh\nprintf "%s\\n" libNS_CoreUnified.so libQtCore.so can0\n',
        "df": '#!/bin/sh\nif [ "$#" -eq 2 ]; then printf "fixture-usb 65536 100 65436 %s\\n" "${2%/SyncMyMod}"; else printf "fixture-ram 1024 100 924 /fs/tmpfs\\nfixture-data 1024 100 924 /fs/rwdata\\n"; fi\n' , "sync": '#!/bin/sh\nexit 0\n'
    }
    if df_script is not None:
        scripts["df"] = df_script
    if graphics:
        scripts["instutility"] = '#!/bin/sh\nexec sleep 100\n'
        scripts["utserviceutility"] = '#!/bin/sh\ncp "$2" "' + str(ram / "observed-notification.txt") + '"\n'
    for name, text in scripts.items():
        path = bins / name; path.write_text(text); path.chmod(0o755)
    version = base / "Version.inf"; version.write_text("Version=3.4\nVIN=PRIVATE-NOT-COLLECTED\n")
    prereq = base / "mods_tools.txt"; prereq.write_text("FMODS_TOOLS_3.3\nPRIVATE=NOT-COLLECTED\n")
    mods = base / "installed_mods.txt"; mods.write_text("CUSTOM_APPS_LOADER_1.3\n")
    script = (usb / "collector.sh").read_text()
    script = script.replace('PATH=/proc/boot:/bin:/usr/bin:/sbin:/usr/sbin:/fs/rwdata/dev', f'PATH="{bins}:/usr/bin:/bin"')
    script = script.replace('/fs/usb[0-9]/SyncMyMod)', f'"{usb}")')
    script = script.replace('/fs/tmpfs/status', str(ram / "status"))
    script = script.replace('/fs/mp/Version.inf', str(version)).replace('/fs/rwdata/dev/mods_tools.txt', str(prereq)).replace('/fs/mp/etc/installed_mods.txt', str(mods))
    if transform is not None:
        script = transform(script)
    if break_integrity:
        script = script.replace('while read crc bytes path; do', 'printf corrupt >> "$OUT/probes/os.txt"\nwhile read crc bytes path; do')
    (ram / "collector.sh").write_text(script)
    (ram / "finish.sh").write_bytes((usb / "finish.sh").read_bytes())
    wrapper = base / "launcher.sh"
    wrapper.write_text(f'#!/bin/sh\n{shell} "{ram / "collector.sh"}" "{usb}" "$$" "{ram}"\n')
    proc = subprocess.Popen([shell, str(wrapper)], stdout=subprocess.PIPE, stderr=subprocess.PIPE)
    stdout, stderr = proc.communicate(timeout=40)
    if proc.returncode != (expected_code if expected_code is not None else (1 if break_integrity else 0)):
        raise AssertionError((proc.returncode, stdout, stderr))
    if graphics:
        deadline = time.monotonic() + 8
        while not (ram / "observed-notification.txt").exists() and time.monotonic() < deadline:
            time.sleep(0.1)
        if not (ram / "observed-notification.txt").exists():
            raise AssertionError("RAM completion notification did not arrive after launcher exit")
    return usb / "SyncScan-results/run-001", manifest, ram


class FakeDisks:
    def __init__(self, root, filesystem="msdos"):
        self.root = Path(root).resolve(); self.root.mkdir(parents=True, exist_ok=True)
        self.calls = []; self.ejected = False; self.fail_format = False; self.fail_eject = False
        self.disk = {"device": "disk99", "registry_id": 10099, "tree_path": "IOService:/fixtureUSB", "capacity": 64_000_000,
                     "media_name": "Fixture USB", "protocol": "USB", "internal": False, "physical": True,
                     "writable": True, "ejectable": True, "protected": False, "inventory_complete": True,
                     "scheme": "FDisk_partition_scheme", "volumes": [{"device": "disk99s1", "name": "Fixture USB", "mount": str(self.root), "filesystem": filesystem, "fat32": filesystem == "msdos", "free": 32_000_000, "uuid": "fixture-volume", "writable": True}]}
    def snapshot(self, device):
        if self.ejected: raise DiskError("USB removed")
        return copy.deepcopy(self.disk)
    def list(self):
        if self.ejected: return []
        item = self.snapshot("disk99"); item["eligible"] = True; item["fingerprint"] = guard(item)
        return [item]
    def format(self, device, expected, filesystem="FAT32"):
        guard(self.snapshot(device), expected); self.calls.append("format")
        if self.fail_format: raise DiskError("Formatting failed")
        for path in self.root.iterdir():
            if path.is_dir(): shutil.rmtree(path)
            else: path.unlink()
        self.disk["volumes"][0]["filesystem"] = "exfat" if filesystem == "ExFAT" else "msdos"
        self.disk["volumes"][0]["fat32"] = filesystem == "FAT32"
    def flush(self): self.calls.append("flush")
    def eject(self, device, expected):
        guard(self.snapshot(device), expected); self.calls.append("eject")
        if self.fail_eject: raise DiskError("Safe ejection failed")
        self.ejected = True


class DiskPolicyTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory(); self.base = Path(self.tmp.name).resolve()
        self.disks = FakeDisks(self.base / "USB")
    def tearDown(self): self.tmp.cleanup()
    def test_reject_internal_system_virtual_and_unknown(self):
        for field, value in (("internal", True), ("internal", None), ("protected", True), ("physical", False), ("protocol", "Apple Fabric"), ("ejectable", False), ("writable", False), ("inventory_complete", False), ("device", "disk0s2"), ("registry_id", None)):
            disk = copy.deepcopy(self.disks.disk); disk[field] = value
            with self.subTest(field=field), self.assertRaises(DiskError): guard(disk)
    def test_identity_changes_fail_closed(self):
        identity = guard(self.disks.disk)
        for key in ("registry_id", "capacity", "tree_path", "media_name"):
            disk = copy.deepcopy(self.disks.disk)
            disk[key] = disk[key] + 1 if isinstance(disk[key], int) else disk[key] + "changed"
            with self.assertRaises(DiskError): guard(disk, identity)
    def test_reuse_fat32_copy_verify_flush_eject(self):
        files, _ = payload(str(uuid.uuid4())); progress = []
        result = prepare(self.disks, "disk99", guard(self.disks.disk), files, lambda _: None, progress=lambda *p: progress.append(p))
        self.assertTrue(result["ready"]); self.assertEqual(self.disks.calls, ["flush", "eject"])
        self.assertEqual([p[0] for p in progress], list(range(1, 8)))
        for name, data in files.items(): self.assertEqual((self.disks.root / name).read_bytes(), data)
        self.assertEqual(list(self.disks.root.glob(".syncscan-preparing-*")), [])
    def test_guid_and_fat16_require_explicit_preparation(self):
        from syncscan.manager_disks import compatible_volumes
        self.disks.disk["scheme"] = "GUID_partition_scheme"
        self.assertEqual(compatible_volumes(self.disks.disk), [])
        self.disks.disk["scheme"] = "FDisk_partition_scheme"
        self.disks.disk["volumes"][0]["fat32"] = False
        self.assertEqual(compatible_volumes(self.disks.disk), [])

    def test_format_requires_authorization(self):
        self.disks.disk["volumes"][0]["filesystem"] = "exfat"
        self.disks.disk["volumes"][0]["fat32"] = False
        with self.assertRaisesRegex(DiskError, "authorization"):
            prepare(self.disks, "disk99", guard(self.disks.disk), payload(str(uuid.uuid4()))[0], lambda _: None)
        self.assertEqual(self.disks.calls, [])
    def test_authorized_format_and_failed_format(self):
        self.disks.disk["volumes"][0]["filesystem"] = "exfat"
        self.disks.disk["volumes"][0]["fat32"] = False
        self.disks.fail_format = True
        with self.assertRaises(DiskError): prepare(self.disks, "disk99", guard(self.disks.disk), payload(str(uuid.uuid4()))[0], lambda _: None, True)
        self.assertEqual(self.disks.calls, ["format"]); self.assertFalse((self.disks.root / "SyncMyMod").exists())
    def test_device_change_during_copy(self):
        def progress(completed, *_):
            if completed == 3: self.disks.disk["registry_id"] += 1
        with self.assertRaisesRegex(DiskError, "identity changed"):
            prepare(self.disks, "disk99", guard(self.disks.disk), payload(str(uuid.uuid4()))[0], lambda _: None, progress=progress)
        self.assertNotIn("eject", self.disks.calls)
    def test_insufficient_storage(self):
        with patch("syncscan.manager_disks.shutil.disk_usage", return_value=shutil._ntuple_diskusage(1000, 999, 1)):
            with self.assertRaisesRegex(DiskError, "free space"):
                prepare(self.disks, "disk99", guard(self.disks.disk), payload(str(uuid.uuid4()))[0], lambda _: None)
    def test_interrupted_copy_and_ejection_failure(self):
        def interrupted(completed, *_):
            if completed == 3: raise OSError("USB disconnected during copy")
        with self.assertRaises(OSError): prepare(self.disks, "disk99", guard(self.disks.disk), payload(str(uuid.uuid4()))[0], lambda _: None, progress=interrupted)
        self.assertFalse((self.disks.root / "SyncMyMod").exists())
        self.disks.fail_eject = True
        with self.assertRaisesRegex(DiskError, "ejection"):
            prepare(self.disks, "disk99", guard(self.disks.disk), payload(str(uuid.uuid4()))[0], lambda _: None)
        self.assertFalse(self.disks.ejected)
    def test_preserve_unrelated_package(self):
        (self.disks.root / "SyncMyMod").mkdir(); owner = self.disks.root / "SyncMyMod/owner.txt"; owner.write_text("Owner work")
        with self.assertRaises(DiskError): prepare(self.disks, "disk99", guard(self.disks.disk), payload(str(uuid.uuid4()))[0], lambda _: None)
        self.assertEqual(owner.read_text(), "Owner work")
    @unittest.skipUnless(sys.platform == "darwin", "macOS inventory test")
    def test_actual_internal_disk_is_rejected_without_mutation(self):
        system = MacDisks()
        root = system.plist(["info", "-plist", "/"])
        disk = re.match(r"disk[0-9]+", root.get("APFSPhysicalStores", [{}])[0].get("APFSPhysicalStore", "disk0s1")).group(0)
        with self.assertRaises(DiskError): guard(system.snapshot(disk))


class ManagerCollectionTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.temp = tempfile.TemporaryDirectory(); cls.fixture, cls.manifest, cls.ram = fixture_v2(Path(cls.temp.name) / "fixture")
    @classmethod
    def tearDownClass(cls): cls.temp.cleanup()
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory(); self.base = Path(self.tmp.name).resolve()
        self.disks = FakeDisks(self.base / "USB")
        self.manager = Manager(self.base / "support", self.base / "repo", disks=self.disks)
        self.manager.save_profile("Test vehicle", "Synthetic Ford reference")
        (self.base / "repo/.git").mkdir(parents=True)
    def tearDown(self): self.tmp.cleanup()
    def copy_run(self):
        destination = self.disks.root / "SyncMyMod/SyncScan-results/run-001"
        shutil.copytree(self.fixture, destination)
        return destination
    def resign(self, run):
        path = run / "CHECKSUMS.cksum"
        names = [line.split()[2] for line in path.read_text().splitlines()]
        path.write_text("".join(f"{cksum((run/name).read_bytes())} {len((run/name).read_bytes())} {name}\n" for name in names))
    def test_target_progress_integrity_and_ram_completion(self):
        _, manifest, _, rows = validate_run(self.fixture)
        self.assertEqual(manifest["schema_version"], 2); self.assertEqual(manifest["completion"], "partial")
        self.assertEqual(len(rows), 21)
        text = (self.ram / "observed-notification.txt").read_text()
        self.assertIn("Safe to remove USB", text); self.assertIn("With Limitations", text)
        self.assertNotIn("PRIVATE", (self.fixture / "probes/prerequisites.txt").read_text())
    def test_import_unassigned_does_not_guess_vehicle(self):
        result = self.manager.import_run(self.copy_run())
        self.assertIsNone(result["profile"]); self.assertEqual(result["state"], "partial")
        self.assertTrue((self.base / "repo/var/manager/development-handoff.json").is_file())
        handoff = read_json(self.base / "repo/var/manager/development-handoff.json")
        self.assertFalse(handoff["live_transmit_enabled"]); self.assertEqual(handoff["inventory"]["system"]["os"], "QNX")
    def test_profile_association_requires_preparation_record(self):
        run = self.copy_run(); manifest = read_json(run / "manifest.json")
        profile = self.manager.profiles()[0]["id"]
        with self.manager.store.db:
            self.manager.store.db.execute("INSERT INTO preparations VALUES(?,?,?,?,?,?,?,?)", (manifest["collection_id"], profile, manifest["package_id"], "disk99", "fixture", "ready", "fixture", "{}"))
        # USB says a different profile: cannot override the trusted preparation.
        self.assertIsNone(self.manager.import_run(run)["profile"])
    def test_duplicate_import_and_restart(self):
        run = self.copy_run(); first = self.manager.import_run(run)
        second = Manager(self.base / "support", self.base / "repo", disks=self.disks).import_run(run)
        self.assertTrue(second["duplicate"]); self.assertEqual(first["id"], second["id"])
        self.assertEqual(len(self.manager.store.rows("imports")), 1)
    def test_automatic_detection_preserves_usb(self):
        run = self.copy_run(); original = (run / "manifest.json").read_bytes()
        results = self.manager.auto_import(); self.assertEqual(results[0]["state"], "partial")
        self.assertEqual((run / "manifest.json").read_bytes(), original)
    def test_unimported_corrupt_and_partial_results_block_erase(self):
        run = self.copy_run()
        with self.assertRaises(DiskError): self.manager.plan("disk99", self.manager.profiles()[0]["id"], housekeeping_authorized=True)
        (run / "probes/os.txt").write_text("corrupt")
        with self.assertRaises(DiskError): self.manager.protect_results(self.disks.disk)
        self.assertEqual(self.disks.calls, [])
    def test_corrupted_results_are_preserved_for_review(self):
        run = self.copy_run(); (run / "completion.json").write_text("{}")
        result = self.manager.auto_import()[0]
        self.assertEqual(result["state"], "needs-review"); self.assertTrue(run.exists())
        self.assertEqual(len(self.manager.store.rows("imports")), 0)
        repeat = self.manager.auto_import()[0]
        self.assertTrue(repeat["duplicate"])
        self.assertEqual(len(self.manager.store.rows("reviews")), 1)
        with self.assertRaises(DiskError): self.manager.protect_results(self.disks.disk)

    def associate_fixture(self, run):
        manifest = read_json(run / "manifest.json")
        profile = self.manager.profiles()[0]["id"]
        manifest["profile_id"] = profile
        (run / "manifest.json").write_text(json.dumps(manifest))
        self.resign(run)
        with self.manager.store.db:
            self.manager.store.db.execute("INSERT INTO preparations VALUES(?,?,?,?,?,?,?,?)", (manifest["collection_id"], profile, manifest["package_id"], "disk99", "fixture", "ready", "fixture", "{}"))
        return profile

    def test_valid_profile_association_and_evidence_based_next_pass(self):
        run = self.copy_run(); profile = self.associate_fixture(run)
        result = self.manager.import_run(run)
        self.assertEqual(result["profile"], profile)
        next_pass = next(p for p in self.manager.next_passes() if p["profile"] == profile)
        self.assertEqual(next_pass["pass"], "replication-inventory")
        self.assertTrue(next_pass["available"])
        context = self.manager.simulation_context(profile)
        self.assertEqual(context["system"]["os"], "QNX")
        self.assertFalse(context["live_execution"])

    def test_restart_recovers_twin_after_verified_archive_without_usb(self):
        run=self.copy_run();profile=self.associate_fixture(run)
        with patch.object(self.manager,'digital_twin_build',side_effect=OSError('interrupted after archive')):
            imported=self.manager.import_run(run)
        self.disks.ejected=True
        restarted=Manager(self.base/'support',self.base/'repo',disks=self.disks)
        restarted.auto_import()
        twins=restarted.twins()
        try:
            manifest=twins.load(profile,'stock')
            self.assertEqual(manifest['source_id'],imported['id'])
            self.assertFalse(manifest['deployment_ready'])
            self.assertTrue(run.is_dir())
            restarted.auto_import()
            self.assertEqual(manifest['replication_id'],twins.load(profile,'stock')['replication_id'])
        finally:twins.cache.close()

    def test_interrupted_import_is_recoverable_and_original_survives(self):
        run = self.copy_run()
        with patch("syncscan.manager.discovery.ingest", side_effect=OSError("interrupted archive")):
            with self.assertRaises(OSError): self.manager.import_run(run)
        self.assertEqual(self.manager.store.rows("imports"), [])
        self.assertTrue((run / "COMPLETE.txt").exists())
        self.assertEqual(self.manager.import_run(run)["state"], "partial")

    def test_restart_recovers_handoff_after_committed_import(self):
        run = self.copy_run()
        with patch.object(self.manager, "handoff", side_effect=OSError("interrupted handoff")):
            with self.assertRaises(OSError): self.manager.import_run(run)
        self.assertEqual(len(self.manager.store.rows("imports")), 1)
        recovered = Manager(self.base / "support", self.base / "repo", disks=self.disks)
        self.assertIsNone(recovered.recovery_issue)
        self.assertTrue((self.base / "repo/var/manager/development-handoff.json").exists())

    def test_damaged_local_archive_keeps_usb_protected(self):
        run = self.copy_run(); result = self.manager.import_run(run)
        report = self.manager.home / result["report_path"]
        archived = report.parent / read_json(report)["source_archive"]
        (archived / "probes/os.txt").write_text("damaged")
        with self.assertRaises(DiskError): self.manager.protect_results(self.disks.disk)

    def test_symlink_import_is_not_followed_or_executed(self):
        run = self.copy_run(); target = run / "probes/os.txt"
        target.unlink(); secret = self.base / "private"; secret.write_text("secret")
        target.symlink_to(secret)
        with self.assertRaises(ValueError): validate_run(run)
        result = self.manager.auto_import()[0]
        self.assertEqual(result["state"], "needs-review")
        self.assertEqual(self.manager.store.rows("imports"), [])

    def test_nonboolean_format_authorization_is_rejected(self):
        plan = self.manager.plan("disk99", self.manager.profiles()[0]["id"], housekeeping_authorized=True)
        with self.assertRaises(DiskError): self.manager.prepare(plan["id"], "true", housekeeping_authorized=True)
        self.assertEqual(self.disks.calls, [])

    def test_graphical_prerequisite_failure_is_not_success(self):
        run, _, ram = fixture_v2(self.base / "no-graphics", graphics=False)
        _, manifest, _, _ = validate_run(run)
        self.assertEqual(manifest["completion"], "failed")
        result = self.manager.import_run(run)
        self.assertEqual(result["state"], "failed")
        self.assertIn("graphical prerequisite", result["summary"])
        self.assertFalse((ram / "observed-notification.txt").exists())

    def test_target_integrity_failure_never_notifies_safe_removal(self):
        run, _, ram = fixture_v2(self.base / "bad-integrity", break_integrity=True)
        text = (ram / "observed-notification.txt").read_text()
        self.assertIn("Discovery Failed", text)
        self.assertNotIn("Safe to remove USB", text)
        self.assertFalse((run / "COMPLETE.txt").exists())
        with self.assertRaises(ValueError): validate_run(run)

    def test_success_notification_exact_text_after_process_exit(self):
        ram = self.base / "notifier"; ram.mkdir()
        binary = ram / "utserviceutility"
        binary.write_text('#!/bin/sh\ncp "$2" "' + str(ram / "shown.txt") + '"\n'); binary.chmod(0o755)
        subprocess.run(["sh", str(ROOT / "discovery/manager/SyncMyMod/finish.sh"), "999999999", "999999998", str(ram), "complete", "popup"], env={**os.environ, "PATH": str(ram) + ":/usr/bin:/bin"}, check=True, timeout=5)
        self.assertEqual((ram / "shown.txt").read_text(), "SyncScan Discovery Complete\n\nVehicle discovery information has been collected and verified.\n\nSafe to remove USB.\nYou may now remove the USB drive and turn off your vehicle.\n")
    def test_completion_manifest_and_progress_must_agree(self):
        for filename, transform in (("completion.json", lambda value: {**value, "finished_probes": 1}), ("manifest.json", lambda value: {**value, "hardware_validated": True})):
            run = self.base / filename; shutil.copytree(self.fixture, run)
            atomic = transform(read_json(run / filename)); (run / filename).write_text(json.dumps(atomic)); self.resign(run)
            with self.assertRaises(ValueError): validate_run(run)
    def test_prepare_plan_is_one_use_and_fingerprint_bound(self):
        plan = self.manager.plan("disk99", self.manager.profiles()[0]["id"], housekeeping_authorized=True)
        self.disks.disk["registry_id"] += 1
        with self.assertRaises(DiskError): self.manager.prepare(plan["id"], housekeeping_authorized=True)
        with self.assertRaises(DiskError): self.manager.prepare(plan["id"], housekeeping_authorized=True)
        self.assertEqual(self.disks.calls, [])
    def test_empty_usb_preparation_and_history(self):
        plan = self.manager.plan("disk99", self.manager.profiles()[0]["id"], housekeeping_authorized=True)
        result = self.manager.prepare(plan["id"], housekeeping_authorized=True)
        self.assertTrue(result["ready"]); self.assertEqual(self.manager.store.rows("preparations")[0]["state"], "ready")
        self.assertIn('generic FMods Done message is not SyncScan completion proof',result['instructions'])
        self.assertIn('confirm SYNC is fully off before retrieving USB',result['instructions'])
        self.assertNotIn('remove the USB only after its final completion message',result['instructions'])
        self.disks.ejected = False
        self.assertIn("Earlier scan package found", self.manager.inspect_drives()[0]["recommendation"])
    def test_preparation_collection_import_and_reuse_lifecycle(self):
        profile = self.manager.profiles()[0]["id"]
        prepared = self.manager.prepare(self.manager.plan("disk99", profile, housekeeping_authorized=True)["id"], housekeeping_authorized=True)
        package = read_json(self.disks.root / "SyncMyMod/SyncScan-package.json")
        run, _, _ = fixture_v2(self.base / "vehicle-fixture", (profile, package["collection_id"], package["package_id"]))
        self.disks.ejected = False
        returned = self.disks.root / "SyncMyMod/SyncScan-results/run-001"
        shutil.copytree(run, returned)
        results = self.manager.auto_import()
        self.assertEqual(results[0]["profile"], profile)
        self.manager.protect_results(self.disks.disk)
        # Re-preparation preserves the original archived USB session in history.
        again = self.manager.prepare(self.manager.plan("disk99", profile, housekeeping_authorized=True)["id"], housekeeping_authorized=True)
        self.assertTrue(again["ready"])
        self.assertTrue((self.disks.root / ".SyncScan-history" / prepared["collection_id"] / "SyncScan-results/run-001/COMPLETE.txt").is_file())

    def test_multiple_drives_do_not_select_implicitly(self):
        a = self.disks.list()[0]; b = copy.deepcopy(a); b["device"] = "disk98"; b["registry_id"] += 1
        self.disks.list = lambda: [a, b]
        state = self.manager.state(); self.assertEqual(len(state["drives"]), 2)
        self.assertEqual(self.disks.calls, [])


if __name__ == "__main__": unittest.main()
