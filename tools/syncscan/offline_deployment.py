"""Authenticated SSPK070 data bundles and isolated reference activation.

No network client or physical APIM mutation adapter is present. Authentication
uses an independently provisioned 32-byte key, never a key supplied by a bundle.
"""
import hashlib
import hmac
import json
import os
from pathlib import Path
import re
import secrets
import shutil
import stat
import struct
import tempfile
import time
import uuid

from .assurance import private_root, bounded_read
from .integrity import atomic_json, sync_directory
from .package import ROOT

MAGIC = b'SSPK070\0'
HEADER = struct.Struct('<8sHHII32s32s32sQI')
RECORD = struct.Struct('<64sQ32s')
SCHEMA = 1
MAX_FILES = 32
MAX_PAYLOAD = 32 * 1024**2
MAX_CONTAINER = HEADER.size + MAX_FILES * RECORD.size + MAX_PAYLOAD + 32
ZERO = bytes(32)
CATEGORIES = {'application': 1, 'vehicle-profile': 2, 'factory-asbuilt': 3,
              'knowledge': 4, 'diagnostics': 5, 'services': 6, 'gauges': 7, 'recovery': 8}
NAMES = re.compile(r'[A-Za-z0-9][A-Za-z0-9_.-]{0,62}\Z')
HEX = re.compile(r'[a-f0-9]{64}\Z')


def _digest(value, *, zero=False):
    if isinstance(value, str) and HEX.fullmatch(value): value = bytes.fromhex(value)
    if not isinstance(value, bytes) or len(value) != 32 or (not zero and value == ZERO):
        raise ValueError('Expected a nonzero 32-byte trusted identity or key')
    return value


def _name(value):
    if not isinstance(value, str) or not NAMES.fullmatch(value) or '..' in value:
        raise ValueError('Unsafe offline payload name')
    return value


def _bytes(source, limit=MAX_CONTAINER):
    if isinstance(source, bytes): raw = source
    else:
        path = Path(source)
        if any(p.is_symlink() and str(p) not in ('/tmp', '/var') for p in (path, *path.parents)):
            raise ValueError('Symlinked offline input')
        fd = os.open(path, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK)
        with os.fdopen(fd, 'rb') as stream:
            info = os.fstat(stream.fileno())
            if not stat.S_ISREG(info.st_mode) or info.st_size > limit:
                raise ValueError('Offline input must be a bounded regular file')
            raw = stream.read(limit + 1)
    if len(raw) > limit: raise ValueError('Offline input exceeds its byte limit')
    return raw


def create_bundle(files, *, key, vehicle, hardware, category='application', generation=1, base_digest=None):
    """Construct inert bytes. Possession of these bytes does not enable execution."""
    key, vehicle, hardware = _digest(key), _digest(vehicle), _digest(hardware)
    base = _digest(base_digest, zero=True) if base_digest is not None else ZERO
    if category not in CATEGORIES or type(generation) is not int or not 1 <= generation <= 0xffffffff:
        raise ValueError('Unsupported offline category or generation')
    if (generation == 1) != (base == ZERO): raise ValueError('Initial and incremental baselines must be explicit')
    if not isinstance(files, dict) or not 1 <= len(files) <= MAX_FILES:
        raise ValueError('Offline payload file count exceeds its bound')
    seen = set(); entries = []; total = 0
    for name, source in sorted(files.items()):
        _name(name)
        if name.casefold() in seen: raise ValueError('Case-conflicting offline payload names')
        seen.add(name.casefold()); raw = _bytes(source, MAX_PAYLOAD)
        total += len(raw)
        if total > MAX_PAYLOAD: raise ValueError('Offline payload storage limit exceeded')
        entries.append((name, raw))
    body = bytearray(HEADER.pack(MAGIC, SCHEMA, CATEGORIES[category], len(entries), generation,
                                vehicle, hardware, base, total, int(generation > 1)))
    for name, raw in entries:
        body.extend(RECORD.pack(name.encode('ascii').ljust(64, b'\0'), len(raw), hashlib.sha256(raw).digest()))
        body.extend(raw)
    body.extend(hmac.digest(key, body, 'sha256'))
    return bytes(body)


