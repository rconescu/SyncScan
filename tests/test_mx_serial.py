"""Actual virtual-PTY bytes; no Bluetooth, OBD socket or physical device is opened."""
import ctypes
import os
from pathlib import Path
import pty
import select
import subprocess
import sys
import tempfile
import threading
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'tools'))
from syncscan.mx_serial import VirtualMXSession, AdapterError, HARDWARE, FIRMWARE, READ_PID, READ_VIN

ROOT = Path(__file__).resolve().parents[1]


class Fixture:
    def __init__(self, library, *, hardware=b'OBDLink MX r1.7', no_prompt=False, unsupported_ms=False):
        self.master, self.slave = pty.openpty()
        self.session = VirtualMXSession(self.slave, library)
        self.hardware, self.no_prompt, self.unsupported_ms = hardware, no_prompt, unsupported_ms
        self.requests = []
        self.stop = threading.Event(); self.network = 0
        self.worker = threading.Thread(target=self.serve, daemon=True)
        self.worker.start()
    def serve(self):
        pending = b''
        try:
            os.write(self.master, b'ELM327 v1.4b\r>')
            while not self.stop.is_set():
                if not select.select([self.master], [], [], .05)[0]: continue
                raw = os.read(self.master, 256)
                if not raw: return
                pending += raw
                if len(pending) > 256: return
                while b'\r' in pending:
                    command, pending = pending.split(b'\r', 1)
                    self.requests.append(command)
                    if self.no_prompt:
                        os.write(self.master, b'partial')
                        continue
                    if command == b'STDI': reply = self.hardware
                    elif command == b'STI': reply = b'STN1150 v5.6.19'
                    elif command in (b'ATE0', b'ATL0', b'ATS1', b'ATH0', b'STPTO 1000'): reply = b'OK'
                    elif command.startswith(b'STP '):
                        value = int(command[4:])
                        if self.unsupported_ms and value in (53, 54): reply = b'?'
                        else: self.network = value; reply = b'OK'
                    elif command == b'STPR': reply = str(self.network).encode()
                    elif command == b'010C': reply = b'41 0C 1A F8'
                    elif command == b'010D': reply = b'NO DATA'
                    elif command == b'0100': reply = b'41 00 BE 3E B8 13'
                    elif command == b'0902': reply = b'49 02 01 ' + b' '.join(f'{b:02X}'.encode() for b in b'1FTFW1ET0GFA00000')
                    else: reply = b'?'
                    # Split CR/prompt reception across real UART reads.
                    os.write(self.master, reply + b'\r'); os.write(self.master, b'>')
        except OSError:
            return
    def close(self):
        self.stop.set(); self.session.close(); self.worker.join(1)
        os.close(self.slave)
        if self.master >= 0: os.close(self.master)
        if self.worker.is_alive(): raise AssertionError('Virtual adapter thread leaked')


class VirtualMXTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.compiled = tempfile.TemporaryDirectory(prefix='syncscan-mx-tests-')
        cls.addClassCleanup(cls.compiled.cleanup)
        library = Path(cls.compiled.name) / ('mx.dylib' if sys.platform == 'darwin' else 'mx.so')
        compiler = '/usr/bin/cc' if Path('/usr/bin/cc').exists() else 'cc'
        subprocess.run([compiler, '-std=c99', '-O2', '-Wall', '-Wextra', '-Wpedantic', '-Werror',
                        '-dynamiclib' if sys.platform == 'darwin' else '-shared', '-fPIC', '-I', str(ROOT / 'core/include'),
                        str(ROOT / 'core/src/protocol.c'), str(ROOT / 'core/src/obdlink.c'), '-o', str(library)],
                       check=True, capture_output=True, timeout=60)
        cls.library = ctypes.CDLL(str(library))
    def fixture(self, **kwargs):
        value = Fixture(self.library, **kwargs); self.addCleanup(value.close)
        value.session.await_prompt()
        return value
    def test_original_identity_initialization_and_read_over_actual_pty(self):
        rig = self.fixture(); result = rig.session.initialize()
        self.assertEqual(result['hardware'], 'OBDLink MX r1.7')
        self.assertEqual(result['firmware'], 'STN1150 v5.6.19')
        self.assertFalse(result['physical_connected']); self.assertFalse(result['bluetooth_connected'])
        self.assertEqual(rig.session.select_network('hs-11')['reported_network'], 33)
        self.assertEqual(rig.session.transact(READ_PID, 12)['payload'], bytes.fromhex('410C1AF8'))
        self.assertEqual(rig.session.transact(READ_PID, 0)['payload'], bytes.fromhex('4100BE3EB813'))
        self.assertEqual(rig.session.transact(READ_VIN)['payload'][3:], b'1FTFW1ET0GFA00000')
        self.assertEqual(rig.session.capabilities()['observed_presets'], [33])
        self.assertEqual(rig.requests[:2], [b'STDI', b'STI'])
        self.assertNotIn(b'ATZ', rig.requests); self.assertNotIn(b'', rig.requests)
    def test_mx_plus_and_wifi_are_not_substituted(self):
        for identity in (b'OBDLink MX+ r3.2.1', b'OBDLink MX Wi-Fi r1.2', b'OBDLink LX r1.2'):
            with self.subTest(identity=identity):
                rig = self.fixture(hardware=identity)
                with self.assertRaises(AdapterError) as failure: rig.session.initialize()
                self.assertEqual(failure.exception.status, -6)
                self.assertEqual(rig.requests, [b'STDI'])
    def test_timeout_invalidates_connection_and_does_not_retry(self):
        rig = self.fixture(no_prompt=True)
        with self.assertRaises(AdapterError) as failure: rig.session.transact(HARDWARE, timeout_ms=50)
        self.assertEqual(failure.exception.status, -3)
        with self.assertRaises(AdapterError): rig.session.transact(HARDWARE)
        self.assertEqual(rig.requests, [b'STDI'])
    def test_unknown_read_and_raw_command_cannot_reach_uart(self):
        rig = self.fixture()
        with self.assertRaises(AdapterError): rig.session.transact(999)
        with self.assertRaises(AdapterError): rig.session.transact(READ_PID, 12)
        self.assertEqual(rig.requests, [])
        rig.session.initialize(); before = list(rig.requests)
        with self.assertRaises(AdapterError): rig.session.transact(READ_PID, 255)
        with self.assertRaises(ValueError): rig.session.transact('ATZ')
        with self.assertRaises(ValueError): rig.session.transact(HARDWARE, timeout_ms=5001)
        with self.assertRaises(ValueError): rig.session.select_network('arbitrary')
        self.assertEqual(rig.requests, before)
    def test_network_support_is_observed_and_no_data_is_explicit(self):
        rig = self.fixture(unsupported_ms=True); rig.session.initialize()
        with self.assertRaises(AdapterError) as failure: rig.session.select_network('ms-11')
        self.assertEqual(failure.exception.status, -6)
        self.assertEqual(rig.session.capabilities()['observed_presets'], [])
        rig.session.select_network('hs-29')
        self.assertEqual(rig.session.capabilities()['observed_presets'], [34])
        with self.assertRaises(AdapterError) as failure: rig.session.transact(READ_PID, 13)
        self.assertEqual(failure.exception.status, -5)
    def test_only_pseudoterminals_enter_the_virtual_bridge(self):
        read, write = os.pipe()
        try:
            with self.assertRaises(OSError): VirtualMXSession(read, self.library)
        finally: os.close(read); os.close(write)
    def test_disconnect_clears_observed_capabilities_and_is_idempotent(self):
        rig = self.fixture(); rig.session.initialize(); rig.session.select_network('ms-29')
        self.assertEqual(rig.session.capabilities()['observed_presets'], [54])
        rig.session.close(); rig.session.close()
        self.assertEqual(rig.session.capabilities()['observed_presets'], [])
        with self.assertRaises(ValueError): rig.session.transact(HARDWARE)
    def test_peer_removal_invalidates_native_identity_and_presets(self):
        rig = self.fixture(); rig.session.initialize(); rig.session.select_network('hs-11')
        rig.stop.set(); rig.worker.join(1)
        os.close(rig.master); rig.master = -1
        with self.assertRaises(AdapterError) as failure: rig.session.transact(READ_PID, 12)
        self.assertEqual(failure.exception.status, -4)
        self.assertEqual(rig.session.capabilities()['observed_presets'], [])


if __name__ == '__main__': unittest.main()
