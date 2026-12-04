"""Real worker processes must not serialize independent lab and USB activity."""
import fcntl
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

from syncscan.manager_store import Store


class WorkerCoordinationTests(unittest.TestCase):
    def test_lab_report_does_not_wait_for_usb_or_interrupt_its_preparation(self):
        with tempfile.TemporaryDirectory() as folder:
            home = Path(folder)
            store = Store(home)
            with store.db:
                store.db.execute("INSERT INTO preparations VALUES(?,?,?,?,?,?,?,?)",
                                 ('test', 'profile', 'package', 'disk-test', 'identity',
                                  'preparing', 'now', '{}'))
            store.close()
            worker = Path(__file__).resolve().parents[1] / 'tools/manager_worker.py'
            with (home / 'operation.lock').open('a+') as lock:
                fcntl.flock(lock, fcntl.LOCK_EX)
                result = subprocess.run([sys.executable, str(worker), '--home', str(home)],
                                        input=json.dumps({'action': 'lab-report'}),
                                        text=True, capture_output=True, timeout=10)
                self.assertEqual(result.returncode, 0, result.stderr + result.stdout)
                self.assertTrue(json.loads(result.stdout)['ok'])
            store = Store(home)
            self.assertEqual(store.rows('preparations')[0]['state'], 'preparing')
            store.close()

    def test_usb_refresh_still_waits_for_its_coordinator(self):
        with tempfile.TemporaryDirectory() as folder:
            home = Path(folder)
            worker = Path(__file__).resolve().parents[1] / 'tools/manager_worker.py'
            with (home / 'operation.lock').open('a+') as lock:
                fcntl.flock(lock, fcntl.LOCK_EX)
                proc = subprocess.Popen([sys.executable, str(worker), '--home', str(home)],
                                        stdin=subprocess.PIPE, stdout=subprocess.PIPE,
                                        stderr=subprocess.PIPE, text=True)
                try:
                    with self.assertRaises(subprocess.TimeoutExpired):
                        proc.communicate(json.dumps({'action': 'refresh'}), timeout=0.5)
                finally:
                    proc.terminate()
                    proc.communicate(timeout=5)
