"""Authored inert file fixtures; no proprietary package, image or private vehicle data."""
import fcntl
import hashlib
import os
from pathlib import Path
import stat
import sys
import tempfile
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'tools'))
from syncscan.cache_maintenance import audit, deduplicate
from syncscan.package import ROOT


class CacheMaintenanceTests(unittest.TestCase):
    def setUp(self):
        self.temporary = tempfile.TemporaryDirectory(); self.addCleanup(self.temporary.cleanup)
        self.home = Path(self.temporary.name) / 'home'; self.cache = self.home / 'package-cache'
        self.cache.mkdir(parents=True)
        self.lock = Path(self.temporary.name) / 'lab.lock'
        self.mock_lock = patch('syncscan.cache_maintenance.lab_lock_path', return_value=self.lock)
        self.mock_lock.start(); self.addCleanup(self.mock_lock.stop)
    def duplicate(self, raw=b'\x7fELF authored inert content'):
        sha = hashlib.sha256(raw).hexdigest()
        paths = [self.cache / 'inspection/ford-ABCD-14G381-XX-analysis/elf' / (sha + '.elf'),
                 self.cache / 'inspection/ford-reference-123456abcdef/analysis/elf' / (sha + '.elf')]
        for path in paths:
            path.parent.mkdir(parents=True, exist_ok=True); path.write_bytes(raw); path.chmod(0o600)
        return paths
    def test_read_only_audit_estimates_without_hash_or_mutation_authority(self):
        paths = self.duplicate(); before = [p.stat().st_ino for p in paths]
        report = audit(self.home)
        self.assertEqual(report['duplicate_content_name_groups'], 1)
        self.assertEqual(report['estimated_duplicate_apparent_bytes'], len(paths[0].read_bytes()))
        self.assertFalse(report['estimate_is_verified_savings'])
        self.assertEqual(before, [p.stat().st_ino for p in paths])
        self.assertFalse(self.lock.exists()); self.assertFalse((self.cache/'cache.lock').exists())
        with self.assertRaises(ValueError): deduplicate(self.home)
    def test_verified_dedup_preserves_content_names_and_makes_shared_inode_read_only(self):
        paths = self.duplicate(); raw = paths[0].read_bytes()
        result = deduplicate(self.home, authorized=True)
        self.assertEqual(result['status'], 'completed'); self.assertEqual(result['hardlinks_created'], 1)
        self.assertEqual(result['measured_unique_apparent_bytes_recovered'], len(raw))
        self.assertTrue(result['all_preserved_content_hashes_verified'])
        self.assertEqual(paths[0].stat().st_ino, paths[1].stat().st_ino)
        for path in paths:
            self.assertEqual(path.read_bytes(), raw); self.assertEqual(stat.S_IMODE(path.stat().st_mode), 0o444)
        self.assertEqual(result['after']['cache']['apparent_bytes'], result['before']['cache']['apparent_bytes'])
    def test_repeated_execution_is_idempotent_and_does_not_claim_more_savings(self):
        paths = self.duplicate(); deduplicate(self.home, authorized=True)
        inode = paths[0].stat().st_ino
        result = deduplicate(self.home, authorized=True)
        self.assertEqual(result['hardlinks_created'], 0); self.assertEqual(result['already_shared'], 1)
        self.assertEqual(result['measured_unique_apparent_bytes_recovered'], 0)
        self.assertEqual(paths[1].stat().st_ino, inode)
    def test_corrupt_candidate_aborts_before_any_permission_or_identity_change(self):
        paths = self.duplicate(); paths[1].write_bytes(b'wrong')
        before = [(p.stat().st_ino, p.stat().st_mode) for p in paths]
        with self.assertRaisesRegex(ValueError, 'identity mismatch'): deduplicate(self.home, authorized=True)
        self.assertEqual(before, [(p.stat().st_ino, p.stat().st_mode) for p in paths])
    def test_symlinked_candidates_and_directories_are_preserved_not_followed(self):
        paths = self.duplicate(); outside = self.home / 'outside'; outside.write_bytes(paths[0].read_bytes())
        paths[1].unlink(); paths[1].symlink_to(outside)
        other = self.cache / 'inspection/ford-reference-deadbeefabcd'
        other.symlink_to(self.home)
        result = deduplicate(self.home, authorized=True)
        self.assertEqual(result['hardlinks_created'], 0)
        self.assertTrue(paths[1].is_symlink()); self.assertTrue(other.is_symlink())
        self.assertEqual(stat.S_IMODE(outside.stat().st_mode), 0o644)
    def test_external_hardlink_alias_cannot_become_a_shared_cache_authority(self):
        paths = self.duplicate(); outside = self.home / 'outside'; os.link(paths[0], outside)
        result = deduplicate(self.home, authorized=True)
        self.assertEqual(result['hardlinks_created'], 0)
        self.assertTrue(result['before']['protected_link_aliases'])
        self.assertEqual(stat.S_IMODE(outside.stat().st_mode), 0o600)
        self.assertNotEqual(paths[0].stat().st_ino, paths[1].stat().st_ino)
    def test_active_guest_or_cache_lock_prevents_every_mutation(self):
        paths = self.duplicate()
        for lock in (self.lock, self.cache / 'cache.lock'):
            with lock.open('a+') as stream:
                fcntl.flock(stream, fcntl.LOCK_EX)
                with self.assertRaisesRegex(ValueError, 'active'): deduplicate(self.home, authorized=True)
            self.assertNotEqual(paths[0].stat().st_ino, paths[1].stat().st_ino)
            self.assertEqual(stat.S_IMODE(paths[0].stat().st_mode), 0o600)
    def test_interrupted_atomic_replacement_retains_old_bytes_and_can_resume(self):
        paths = self.duplicate(); raw = paths[0].read_bytes(); old_inode = paths[1].stat().st_ino
        with patch('syncscan.cache_maintenance.os.replace', side_effect=OSError('authored interruption')):
            report = deduplicate(self.home, authorized=True)
        self.assertEqual(report['status'], 'partial'); self.assertFalse(report['all_preserved_content_hashes_verified'])
        self.assertEqual(paths[1].stat().st_ino, old_inode)
        self.assertEqual(paths[1].read_bytes(), raw)
        self.assertFalse(list(paths[1].parent.glob('.dedup-*')))
        self.assertEqual(deduplicate(self.home, authorized=True)['status'], 'completed')
    def test_archives_images_database_refs_unknown_partials_and_lab_runs_stay_untouched(self):
        self.duplicate()
        files = []
        for name in ('objects/reference-package', 'inspection/ford-reference-123456abcdef/image/apps.img', 'index.sqlite3', 'partial/unknown.download'):
            path = self.cache / name; path.parent.mkdir(parents=True, exist_ok=True); path.write_bytes(b'preserved ' + name.encode()); files.append(path)
        run = self.home / 'native-lab/runs/old-reference/internal.qcow2'; run.parent.mkdir(parents=True); run.write_bytes(b'preserved run'); files.append(run)
        vehicle = self.home / 'vehicles/private-profile/identity.json'; vehicle.parent.mkdir(parents=True); vehicle.write_bytes(b'must not be read'); files.append(vehicle)
        before = {p:(p.read_bytes(),p.stat().st_ino,p.stat().st_mode) for p in files}
        result = deduplicate(self.home, authorized=True)
        self.assertEqual(result['unknown_partials_removed'], 0)
        self.assertFalse(result['native_lab_runs_modified']); self.assertFalse(result['cache_refs_modified'])
        self.assertEqual(before,{p:(p.read_bytes(),p.stat().st_ino,p.stat().st_mode) for p in files})
    def test_entry_file_and_directory_depth_budgets_fail_closed(self):
        paths = self.duplicate()
        with patch('syncscan.cache_maintenance.MAX_FILE', 2):
            with self.assertRaises(ValueError): deduplicate(self.home, authorized=True)
        with patch('syncscan.cache_maintenance.MAX_FILES', 2):
            with self.assertRaises(ValueError): audit(self.home)
        with patch('syncscan.cache_maintenance.MAX_DEPTH', 2):
            with self.assertRaises(ValueError): audit(self.home)
        self.assertNotEqual(paths[0].stat().st_ino, paths[1].stat().st_ino)
    def test_linked_root_and_repository_destination_are_rejected(self):
        linked = Path(self.temporary.name) / 'alias'; linked.symlink_to(self.home)
        with self.assertRaises(ValueError): audit(linked)
        with self.assertRaises(ValueError): audit(ROOT)
    def test_noncontent_named_elf_is_not_deduplicated(self):
        self.duplicate()
        unknown = self.cache / 'inspection/ford-ABCD-14G381-XX-analysis/elf/arbitrary.elf'
        unknown.write_bytes(b'inert and preserved')
        mode = unknown.stat().st_mode
        deduplicate(self.home, authorized=True)
        self.assertEqual(unknown.read_bytes(), b'inert and preserved'); self.assertEqual(unknown.stat().st_mode, mode)


if __name__ == '__main__': unittest.main()
