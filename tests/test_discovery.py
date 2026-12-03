import hashlib
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest
import zipfile

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))
from syncscan.discovery import ingest, validate_run, watch
from syncscan.integrity import cksum
from syncscan.package import ROOT, build


def fixture_run(base, slow=False, flood=False, shell="/bin/sh"):
    """Execute a test-only copy. Production USB guard has no host bypass."""
    base = base.resolve()
    folder = base / "USB/SyncMyMod"
    folder.mkdir(parents=True)
    bins = base / "fixture-bin"
    bins.mkdir()
    (bins / "uname").write_text('#!/bin/sh\ncase "$1" in -s) echo QNX;; -r) echo 6.5.0;; -m) echo armle-v7;; *) echo fixture-build;; esac\n')
    (bins / "pidin").write_text('#!/bin/sh\n' + ('if [ "$1" = "-F" ]; then exec sleep 9; fi\n' if slow else '') + 'echo fixture-cpu-memory\n')
    (bins / "ls").write_text('#!/bin/sh\n' + ('exec yes bounded-output\n' if flood else 'printf "%s\\n" libNS_CoreUnified.so libQtCore.so can0\n'))
    (bins / "df").write_text('#!/bin/sh\necho "fixture-filesystem 1024 100 924 /fs/mp"\n')
    (bins / "sync").write_text('#!/bin/sh\nexit 0\n')
    for path in bins.iterdir():
        path.chmod(0o755)
    version = base / "Version.inf"
    version.write_text("Version=3.4\nVIN=DO-NOT-COLLECT\nSecret=DO-NOT-COLLECT\n")
    script = (ROOT / "discovery/SyncMyMod/autoinstall.sh").read_text()
    script = script.replace('PATH=/proc/boot:/bin:/usr/bin:/sbin:/usr/sbin:/fs/rwdata/dev', f'PATH="{bins}:/usr/bin:/bin"')
    script = script.replace('/fs/usb[0-9]/SyncMyMod)', f'"{folder}")')
    script = script.replace('/fs/mp/Version.inf', str(version))
    (folder / "autoinstall.sh").write_text(script)
    result = subprocess.run([shell, str(folder / "autoinstall.sh")], capture_output=True, text=True, timeout=45)
    if result.returncode:
        raise AssertionError(result)
    return folder / "SyncScan-results/run-001"


class IntegrityTests(unittest.TestCase):
    def test_posix_vectors(self):
        for raw in (b"", b"hello\n", bytes(range(256)), os.urandom(16384)):
            expected = subprocess.run(["cksum"], input=raw, capture_output=True, check=True).stdout.split()[0]
            self.assertEqual(cksum(raw), int(expected))


class DiscoveryTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.temp = tempfile.TemporaryDirectory()
        cls.base = Path(cls.temp.name).resolve()
        cls.fixture = fixture_run(cls.base / "source")

    @classmethod
    def tearDownClass(cls):
        cls.temp.cleanup()

    def setUp(self):
        self.copydir = tempfile.TemporaryDirectory()
        self.copy = Path(self.copydir.name).resolve() / "run"
        shutil.copytree(self.fixture, self.copy)

    def tearDown(self):
        self.copydir.cleanup()

    def reject(self):
        with self.assertRaises((ValueError, OSError)):
            validate_run(self.copy)

    def resign_fixture(self):
        p = self.copy / "CHECKSUMS.cksum"
        lines = []
        for line in p.read_text().splitlines():
            name = line.split()[2]
            raw = (self.copy / name).read_bytes()
            lines.append(f"{cksum(raw)} {len(raw)} {name}")
        p.write_text("\n".join(lines) + "\n")

    def test_real_shell_fixture_ingests(self):
        report = ingest(self.copy, self.copy.parent / "analysis.json")
        self.assertEqual(report["system"]["os"], "QNX")
        self.assertEqual(report["system"]["architecture"], "armle-v7")
        self.assertEqual(report["transport_qualification"]["native_apim"], "unqualified")
        facts = json.loads((self.copy.parent / "target-facts.json").read_text())
        self.assertIs(facts["live_transmit_enabled"], False)
        self.assertNotIn("DO-NOT-COLLECT", (self.copy / "probes/firmware.txt").read_text())
        archived = self.copy.parent / report["source_archive"]
        validate_run(archived)
        shutil.rmtree(self.copy)
        self.assertEqual((archived / "probes/os.txt").read_text().strip(), "QNX")

    def test_existing_source_archive_is_preserved(self):
        output = self.copy.parent / "analysis.json"
        first = ingest(self.copy, output)
        archive = self.copy.parent / first["source_archive"]
        before = (archive / "manifest.json").stat().st_mtime_ns
        ingest(self.copy, output)
        self.assertEqual((archive / "manifest.json").stat().st_mtime_ns, before)

    def test_corruption(self):
        (self.copy / "probes/os.txt").write_text("CORRUPT")
        self.reject()

    def test_wrong_manifest_shape(self):
        (self.copy / "manifest.json").write_text("[]")
        self.resign_fixture()
        self.reject()

    def test_duplicate_manifest_keys(self):
        p = self.copy / "manifest.json"
        p.write_text(p.read_text().replace('"schema_version":1', '"schema_version":1,"schema_version":1'))
        self.resign_fixture()
        self.reject()

    def test_mutating_manifest_rejected(self):
        p = self.copy / "manifest.json"
        data = json.loads(p.read_text())
        data["vehicle_requests"] = 1
        p.write_text(json.dumps(data))
        self.resign_fixture()
        self.reject()

    def test_invalid_capability_report(self):
        with (self.copy / "capabilities.tsv").open("a") as f:
            f.write("arbitrary_command\ttrue\n")
        self.resign_fixture()
        self.reject()

    def test_missing_completion(self):
        (self.copy / "COMPLETE.txt").unlink()
        self.reject()

    def test_missing_checksum(self):
        p = self.copy / "CHECKSUMS.cksum"
        p.write_text("\n".join(p.read_text().splitlines()[1:]))
        self.reject()

    def test_checksum_path_traversal(self):
        with (self.copy / "CHECKSUMS.cksum").open("a") as f:
            f.write("123 10 ../outside\n")
        self.reject()

    def test_duplicate_checksum(self):
        p = self.copy / "CHECKSUMS.cksum"
        p.write_text(p.read_text() + p.read_text().splitlines()[0] + "\n")
        self.reject()

    def test_symlink(self):
        (self.copy / "probes/os.txt").unlink()
        (self.copy / "probes/os.txt").symlink_to("/etc/passwd")
        self.reject()

    def test_oversized(self):
        (self.copy / "probes/os.txt").write_bytes(b"x" * 262145)
        self.reject()

    def test_unexpected_files(self):
        (self.copy / "run.sh").write_text("exit 0")
        self.reject()

    def test_fifo(self):
        (self.copy / "probes/os.txt").unlink()
        os.mkfifo(self.copy / "probes/os.txt")
        self.reject()

    def test_idempotent_shell(self):
        before = hashlib.sha256((self.fixture / "manifest.json").read_bytes()).hexdigest()
        script = self.fixture.parents[1] / "autoinstall.sh"
        subprocess.run(["sh", str(script)], timeout=3, check=True)
        self.assertEqual(before, hashlib.sha256((self.fixture / "manifest.json").read_bytes()).hexdigest())

    def test_production_script_refuses_mac_path(self):
        result = subprocess.run(["sh", str(ROOT / "discovery/SyncMyMod/autoinstall.sh")])
        self.assertEqual(result.returncode, 64)
        self.assertFalse((ROOT / "discovery/SyncMyMod/SyncScan-results").exists())

    def test_collector_refuses_redirected_results(self):
        with tempfile.TemporaryDirectory() as t:
            base = Path(t).resolve()
            run = fixture_run(base)
            results = run.parent
            results.rename(results.with_name("preserved"))
            outside = base / "outside"
            outside.mkdir()
            results.symlink_to(outside, target_is_directory=True)
            code = subprocess.run(["sh", str(results.parent / "autoinstall.sh")], timeout=3).returncode
            self.assertEqual(code, 73)
            self.assertEqual(list(outside.iterdir()), [])

    def test_watcher_imports_once(self):
        volumes = self.copy.parent / "volumes"
        dest = volumes / "USB/SyncMyMod/SyncScan-results/run-001"
        shutil.copytree(self.copy, dest)
        output = self.copy.parent / "imports"
        watch(volumes, output, once=True)
        reports = list(output.glob("*/analysis.json"))
        self.assertEqual(len(reports), 1)
        latest = json.loads((output / "latest-analysis.json").read_text())
        validate_run(output / latest["source_archive"])
        self.assertTrue((output / latest["analysis_path"]).is_file())
        before = reports[0].stat().st_mtime_ns
        watch(volumes, output, once=True)
        self.assertEqual(before, reports[0].stat().st_mtime_ns)

    def test_package_reproducible_and_safe_members(self):
        a = build(self.copy.parent / "a")
        b = build(self.copy.parent / "b")
        self.assertEqual(a.read_bytes(), b.read_bytes())
        with zipfile.ZipFile(a) as z:
            self.assertEqual(set(z.namelist()), {"DONTINDX.MSA", "SyncMyMod/autoinstall.sh", "SYNC-SCAN-READ-ME.txt", "SHA256SUMS.txt"})
            self.assertEqual(z.read("SyncMyMod/autoinstall.sh"), (ROOT / "discovery/SyncMyMod/autoinstall.sh").read_bytes())

    def test_probe_timeout_is_recorded(self):
        with tempfile.TemporaryDirectory() as t:
            root = fixture_run(Path(t), slow=True)
            _, _, _, rows = validate_run(root)
            row = next(r for r in rows if r["name"] == "processes")
            self.assertNotEqual(row["exit_code"], "0")

    def test_byte_limit_without_rlimit(self):
        with tempfile.TemporaryDirectory() as t:
            root = fixture_run(Path(t), flood=True)
            _, _, _, rows = validate_run(root)
            limited = [r for r in rows if r["exit_code"] == "75"]
            self.assertTrue(limited)
            self.assertTrue(all(int(r["bytes"]) == 131072 for r in limited))

    @unittest.skipUnless(shutil.which("ksh"), "Host Korn shell unavailable")
    def test_host_korn_shell(self):
        with tempfile.TemporaryDirectory() as t:
            root = fixture_run(Path(t), shell=shutil.which("ksh"))
            validate_run(root)


if __name__ == "__main__":
    unittest.main()
