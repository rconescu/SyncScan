import copy
import json
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import time
import unittest
import uuid

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))
from syncscan.discovery import ingest, storage_inventory, validate_run
from syncscan.integrity import cksum
from syncscan.package import ROOT
from syncscan.manager_package import payload
from test_manager import fixture_v2


def resign(run):
    names = [line.split()[2] for line in (run / "CHECKSUMS.cksum").read_text().splitlines()]
    (run / "CHECKSUMS.cksum").write_text("".join(f"{cksum((run / n).read_bytes())} {len((run / n).read_bytes())} {n}\n" for n in names))


def df_script(internal):
    return '#!/bin/sh\nif [ "$#" -eq 2 ]; then printf "fixture-usb 65536 100 65436 %s\\n" "${2%/SyncMyMod}"; else\n' + internal + '\nfi\n'


class StorageDiscoveryTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.fixture_tmp = tempfile.TemporaryDirectory()
        cls.fixture, _, _ = fixture_v2(Path(cls.fixture_tmp.name))
    @classmethod
    def tearDownClass(cls):
        cls.fixture_tmp.cleanup()
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory(); self.base = Path(self.tmp.name).resolve()
    def tearDown(self):
        self.tmp.cleanup()
    def copy_run(self):
        run = self.base / "run"; shutil.copytree(self.fixture, run); return run
    def test_bounded_policy_and_no_internal_cleanup_authority(self):
        files, manifest = payload(str(uuid.uuid4()))
        policy = manifest["storage_policy"]
        self.assertEqual(policy["internal_deletion_rules"], [])
        self.assertEqual(policy["max_output_bytes"], 1048576)
        self.assertEqual(policy["max_file_bytes"], 32768)
        self.assertLessEqual(policy["ram_staging_budget_bytes"], 65536)
        _, envelope, _, probes = validate_run(self.fixture)
        self.assertEqual(envelope["package_version"], "0.4.0"); self.assertEqual(len(probes), 21)
        receipt = json.loads((self.fixture / "storage-preflight.json").read_text())
        self.assertTrue(receipt["comprehensive"]); self.assertEqual(receipt["deleted_files"], 0)
        self.assertLess(sum(p.stat().st_size for p in self.fixture.rglob("*") if p.is_file()), 1048576)
        script = files["SyncMyMod/collector.sh"].decode()
        self.assertLess(script.index('probe storage df'), script.index('probe resources pidin'))
        self.assertNotIn('rm -rf', script)
    def test_import_normalizes_before_after_without_claiming_cleanup(self):
        report = ingest(self.copy_run(), self.base / "report.json")
        inventory = report["storage_inventory"]
        self.assertEqual(inventory["internal_deleted_files"], 0)
        self.assertFalse(inventory["internal_cleanup_enabled"])
        data = next(p for p in inventory["partitions"] if p["mount"] == "/fs/rwdata")
        self.assertEqual(data["before"]["available_bytes"], 924 * 1024)
        self.assertEqual(data["available_change_bytes"], 0)
        self.assertEqual(data["recovered_by_syncscan_bytes"], 0)
    def test_unknown_or_full_internal_storage_limits_collection(self):
        for internal in ('echo unknown-format', 'printf "ram 1024 100 924 /fs/tmpfs\\ndata 1024 1024 0 /fs/rwdata\\n"'):
            with self.subTest(internal=internal):
                destination = self.base / str(len(list(self.base.iterdir())))
                run, _, _ = fixture_v2(destination, df_script=df_script(internal))
                _, manifest, _, rows = validate_run(run)
                self.assertEqual(manifest["completion"], "partial")
                self.assertFalse(json.loads((run / "storage-preflight.json").read_text())["comprehensive"])
                self.assertEqual(next(r for r in rows if r["name"] == "resources")["exit_code"], "75")
                self.assertEqual(next(r for r in rows if r["name"] == "os")["exit_code"], "0")
    def test_usb_space_and_mount_provenance_fail_before_output(self):
        for text in ('echo "usb 1024 1000 24 ${2%/SyncMyMod}"', 'echo "root 65536 100 65436 /"', 'echo unknown'):
            with self.subTest(text=text):
                dest = self.base / str(len(list(self.base.iterdir())))
                run, _, _ = fixture_v2(dest, graphics=False, df_script='#!/bin/sh\n' + text + '\n', expected_code=1)
                self.assertFalse(run.exists())
    def test_usb_identity_change_stops_without_complete_marker(self):
        counter = self.base / "counter"
        script = '#!/bin/sh\nn=0\n[ ! -f "' + str(counter) + '" ] || read n < "' + str(counter) + '"\nn=$((n+1))\nprintf "%s\\n" "$n" > "' + str(counter) + '"\nif [ "$n" -lt 8 ]; then device=fixture-usb; else device=replaced-usb; fi\nprintf "%s 65536 100 65436 %s\\n" "$device" "${2%/SyncMyMod}"\n'
        run, _, ram = fixture_v2(self.base / "case", df_script=script, expected_code=1)
        self.assertFalse((run / "COMPLETE.txt").exists())
        self.assertIn('Failed', (ram / "observed-notification.txt").read_text())
        self.assertNotIn('Safe to remove', (ram / "observed-notification.txt").read_text())
    def test_usb_free_space_loss_during_collection_stops(self):
        counter = self.base / "counter"
        script = '#!/bin/sh\nn=0\n[ ! -f "' + str(counter) + '" ] || read n < "' + str(counter) + '"\nn=$((n+1))\nprintf "%s\\n" "$n" > "' + str(counter) + '"\nif [ "$n" -lt 8 ]; then free=65436; else free=1; fi\nprintf "fixture-usb 65536 100 %s %s\\n" "$free" "${2%/SyncMyMod}"\n'
        run, _, ram = fixture_v2(self.base / "case", df_script=script, expected_code=1)
        self.assertFalse((run / "COMPLETE.txt").exists())
        self.assertNotIn('Safe to remove', (ram / "observed-notification.txt").read_text())
    def test_mount_metadata_is_filtered_before_usb_output(self):
        source = (Path(__file__).resolve().parents[1] / "discovery/manager/storage-preflight.sh").read_text()
        code = source[source.index('storage_stream()'):source.index('inventory_safe()')] + '\nstorage_stream storage_mounts\n'
        raw = b'/dev/hd0t177 on /fs/rwdata type qnx6 (rw,secret=DO-NOT-COLLECT)\n//name:PRIVATE@server on /fs/images type nfs (secret=PRIVATE)\n/dev/usb on /private type fat\n'
        result = subprocess.run(['sh', '-c', code], input=raw, capture_output=True, check=True).stdout
        self.assertEqual(result, b'/dev/hd0t177 on /fs/rwdata type qnx6\nunidentified-source on /fs/images type nfs\n')
        self.assertNotIn(b'PRIVATE', result); self.assertNotIn(b'secret', result)
    def test_duration_deadline_never_reports_success(self):
        run, _, ram = fixture_v2(self.base / "case", expected_code=1, transform=lambda s: s.replace("phase 'SyncScan starting'", "start=1\nphase 'SyncScan starting'"))
        self.assertFalse((run / "COMPLETE.txt").exists())
        self.assertIn('Failed', (ram / "observed-notification.txt").read_text())
    def test_collection_watchdog_bounds_stalled_activity(self):
        started = time.monotonic()
        run, _, ram = fixture_v2(self.base / "case", expected_code=1, transform=lambda s: s.replace('MAX_SECONDS=180', 'MAX_SECONDS=1').replace('probe os uname -s', 'probe os sleep 20'))
        self.assertLess(time.monotonic() - started, 15)
        self.assertFalse((run / "COMPLETE.txt").exists())
        self.assertNotIn('Safe to remove', (ram / "observed-notification.txt").read_text())
    def test_per_file_output_is_truncated_and_not_claimed_complete(self):
        run, _, _ = fixture_v2(self.base / "case", transform=lambda s: s.replace('probe resources pidin info', 'probe resources head -c 40000 /dev/zero'))
        _, _, _, rows = validate_run(run)
        row = next(r for r in rows if r["name"] == "resources")
        self.assertEqual(row["exit_code"], "75"); self.assertEqual(int(row["bytes"]), 32768)
    def test_tampered_cleanup_receipt_is_rejected_even_after_rechecksumming(self):
        for field, value in (("deleted_files", 1), ("safe_housekeeping_authorized", 1), ("cleanup", "completed"), ("max_file_bytes", 999999)):
            run = self.base / field; shutil.copytree(self.fixture, run)
            p = run / "storage-preflight.json"; d = json.loads(p.read_text()); d[field] = value; p.write_text(json.dumps(d)); resign(run)
            with self.subTest(field=field), self.assertRaisesRegex(ValueError, "storage safety"):
                validate_run(run)
    def test_legacy_manager_v020_remains_importable(self):
        run = self.copy_run()
        for name in ('storage_usb', 'storage_mounts', 'storage_after'):
            (run / ('probes/' + name + '.txt')).unlink()
        (run / 'storage-preflight.json').unlink()
        rows = (run / 'index.tsv').read_text().splitlines()
        (run / 'index.tsv').write_text('\n'.join(r for r in rows if r.split('\t')[0] not in ('storage_usb', 'storage_mounts', 'storage_after')) + '\n')
        p = run / 'manifest.json'; d = json.loads(p.read_text()); d['package_version'] = '0.2.0'; p.write_text(json.dumps(d))
        p = run / 'completion.json'; d = json.loads(p.read_text()); d['required_probes'] = d['finished_probes'] = 18; p.write_text(json.dumps(d))
        rows = (run / 'status.tsv').read_text().splitlines()
        kept = [r.split('\t') for r in rows[1:] if not any(x in r for x in ('Checking USB capacity', 'Inventorying internal storage', 'Safe housekeeping unavailable'))]
        (run / 'status.tsv').write_text(rows[0] + '\n' + ''.join('\t'.join([str(i), '15', *r[2:]]) + '\n' for i, r in enumerate(kept)))
        names = [str(p.relative_to(run)) for p in run.rglob('*') if p.is_file() and p.name not in ('CHECKSUMS.cksum', 'COMPLETE.txt')]
        (run / 'CHECKSUMS.cksum').write_text(''.join(f'{cksum((run / n).read_bytes())} {len((run / n).read_bytes())} {n}\n' for n in names))
        _, manifest, _, rows = validate_run(run)
        self.assertEqual(manifest['package_version'], '0.2.0'); self.assertEqual(len(rows), 18)
    def test_normalizer_preserves_unknown_invalid_duplicate_and_identity_changes(self):
        inventory = storage_inventory({'probes/storage.txt': b'data 1000 500 500 /fs/rwdata\ndata2 1000 500 500 /fs/rwdata\nprivate 1000 100 900 /home/user\nimages -1 1 2 /fs/images\nram 2000 1000 1000 /fs/tmpfs\n', 'probes/storage_after.txt': b'newram 2000 1000 1000 /fs/tmpfs\n'})
        self.assertEqual(len(inventory['partitions']), 1)
        self.assertIsNone(inventory['partitions'][0]['available_change_bytes'])

    def test_replaced_package_ids_on_same_device_stop_collection(self):
        def transform(script):
            return script.replace('probe resources pidin info', 'printf \'00000000-0000-0000-0000-000000000000\\n\' > "$BASE/collection.id"\nprobe resources pidin info')
        run,_,ram=fixture_v2(self.base/'identity-swap',transform=transform,expected_code=1)
        self.assertFalse((run/'COMPLETE.txt').exists())
        self.assertNotIn('Safe to remove USB',(ram/'observed-notification.txt').read_text())

    def test_bootstrap_refuses_low_ram_before_staging_and_bounds_retained_dialogs(self):
        for capacity,retained,allowed in ((64,0,False),(1024,4,False),(1024,0,True)):
            base=self.base/f'bootstrap-{capacity}-{retained}';usb=base/'USB/SyncMyMod';ram=base/'RAM';bins=base/'bin'
            usb.mkdir(parents=True);ram.mkdir();bins.mkdir()
            files,manifest=payload(str(uuid.uuid4()))
            for name,raw in files.items():
                path=usb.parent/name;path.parent.mkdir(parents=True,exist_ok=True);path.write_bytes(raw)
            # A fixture collector exits without running a radio utility.
            (usb/'collector.sh').write_text('#!/bin/sh\nexit 0\n')
            script=usb/'autoinstall.sh'
            # Exercise retained legacy storage bootstrap in isolation; production entry now refuses earlier.
            script.write_text((ROOT/'discovery/manager/SyncMyMod/autoinstall.sh').read_text().replace('. \"$BASE/prerequisites.sh\"\nexit 78\n', '').replace('/fs/usb[0-9]/SyncMyMod)',f'"{usb}")').replace('/fs/tmpfs',str(ram)))
            commands={'uname':'echo QNX', 'df':f'if [ \"$2\" = \"{usb}\" ]; then echo fixture-usb 65536 0 65536 {usb.parent}; else echo fixture 2048 0 {capacity} {ram}; fi', 'ls':'printf \'%s\\n\' '+ ' '.join(f'syncscan-{n:036x}' for n in range(retained)), 'sync':'exit 0'}
            for name,body in commands.items():
                f=bins/name;f.write_text('#!/bin/sh\n'+body+'\n');f.chmod(0o755)
            # Preserve fixture PATH despite the production launcher's fixed path.
            script.write_text(script.read_text().replace('PATH=/proc/boot:/bin:/usr/bin:/sbin:/usr/sbin:/fs/rwdata/dev',f'PATH="{bins}:/usr/bin:/bin"'))
            result=subprocess.run(['sh',str(script)],capture_output=True,timeout=15)
            self.assertEqual(result.returncode,0 if allowed else 70,result.stderr)
            self.assertEqual((ram/f"syncscan-{manifest['collection_id']}").exists(),allowed)
            if not allowed:self.assertTrue((usb/'SyncScan-results/run-001/FAILED.txt').exists())


if __name__ == '__main__': unittest.main()
