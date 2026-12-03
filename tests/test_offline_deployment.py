"""Authored data only: native/Python interoperability and isolated activation."""
import ctypes as C
import hashlib
import hmac
import json
from pathlib import Path
import shutil
import stat
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch
from types import SimpleNamespace

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'tools'))
from syncscan import offline_deployment as offline
from syncscan.package import ROOT

KEY = b'K' * 32
VEHICLE = hashlib.sha256(b'authored synthetic vehicle').digest()
HARDWARE = hashlib.sha256(b'authored synthetic ARM Linux board').digest()
TRUST = {'key': KEY, 'vehicle': VEHICLE, 'hardware': HARDWARE}


class NativeTrust(C.Structure):
    _fields_ = [(n, C.c_uint8 * 32) for n in ('key', 'vehicle', 'hardware', 'base')] + [('generation', C.c_uint32), ('maximum_payload', C.c_uint64)]

class NativeResult(C.Structure):
    _fields_ = [('schema', C.c_uint16), ('category', C.c_uint16), ('files', C.c_uint32), ('generation', C.c_uint32), ('flags', C.c_uint32), ('payload_bytes', C.c_uint64), ('package_sha256', C.c_uint8 * 32)]


class OfflineTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.compiled = tempfile.TemporaryDirectory(); cls.addClassCleanup(cls.compiled.cleanup)
        library = Path(cls.compiled.name) / 'offline.so'
        compiler = shutil.which('cc')
        if compiler is None: raise RuntimeError('A host compiler is required for native offline parity')
        subprocess.run([compiler, '-std=c99', '-Wall', '-Wextra', '-Wpedantic', '-Werror', '-shared', '-fPIC', '-I', str(ROOT / 'core/include'), str(ROOT / 'core/src/offline.c'), '-o', str(library)], check=True, capture_output=True, timeout=60)
        cls.lib = C.CDLL(str(library)); cls.reader_type = C.CFUNCTYPE(C.c_size_t, C.c_void_p, C.POINTER(C.c_uint8), C.c_size_t)
        cls.lib.ss_offline_verify.argtypes = [cls.reader_type, C.c_void_p, C.POINTER(NativeTrust), C.POINTER(NativeResult)]
        cls.lib.ss_offline_verify.restype = C.c_int
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory(); self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name) / 'reference'
    def bundle(self, files=None, **kwargs): return offline.create_bundle(files or {'application.bin': b'authored inert executable fixture'}, **TRUST, **kwargs)
    def native(self, raw, *, key=KEY, vehicle=VEHICLE, hardware=HARDWARE, base=bytes(32), generation=0, chunk=17):
        position = 0
        def read(_, output, requested):
            nonlocal position
            n = min(requested, chunk, len(raw) - position)
            if n: C.memmove(output, raw[position:position + n], n)
            position += n; return n
        callback = self.reader_type(read); trust = NativeTrust(); result = NativeResult()
        for name, value in [('key', key), ('vehicle', vehicle), ('hardware', hardware), ('base', base)]: setattr(trust, name, (C.c_uint8 * 32).from_buffer_copy(value))
        trust.generation = generation; trust.maximum_payload = offline.MAX_PAYLOAD
        status = self.lib.ss_offline_verify(callback, None, C.byref(trust), C.byref(result))
        return status, result
    def state(self): return offline._signed_read(self.root / 'current.json', KEY)
    def activate(self, raw, **kwargs): return offline.activate(raw, self.root, **TRUST, simulation=True, **kwargs)
    def transaction(self):
        rows = [(p, offline._signed_read(p, KEY)) for p in (self.root / 'journals').glob('*.json')]
        return next(r['id'] for _, r in rows if r['operation'] == 'offline-reference-activation' and r['state'] == 'indeterminate')
    def test_all_categories_verify_in_native_streaming_core(self):
        self.assertEqual(offline.HEADER.size, 128); self.assertEqual(offline.RECORD.size, 104)
        for category, number in offline.CATEGORIES.items():
            with self.subTest(category=category):
                raw = self.bundle({'empty.dat': b'', 'resource.json': b'{"authored":true}'}, category=category)
                report = offline.verify_bundle(raw, **TRUST); status, native = self.native(raw, chunk=1)
                self.assertEqual(status, 0); self.assertEqual(native.category, number); self.assertEqual(native.files, 2)
                self.assertEqual(bytes(native.package_sha256).hex(), report['sha256']); self.assertNotIn('payloads', report)
                self.assertFalse(report['physical_execution'])
    def test_exact_identity_generation_and_base_are_independent_of_bundle(self):
        raw = self.bundle(); digest = hashlib.sha256(raw).digest()
        update = self.bundle({'gauges.json': b'{}'}, category='gauges', generation=2, base_digest=digest)
        self.assertEqual(self.native(update, base=digest, generation=1)[0], 0)
        offline.verify_bundle(update, **TRUST, current_generation=1, base_digest=digest)
        for changes in ({'key': b'X' * 32}, {'vehicle': b'X' * 32}, {'hardware': b'X' * 32}):
            with self.subTest(changes=list(changes)):
                self.assertNotEqual(self.native(raw, **changes)[0], 0)
                with self.assertRaises(ValueError): offline.verify_bundle(raw, **{**TRUST, **changes})
        for base, generation in [(bytes(32), 1), (digest, 0), (digest, 2)]:
            self.assertNotEqual(self.native(update, base=base, generation=generation)[0], 0)
            with self.assertRaises(ValueError): offline.verify_bundle(update, **TRUST, current_generation=generation, base_digest=base)
    def test_corruption_truncation_and_untrusted_key_cannot_authenticate(self):
        raw = self.bundle()
        for altered in (raw[:-1], raw + b'extra', raw[:240], raw[:232] + bytes([raw[232] ^ 1]) + raw[233:], raw[:-1] + bytes([raw[-1] ^ 1])):
            with self.assertRaises(ValueError): offline.verify_bundle(altered, **TRUST)
            self.assertNotEqual(self.native(altered)[0], 0)
        self.assertNotIn(KEY, raw)
    def test_unsupported_schema_and_metadata_limits_fail_closed(self):
        raw = bytearray(self.bundle())
        for offset, replacement in [(8, b'\2\0'), (10, b'\11\0'), (12, (33).to_bytes(4, 'little')), (116, (offline.MAX_PAYLOAD + 1).to_bytes(8, 'little')), (124, (2).to_bytes(4, 'little'))]:
            bad = bytearray(raw); bad[offset:offset + len(replacement)] = replacement; bad[-32:] = hmac.digest(KEY, bad[:-32], 'sha256')
            with self.assertRaises(ValueError): offline.verify_bundle(bytes(bad), **TRUST)
            self.assertNotEqual(self.native(bytes(bad))[0], 0)
    def test_paths_names_case_conflicts_and_links_are_refused(self):
        for name in ('../outside', '/absolute', 'a/b', '.hidden', 'a\\b', 'a..b', 'a' * 64):
            with self.assertRaises(ValueError): self.bundle({name: b'data'})
        with self.assertRaises(ValueError): self.bundle({'App.bin': b'a', 'app.bin': b'b'})
        source = Path(self.temp.name) / 'file'; source.write_bytes(b'private')
        link = source.with_suffix('.link'); link.symlink_to(source)
        with self.assertRaises(ValueError): self.bundle({'profile.json': link})
        with self.assertRaises(ValueError): offline.verify_bundle(link, **TRUST)
    def test_recomputed_mac_cannot_hide_invalid_payload_hash(self):
        raw = bytearray(self.bundle()); raw[232] ^= 1; raw[-32:] = hmac.digest(KEY, raw[:-32], 'sha256')
        with self.assertRaisesRegex(ValueError, 'hash'): offline.verify_bundle(bytes(raw), **TRUST)
        self.assertEqual(self.native(bytes(raw))[0], 6)
    def test_reading_native_crafted_package_and_known_crypto_vectors(self):
        payload = b'native-compatible authored data'; name = b'vehicle.json'.ljust(64, b'\0')
        prefix = offline.HEADER.pack(offline.MAGIC, 1, 2, 1, 1, VEHICLE, HARDWARE, bytes(32), len(payload), 0) + offline.RECORD.pack(name, len(payload), hashlib.sha256(payload).digest()) + payload
        raw = prefix + hmac.digest(KEY, prefix, 'sha256')
        self.assertEqual(offline.verify_bundle(raw, **TRUST)['category'], 'vehicle-profile'); self.assertEqual(self.native(raw)[0], 0)
    def test_reference_activation_and_incremental_updates_preserve_application(self):
        first = self.activate(self.bundle()); app = self.state()['categories']['application']['application.bin']
        second = self.activate(self.bundle({'gauges.json': b'{"page":1}'}, category='gauges', generation=2, base_digest=first['head']))
        state = self.state(); self.assertEqual(state['categories']['application']['application.bin'], app)
        self.assertEqual(state['generation'], 2); self.assertEqual(offline._signed_read(self.root / 'last-known-good.json', KEY)['generation'], 1)
        self.assertFalse(second['physical_execution']); self.assertEqual(len(list((self.root / 'objects').iterdir())), 2)
        with self.assertRaises(ValueError): self.activate(self.bundle())
    def test_physical_activation_and_unowned_roots_are_never_allowed(self):
        with self.assertRaises(ValueError): offline.activate(self.bundle(), self.root, **TRUST)
        self.assertFalse(self.root.exists())
        self.root.mkdir(); (self.root / 'owner-data').write_bytes(b'preserve')
        with self.assertRaises(ValueError): self.activate(self.bundle())
        self.assertEqual((self.root / 'owner-data').read_bytes(), b'preserve')
    def test_private_key_is_separate_reused_and_never_follows_links(self):
        path = Path(self.temp.name) / 'trust/key'; key = offline.private_key(path, create=True)
        self.assertEqual(len(key), 32); self.assertEqual(offline.private_key(path, create=True), key)
        self.assertEqual(stat.S_IMODE(path.stat().st_mode), 0o600)
        path.chmod(0o644)
        with self.assertRaises(ValueError): offline.private_key(path)
        path.unlink(); path.symlink_to(Path(self.temp.name) / 'outside')
        with self.assertRaises(ValueError): offline.private_key(path, create=True)
    def test_every_interruption_recovers_durably_and_repeated_recovery_is_idempotent(self):
        for point in ('after-journal', 'after-stage', 'before-activate', 'after-activate', 'after-readback'):
            with self.subTest(point=point):
                self.root = Path(self.temp.name) / point
                with self.assertRaises(InterruptedError): self.activate(self.bundle(), fault=point)
                transaction = self.transaction()
                with self.assertRaises(ValueError): self.activate(self.bundle())
                recovered = offline.recover(self.root, transaction, **TRUST, simulation=True)
                self.assertEqual(recovered['status'], 'recovered-reference'); self.assertEqual(self.state()['generation'], 0)
                self.assertEqual(offline.recover(self.root, transaction, **TRUST, simulation=True)['status'], 'already-recovered')
                self.assertFalse(any(self.root.glob('.stage-*')))
    def test_interrupted_restoration_resumes_the_same_recovery_transaction(self):
        with self.assertRaises(InterruptedError): self.activate(self.bundle(), fault='after-activate')
        transaction = self.transaction()
        with self.assertRaises(InterruptedError): offline.recover(self.root, transaction, **TRUST, simulation=True, fault='after-restore')
        self.assertEqual(self.state()['generation'], 0)
        recovered = offline.recover(self.root, transaction, **TRUST, simulation=True)
        self.assertEqual(recovered['status'], 'recovered-reference')
        rows = [offline._signed_read(p, KEY) for p in (self.root / 'journals').glob('*.json')]
        self.assertEqual(len([r for r in rows if r['operation'] == 'offline-reference-recovery']), 1)
        self.assertTrue(all(r['state'] in ('completed', 'recovered') for r in rows))
    def test_scoped_undo_preserves_later_unrelated_category_and_is_idempotent(self):
        first = self.activate(self.bundle())
        self.activate(self.bundle({'gauges.json': b'{}'}, category='gauges', generation=2, base_digest=first['head']))
        result = offline.undo(self.root, first['transaction'], **TRUST, simulation=True)
        self.assertEqual(result['generation'], 3); self.assertIn('gauges.json', self.state()['categories']['gauges'])
        self.assertNotIn('application.bin', self.state()['categories']['application'])
        self.assertEqual(offline.undo(self.root, first['transaction'], **TRUST, simulation=True)['status'], 'already-undone')
    def test_undo_conflict_wrong_recovery_target_and_tampered_journal_block(self):
        first = self.activate(self.bundle())
        self.activate(self.bundle({'application.bin': b'new data'}, generation=2, base_digest=first['head']))
        with self.assertRaisesRegex(ValueError, 'conflict'): offline.undo(self.root, first['transaction'], **TRUST, simulation=True)
        path = self.root / 'journals' / (first['transaction'] + '.json'); raw = json.loads(path.read_text()); raw['record']['state'] = 'indeterminate'; path.write_text(json.dumps(raw))
        with self.assertRaises(ValueError): offline.recover(self.root, first['transaction'], **TRUST, simulation=True)
        with self.assertRaises(ValueError): offline.undo(self.root, first['transaction'], **{**TRUST, 'hardware': b'X' * 32}, simulation=True)
    def test_storage_reserve_and_active_file_integrity_are_enforced(self):
        with self.assertRaisesRegex(ValueError, 'reserve'): self.activate(self.bundle(), quota_bytes=8 * 1024**2)
        self.assertFalse((self.root / 'current.json').exists())
        first = self.activate(self.bundle()); state = self.state(); ref = state['categories']['application']['application.bin']
        path = self.root / 'objects' / ref['object'] / 'application.bin'; path.write_bytes(b'changed')
        with self.assertRaises(ValueError): self.activate(self.bundle({'gauges.json': b'{}'}, category='gauges', generation=2, base_digest=first['head']))
    def test_corrupted_new_files_can_recover_only_to_verified_previous_state(self):
        with self.assertRaises(InterruptedError): self.activate(self.bundle(), fault='after-activate')
        transaction = self.transaction(); state = self.state(); ref = state['categories']['application']['application.bin']
        (self.root / 'objects' / ref['object'] / 'application.bin').write_bytes(b'corrupted new installation')
        result = offline.recover(self.root, transaction, **TRUST, simulation=True)
        self.assertEqual(result['status'], 'recovered-reference'); self.assertEqual(self.state()['generation'], 0)
    def test_unexpected_stage_files_are_preserved_and_recovery_stays_unresolved(self):
        with self.assertRaises(InterruptedError): self.activate(self.bundle(), fault='after-stage')
        transaction = self.transaction(); extra = self.root / ('.stage-' + transaction) / 'unidentified.dat'; extra.write_bytes(b'preserve')
        with self.assertRaisesRegex(ValueError, 'Unexpected'): offline.recover(self.root, transaction, **TRUST, simulation=True)
        self.assertEqual(extra.read_bytes(), b'preserve')
        with self.assertRaises(ValueError): self.activate(self.bundle())
    def test_payload_storage_budget_and_protected_key_directories_fail_before_mutation(self):
        with self.assertRaises(ValueError): self.bundle({'large.dat': b'x' * (offline.MAX_PAYLOAD + 1)})
        for directory in (Path.home(), Path(tempfile.gettempdir()).resolve()):
            with self.assertRaises(ValueError): offline.private_key(directory / 'syncscan-must-not-create.key', create=True)
        self.assertFalse((Path.home() / 'syncscan-must-not-create.key').exists())
    def test_factory_payload_uses_only_private_vin_associated_verified_archive(self):
        from syncscan.vehicle_onboarding import import_factory
        vin = '1FTFW1ET0GFA00000'
        raw = ('<AS_BUILT_DATA><VEHICLE><VIN>' + vin + '</VIN><BCE_MODULE><DATA LABEL="7D0-01-01"><CODE>0000</CODE><CODE>0000</CODE><CODE>0000</CODE></DATA></BCE_MODULE></VEHICLE></AS_BUILT_DATA>').encode()
        home = Path(self.temp.name) / 'manager'; import_factory(home, 'synthetic', vin, raw, authorized=True)
        files, provenance = offline.factory_files(home, 'synthetic')
        self.assertEqual(files['factory.ab'], raw); self.assertNotIn(vin, json.dumps(provenance))
        self.assertFalse(provenance['current_configuration']); self.assertIn('unqualified', provenance['checksum_validation'])
        package = offline.create_bundle(files, key=KEY, vehicle=provenance['vehicle_digest'], hardware=HARDWARE, category='factory-asbuilt')
        self.assertEqual(offline.verify_bundle(package, key=KEY, vehicle=provenance['vehicle_digest'], hardware=HARDWARE)['category'], 'factory-asbuilt')
        (home / 'vehicles/synthetic/factory.ab').write_bytes(raw + b'changed')
        with self.assertRaises(ValueError): offline.factory_files(home, 'synthetic')
    def test_canonical_factory_provider_is_preferred_without_stale_fallback(self):
        from syncscan.factory_provider import FactoryProvider
        from syncscan.integrity import atomic_json
        vin = '1FTFW1ET0GFA00000'; home = Path(self.temp.name) / 'canonical'
        atomic_json(home / 'vehicles/profile/identity.json', {'vin': vin})
        source = Path(self.temp.name) / 'source.ab'
        source.write_text('<AS_BUILT_DATA><VEHICLE><VIN>' + vin + '</VIN><BCE_MODULE><DATA LABEL="7D0-01-01"><CODE>0000</CODE></DATA></BCE_MODULE></VEHICLE></AS_BUILT_DATA>')
        provider = FactoryProvider(home); provider.import_file('profile', source, source='Owner-authorized official download')
        files, provenance = offline.factory_files(home, 'profile')
        self.assertEqual(set(files), {'factory.ab', 'factory-normalized.json', 'factory-provenance.json'})
        self.assertEqual(provenance['vehicle_digest'], hashlib.sha256(vin.encode()).hexdigest())
        self.assertFalse(provenance['physical_execution'])
        # A bad canonical index cannot silently select an old legacy factory.ab.
        (home / 'vehicles/profile/factory.ab').write_bytes(source.read_bytes())
        (home / 'vehicles/profile/factory-provider/latest.json').write_text('{"tampered":true}')
        with self.assertRaises(ValueError): offline.factory_files(home, 'profile')
    def test_actual_host_free_space_is_checked_before_staging(self):
        with patch('syncscan.offline_deployment.shutil.disk_usage', return_value=SimpleNamespace(free=0)):
            with self.assertRaisesRegex(ValueError, 'reserve'): self.activate(self.bundle())
        self.assertFalse((self.root / 'current.json').exists())
        self.assertEqual(list((self.root / 'journals').iterdir()), [])
    def test_manager_physical_plan_has_no_inferred_readiness_or_private_identity(self):
        result = offline.plan(Path(self.temp.name) / 'manager', 'synthetic-profile', 'factory-asbuilt')
        self.assertFalse(result['deployment_ready']); self.assertFalse(result['physical_execution']); self.assertFalse(result['package_created'])
        self.assertFalse(result['authentication']['key_embedded']); self.assertEqual(len(result['blockers']), 2)

if __name__ == '__main__': unittest.main()