def _decode(source, *, key, vehicle, hardware, current_generation=0, base_digest=None, maximum_payload=MAX_PAYLOAD):
    key, vehicle, hardware = _digest(key), _digest(vehicle), _digest(hardware)
    base = _digest(base_digest, zero=True) if base_digest is not None else ZERO
    if type(current_generation) is not int or not 0 <= current_generation < 0xffffffff:
        raise ValueError('Invalid current offline generation')
    if type(maximum_payload) is not int or not 0 < maximum_payload <= MAX_PAYLOAD:
        raise ValueError('Invalid offline payload budget')
    raw = _bytes(source)
    if len(raw) < HEADER.size + RECORD.size + 32: raise ValueError('Truncated offline container')
    magic, schema, category, count, generation, observed_vehicle, observed_hardware, observed_base, total, flags = HEADER.unpack_from(raw)
    if magic != MAGIC or schema != SCHEMA or category not in CATEGORIES.values() or not 1 <= count <= MAX_FILES or flags not in (0, 1):
        raise ValueError('Unsupported or malformed offline container')
    if total > maximum_payload: raise ValueError('Offline payload storage limit exceeded')
    if not hmac.compare_digest(observed_vehicle, vehicle) or not hmac.compare_digest(observed_hardware, hardware):
        raise ValueError('Vehicle or hardware identity mismatch')
    if generation != current_generation + 1 or not hmac.compare_digest(observed_base, base) or (current_generation == 0 and base != ZERO) or flags != int(current_generation > 0):
        raise ValueError('Offline generation or baseline conflict')
    if not hmac.compare_digest(hmac.digest(key, raw[:-32], 'sha256'), raw[-32:]):
        raise ValueError('Offline package authentication failed')
    offset = HEADER.size; size_sum = 0; seen = set(); payloads = {}; records = []
    for _ in range(count):
        if offset + RECORD.size > len(raw) - 32: raise ValueError('Truncated offline record')
        encoded, length, expected = RECORD.unpack_from(raw, offset); offset += RECORD.size
        if b'\0' not in encoded: raise ValueError('Unterminated offline payload name')
        name, padding = encoded.split(b'\0', 1)
        if padding != bytes(len(padding)): raise ValueError('Noncanonical offline payload name')
        try: name = _name(name.decode('ascii'))
        except UnicodeError: raise ValueError('Non-ASCII offline payload name') from None
        if name.casefold() in seen: raise ValueError('Case-conflicting offline payload names')
        seen.add(name.casefold())
        if length > maximum_payload - size_sum or length > total - size_sum or offset + length > len(raw) - 32:
            raise ValueError('Truncated or excessive offline payload')
        data = raw[offset:offset + length]; offset += length; size_sum += length
        if not hmac.compare_digest(hashlib.sha256(data).digest(), expected): raise ValueError('Offline content hash mismatch')
        payloads[name] = data; records.append({'name': name, 'bytes': length, 'sha256': expected.hex()})
    if size_sum != total or offset != len(raw) - 32: raise ValueError('Offline container trailing bytes or size mismatch')
    report = {'schema_version': schema, 'format': 'SSPK070', 'category': next(k for k, v in CATEGORIES.items() if v == category),
              'generation': generation, 'files': records, 'payload_bytes': total, 'container_bytes': len(raw),
              'vehicle_digest': vehicle.hex(), 'hardware_digest': hardware.hex(), 'base_digest': base.hex(),
              'sha256': hashlib.sha256(raw).hexdigest(), 'authentication': 'HMAC-SHA256 with independent provisioned key',
              'authenticated': True, 'incremental': bool(flags), 'physical_execution': False}
    return report, payloads


def verify_bundle(source, **trust):
    """Return metadata only after authentication, bounds, identity and hash checks."""
    return _decode(source, **trust)[0]


def _write(path, raw):
    path = Path(path)
    if path.is_symlink(): raise ValueError('Symlinked offline output')
    fd, name = tempfile.mkstemp(prefix='.offline-', dir=path.parent)
    try:
        os.fchmod(fd, 0o600)
        with os.fdopen(fd, 'wb') as stream: stream.write(raw); stream.flush(); os.fsync(stream.fileno())
        os.replace(name, path); sync_directory(path.parent)
    finally:
        if os.path.exists(name): os.unlink(name)


