import importlib.util
from pathlib import Path
import tempfile
import unittest
import zipfile

spec=importlib.util.spec_from_file_location('build_manager',Path(__file__).resolve().parents[1]/'tools/build_manager.py')
builder=importlib.util.module_from_spec(spec);spec.loader.exec_module(builder)


class InstallationBackupTests(unittest.TestCase):
    def test_rollback_copy_is_verified_archive_not_another_launchable_app(self):
        with tempfile.TemporaryDirectory() as folder:
            root=Path(folder);app=root/'Old.app';p=app/'Contents/MacOS/application';p.parent.mkdir(parents=True);p.write_bytes(b'previous executable bytes')
            archive=root/'rollback.zip';builder.archive_installation(app,archive)
            with zipfile.ZipFile(archive) as stored:
                self.assertIsNone(stored.testzip())
                self.assertEqual(stored.read('Old.app/Contents/MacOS/application'),p.read_bytes())
            self.assertEqual(p.read_bytes(),b'previous executable bytes')
            self.assertFalse((root/'rollback.staging.zip').exists())
    def test_linked_backup_destination_is_protected(self):
        with tempfile.TemporaryDirectory() as folder:
            root=Path(folder);app=root/'Old.app';app.mkdir();target=root/'important';target.write_text('preserve');link=root/'rollback.zip';link.symlink_to(target)
            with self.assertRaises(RuntimeError):builder.archive_installation(app,link)
            self.assertEqual(target.read_text(),'preserve')