def private_key(path, *, create=False):
    """Key stays outside a bundle and Git; callers must provision target trust separately."""
    path = Path(path).absolute()
    if path.is_relative_to(ROOT): raise ValueError('Offline trust keys must remain outside Git')
    parent = path.parent
    allowed = (parent.resolve().is_relative_to(Path.home().resolve()) or parent.resolve().is_relative_to(Path(tempfile.gettempdir()).resolve()))
    if not allowed or parent in (Path.home(), Path(tempfile.gettempdir()).resolve()): raise ValueError('Select an owned private trust directory')
    if parent.exists() and (not parent.is_dir() or stat.S_IMODE(parent.stat().st_mode) & 0o077): raise ValueError('Existing trust directory must already be private')
    private_root(parent)
    if create:
        try:
            fd = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW, 0o600)
            with os.fdopen(fd, 'wb') as stream: stream.write(secrets.token_bytes(32)); stream.flush(); os.fsync(stream.fileno())
            sync_directory(path.parent)
        except FileExistsError: pass
    raw = _bytes(path, 32)
    if stat.S_IMODE(path.stat().st_mode) & 0o077 or path.stat().st_nlink != 1: raise ValueError('Offline trust key permissions and identity must be private')
    return _digest(raw)


def _canonical(value): return json.dumps(value, sort_keys=True, separators=(',', ':'), allow_nan=False).encode()
def _signed_write(path, value, key): atomic_json(path, {'record': value, 'hmac': hmac.digest(key, _canonical(value), 'sha256').hex()})
def _signed_read(path, key):
    value = bounded_read(path)
    if not isinstance(value, dict) or set(value) != {'record', 'hmac'} or not isinstance(value['hmac'], str) or not HEX.fullmatch(value['hmac']) or not hmac.compare_digest(hmac.digest(key, _canonical(value['record']), 'sha256').hex(), value['hmac']):
        raise ValueError('Offline state or transaction integrity failed')
    return value['record']


def _simulation_root(root, simulation):
    if simulation is not True: raise ValueError('Physical offline activation is unavailable; only an isolated reference is implemented')
    root = Path(root).absolute()
    allowed = root.resolve().is_relative_to(Path.home().resolve()) or root.resolve().is_relative_to(Path(tempfile.gettempdir()).resolve())
    if not allowed or root in (Path.home(), Path(tempfile.gettempdir()).resolve()) or root.is_relative_to(ROOT) or any(root == Path(p) or root.is_relative_to(p) for p in ('/dev', '/fs', '/Volumes', '/System', '/Applications')):
        raise ValueError('Offline reference storage cannot target the repository, radio or protected volumes')
    if root.is_symlink(): raise ValueError('Symlinked offline reference root')
    marker = root / 'syncscan-offline-simulation.json'
    if root.exists() and any(root.iterdir()) and not marker.is_file(): raise ValueError('Refusing an unowned reference directory')
    root = private_root(root)
    if marker.exists():
        owner = bounded_read(marker)
        if owner.get('kind') != 'syncscan-offline-reference-only' or owner.get('physical_execution') is not False: raise ValueError('Invalid reference ownership marker')
    else: atomic_json(marker, {'kind': 'syncscan-offline-reference-only', 'physical_execution': False})
    for name in ('objects', 'journals'): private_root(root / name)
    return root


def _usage(root):
    total = 0; count = 0
    for folder, dirs, files in os.walk(root, followlinks=False):
        if len(Path(folder).relative_to(root).parts) > 4: raise ValueError('Offline reference depth exceeded')
        for name in dirs + files:
            path = Path(folder) / name
            if path.is_symlink(): raise ValueError('Symlinked offline reference content')
        for name in files:
            info = (Path(folder) / name).stat(); count += 1
            if count > 4096 or not stat.S_ISREG(info.st_mode) or info.st_nlink != 1: raise ValueError('Offline reference file bound or identity failed')
            total += info.st_size
    return total


def _state(root, key, vehicle, hardware):
    path = root / 'current.json'
    value = _signed_read(path, key) if path.exists() else {'schema_version': 1, 'generation': 0, 'head': ZERO.hex(), 'vehicle': vehicle.hex(), 'hardware': hardware.hex(), 'categories': {}}
    if value.get('vehicle') != vehicle.hex() or value.get('hardware') != hardware.hex() or type(value.get('generation')) is not int or not 0 <= value['generation'] <= 0xffffffff or not HEX.fullmatch(value.get('head', '')):
        raise ValueError('Offline reference identity or state failed')
    return value


def _refs(root, state):
    categories = state.get('categories')
    if not isinstance(categories, dict) or set(categories) - CATEGORIES.keys(): raise ValueError('Invalid offline category state')
    for files in categories.values():
        if not isinstance(files, dict) or len(files) > MAX_FILES: raise ValueError('Invalid offline file state')
        for name, ref in files.items():
            _name(name)
            if not isinstance(ref, dict) or set(ref) != {'object', 'sha256', 'bytes'} or not HEX.fullmatch(ref.get('object', '')) or not HEX.fullmatch(ref.get('sha256', '')) or type(ref.get('bytes')) is not int or not 0 <= ref['bytes'] <= MAX_PAYLOAD:
                raise ValueError('Unsafe offline object reference')
            path = root / 'objects' / ref['object'] / name
            raw = _bytes(path, MAX_PAYLOAD)
            if len(raw) != ref['bytes'] or hashlib.sha256(raw).hexdigest() != ref['sha256']: raise ValueError('Activated offline file read-back mismatch')


def _journals(root, key):
    paths = list((root / 'journals').glob('*.json'))
    if len(paths) >= 64 or sum(p.stat().st_size for p in paths) >= 4 * 1024**2:
        raise ValueError('Offline recovery history capacity exhausted; records preserved')
    records = []
    for path in paths:
        if str(uuid.UUID(path.stem)) != path.stem: raise ValueError('Invalid offline journal identity')
        records.append(_signed_read(path, key))
    return records


def _journal_capacity(root, record, *, reserve_records=0):
    paths = list((root / 'journals').glob('*.json'))
    encoded = json.dumps({'record': record, 'hmac': '0' * 64}, indent=2, sort_keys=True, allow_nan=False).encode()
    # Reserve future state/ref fields and an independent recovery record before
    # a new mutation. Exhaustion preserves unresolved records and blocks work.
    required = len(encoded) + 1024
    if len(paths) + 1 + reserve_records > 64 or sum(p.stat().st_size for p in paths) + required * (1 + reserve_records) > 4 * 1024**2 or shutil.disk_usage(root).free < required * (1 + reserve_records) + 65536:
        raise ValueError('Offline journal and independent recovery capacity unavailable')


def _fault(point, selected):
    if selected == point: raise InterruptedError('Deterministic reference interruption: ' + point)


def activate(source, root, *, key, vehicle, hardware, simulation=False, fault=None, quota_bytes=128 * 1024**2):
    key, vehicle, hardware = _digest(key), _digest(vehicle), _digest(hardware)
    root = _simulation_root(root, simulation); used = _usage(root)
    previous = _state(root, key, vehicle, hardware); _refs(root, previous)
    records = _journals(root, key)
    if any(r.get('state') not in ('completed', 'recovered', 'undone') for r in records): raise ValueError('Unresolved offline transaction requires reconciliation')
    report, payloads = _decode(source, key=key, vehicle=vehicle, hardware=hardware, current_generation=previous['generation'], base_digest=previous['head'])
    if type(quota_bytes) is not int or not 8 * 1024**2 <= quota_bytes <= 512 * 1024**2 or used + report['payload_bytes'] + 8 * 1024**2 > quota_bytes or shutil.disk_usage(root).free < report['payload_bytes'] + 8 * 1024**2:
        raise ValueError('Offline staging, journal and recovery reserve unavailable')
    identity = str(uuid.uuid4()); journal_path = root / 'journals' / (identity + '.json')
    after = json.loads(json.dumps(previous)); after.update(generation=report['generation'], head=report['sha256'])
    category = report['category']; files = after['categories'].setdefault(category, {})
    for entry in report['files']: files[entry['name']] = {'object': report['sha256'], 'sha256': entry['sha256'], 'bytes': entry['bytes']}
    if len(files) > MAX_FILES: raise ValueError('Incremental category file limit exceeded')
    journal = {'schema_version': 1, 'id': identity, 'operation': 'offline-reference-activation', 'timestamp': time.time(), 'clock_confidence': 'host clock', 'state': 'prepared', 'category': category, 'before': previous, 'intended': after, 'changed_files': [e['name'] for e in report['files']], 'verified': False, 'physical_execution': False}
    _journal_capacity(root, journal, reserve_records=1)
    _signed_write(journal_path, journal, key)  # Must be durable before staging/mutation.
    stage = root / ('.stage-' + identity)
    try:
        _fault('after-journal', fault)
        private_root(stage)
        for name, raw in payloads.items(): _write(stage / name, raw)
        _fault('after-stage', fault)
        journal['state'] = 'executing'; _signed_write(journal_path, journal, key)
        destination = root / 'objects' / report['sha256']
        if destination.exists():
            if set(p.name for p in destination.iterdir()) != set(payloads): raise ValueError('Existing offline object layout changed')
            for name, raw in payloads.items():
                if _bytes(destination / name, MAX_PAYLOAD) != raw: raise ValueError('Existing offline object content changed')
            for name in payloads: (stage / name).unlink()
            stage.rmdir()
        else: os.replace(stage, destination); sync_directory(destination.parent)
        _refs(root, after); _signed_write(root / 'last-known-good.json', previous, key)
        _fault('before-activate', fault)
        _signed_write(root / 'current.json', after, key)
        _fault('after-activate', fault)
        observed = _state(root, key, vehicle, hardware); _refs(root, observed)
        if observed != after: raise ValueError('Offline pointer read-back mismatch')
        _fault('after-readback', fault)
        journal.update(state='completed', verified=True); _signed_write(journal_path, journal, key)
        return {'status': 'activated-reference', 'transaction': identity, 'category': category, 'generation': after['generation'], 'head': after['head'], 'files': report['files'], 'physical_execution': False, 'simulated': True}
    except BaseException:
        journal['state'] = 'indeterminate'; _signed_write(journal_path, journal, key)
        raise


def recover(root, transaction, *, key, vehicle, hardware, simulation=False, fault=None):
    key, vehicle, hardware = _digest(key), _digest(vehicle), _digest(hardware)
    root = _simulation_root(root, simulation); _usage(root)
    if not isinstance(transaction, str) or str(uuid.UUID(transaction)) != transaction: raise ValueError('Invalid recovery transaction')
    path = root / 'journals' / (transaction + '.json'); record = _signed_read(path, key)
    current = _state(root, key, vehicle, hardware)
    if record.get('state') == 'recovered': return {'status': 'already-recovered', 'transaction': transaction, 'physical_execution': False}
    if record.get('state') not in ('prepared', 'executing', 'indeterminate'): raise ValueError('Completed transactions require scoped Undo, not blind recovery')
    for state in (record['before'], record['intended']):
        if state.get('vehicle') != vehicle.hex() or state.get('hardware') != hardware.hex(): raise ValueError('Recovery target identity mismatch')
    if current not in (record['before'], record['intended']): raise ValueError('Current state must be reconciled before recovery')
    recovery_id = record.get('recovery_transaction')
    if recovery_id is not None:
        if not isinstance(recovery_id, str) or str(uuid.UUID(recovery_id)) != recovery_id: raise ValueError('Invalid existing recovery identity')
        recovery_path = root / 'journals' / (recovery_id + '.json'); recovery = _signed_read(recovery_path, key)
        if recovery.get('subject') != transaction or recovery.get('intended') != record['before']: raise ValueError('Recovery continuation conflict')
    else:
        recovery_id = str(uuid.uuid4()); recovery_path = root / 'journals' / (recovery_id + '.json')
        recovery = {'schema_version': 1, 'id': recovery_id, 'operation': 'offline-reference-recovery', 'subject': transaction, 'before': current, 'intended': record['before'], 'state': 'prepared', 'physical_execution': False}
        _journal_capacity(root, recovery)
        _signed_write(recovery_path, recovery, key)
        record['recovery_transaction'] = recovery_id; _signed_write(path, record, key)
    _fault('before-restore', fault)
    _refs(root, record['before']); _signed_write(root / 'current.json', record['before'], key)
    _fault('after-restore', fault)
    if _state(root, key, vehicle, hardware) != record['before']: raise ValueError('Recovery read-back mismatch')
    stage = root / ('.stage-' + transaction)
    if stage.exists():
        if set(p.name for p in stage.iterdir()) != set(record['changed_files']): raise ValueError('Unexpected interrupted stage contents; retained for review')
        for name in record['changed_files']: _name(name); (stage / name).unlink()
        stage.rmdir(); sync_directory(root)
    record.update(state='recovered', verified=True, recovery_transaction=recovery_id); _signed_write(path, record, key)
    recovery.update(state='completed', verified=True); _signed_write(recovery_path, recovery, key)
    return {'status': 'recovered-reference', 'transaction': transaction, 'recovery_transaction': recovery_id, 'physical_execution': False}


def undo(root, transaction, *, key, vehicle, hardware, simulation=False):
    key, vehicle, hardware = _digest(key), _digest(vehicle), _digest(hardware)
    root = _simulation_root(root, simulation); _usage(root)
    if not isinstance(transaction, str) or str(uuid.UUID(transaction)) != transaction: raise ValueError('Invalid Undo transaction')
    source_path = root / 'journals' / (transaction + '.json'); source = _signed_read(source_path, key)
    if source.get('state') == 'undone': return {'status': 'already-undone', 'physical_execution': False}
    if source.get('state') != 'completed' or source.get('operation') != 'offline-reference-activation': raise ValueError('Offline Undo requires a verified activation')
    current = _state(root, key, vehicle, hardware); _refs(root, current)
    if source['before'].get('vehicle') != vehicle.hex() or source['before'].get('hardware') != hardware.hex(): raise ValueError('Undo identity mismatch')
    if any(r.get('state') not in ('completed', 'recovered', 'undone') for r in _journals(root, key)): raise ValueError('Unresolved transaction blocks Undo')
    category = source['category']; now = current['categories'].get(category, {}); expected = source['intended']['categories'][category]
    for name in source['changed_files']:
        if now.get(name) != expected.get(name): raise ValueError('Intervening offline file change conflicts with Undo')
    restored = json.loads(json.dumps(current)); target = restored['categories'].setdefault(category, {})
    for name in source['changed_files']:
        previous = source['before']['categories'].get(category, {}).get(name)
        if previous is None: target.pop(name, None)
        else: target[name] = previous
    if current['generation'] == 0xffffffff: raise ValueError('Offline generation exhausted')
    identity = str(uuid.uuid4()); restored['generation'] += 1
    restored['head'] = hashlib.sha256(_canonical({'operation': 'scoped-offline-undo', 'transaction': identity, 'state': restored})).hexdigest()
    record = {'schema_version': 1, 'id': identity, 'operation': 'scoped-offline-undo', 'subject': transaction, 'before': current, 'intended': restored, 'state': 'prepared', 'physical_execution': False}
    path = root / 'journals' / (identity + '.json'); _journal_capacity(root, record, reserve_records=1); _signed_write(path, record, key)
    _refs(root, restored); _signed_write(root / 'last-known-good.json', current, key); _signed_write(root / 'current.json', restored, key)
    if _state(root, key, vehicle, hardware) != restored: raise ValueError('Offline Undo read-back mismatch')
    record.update(state='completed', verified=True); _signed_write(path, record, key)
    source.update(state='undone', undo_transaction=identity); _signed_write(source_path, source, key)
    return {'status': 'undone-reference', 'transaction': identity, 'generation': restored['generation'], 'head': restored['head'], 'physical_execution': False}


def factory_files(home, profile):
    """Return private, VIN-associated factory payloads for a Manager-created bundle.

    This validates the retained source association; it does not prove factory
    originality, the Ford checksum algorithm or suitability for module writes.
    """
    if not isinstance(profile, str) or not re.fullmatch(r'[A-Za-z0-9_-]{1,64}', profile): raise ValueError('Invalid factory profile reference')
    if Path(home).absolute().is_relative_to(ROOT): raise ValueError('Private factory configuration must remain outside Git')
    folder = Path(home) / 'vehicles' / profile
    # A canonical provider index, including an invalid/stale one, must never be
    # bypassed by falling back to an older legacy cache.
    canonical_index = folder / 'factory-provider/latest.json'
    if canonical_index.exists() or canonical_index.is_symlink():
        from .factory_provider import FactoryProvider
        payload = FactoryProvider(home).deployment_files(profile)
        mapping = {'factory/factory.ab': 'factory.ab', 'factory/normalized.json': 'factory-normalized.json',
                   'factory/association.json': 'factory-provenance.json'}
        if set(payload['files']) != set(mapping): raise ValueError('Unsupported canonical factory payload roles')
        files = {mapping[name]: raw for name, raw in payload['files'].items()}
        provenance = {**payload['association'], 'vehicle_digest': payload['association']['vehicle_identity_sha256'], 'current_configuration': False}
        return files, provenance
    identity = bounded_read(folder / 'identity.json', 32768)
    summary = bounded_read(folder / 'summary.json', 32768)
    from .asbuilt import parse
    vin = identity.get('vin')
    if not isinstance(vin, str): raise ValueError('Private factory vehicle identity is unavailable')
    raw = _bytes(folder / 'factory.ab', 1048576)
    parsed = parse(folder / 'factory.ab', vin)
    if summary.get('factory', {}).get('status') != 'archived' or summary['factory'].get('source_sha256') != parsed['source_sha256'] or hashlib.sha256(raw).hexdigest() != parsed['source_sha256']:
        raise ValueError('Factory archival provenance or integrity failed')
    provenance = {'schema_version': 1, 'kind': 'offline-factory-baseline', 'vehicle_digest': hashlib.sha256(vin.encode('ascii')).hexdigest(),
                  'source_sha256': parsed['source_sha256'], 'blocks': len(parsed['blocks']), 'checksum_validation': parsed['checksum_validation'],
                  'factory_originality_verified': False, 'current_configuration': False, 'physical_restoration_available': False}
    return {'factory.ab': raw, 'factory-provenance.json': _canonical(provenance)}, provenance


def plan(home, profile, category):
    """Owner-facing physical plan is fail-closed until independent qualification."""
    if category not in CATEGORIES or not isinstance(profile, str) or not re.fullmatch(r'[A-Za-z0-9_-]{1,64}', profile): raise ValueError('Invalid offline plan target or category')
    from .vehicle_onboarding import status
    factory = status(home, profile).get('factory', {})
    return {'schema_version': 1, 'format': 'SSPK070', 'status': 'blocked-awaiting-target-qualification', 'category': category, 'profile': profile,
            'summary': 'Offline package format and reference activation are implemented; physical APIM installation remains unavailable.',
            'authentication': {'algorithm': 'HMAC-SHA256', 'independent_target_trust_required': True, 'key_embedded': False, 'target_provisioning_qualified': False},
            'compatibility': {'exact_vehicle_digest': 'required', 'hardware_and_ABI': 'discovery and qualification required', 'generation_and_base': 'exact previous state required'},
            'storage': {'maximum_payload_bytes': MAX_PAYLOAD, 'maximum_files': MAX_FILES, 'target_peak_budget': 'unmeasured; installation blocked'},
            'recovery': {'transactional_reference_activation': True, 'last_known_good': True, 'physical_recovery_path_qualified': False},
            'factory': {'status': factory.get('status', 'not-retrieved'), 'vin_association_required': True, 'current_configuration': False},
            'blockers': ['Qualified APIM hardware/ABI and independent trust provisioning are unavailable.', 'Physical startup, storage reserves and independent recovery execution require qualification.'],
            'signed': False, 'package_created': False, 'deployment_ready': False, 'physical_execution': False}
