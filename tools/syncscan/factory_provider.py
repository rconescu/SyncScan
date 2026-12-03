"""Manager-only factory configuration provider; private data, offline comparison.

Official account authentication remains in the Owner-controlled vendor browser.
This module never stores credentials, follows arbitrary URLs, runs imported code,
contacts a vehicle, repairs checksums or claims that an ABT export is factory data.
"""
import hashlib
import hmac
import json
import os
from pathlib import Path
import re
import secrets
import stat
import tempfile
import time

from .asbuilt import VIN
from .assurance import private_root, bounded_read
from .integrity import atomic_json, unique_object
from .knowledge import import_snapshot, compare_snapshots
from .package import ROOT
from .vehicle_onboarding import _folder, _write_private, _read_private

LIMIT = 1048576
SOURCES = ('Owner-authorized official download', 'Owner-authorized configuration export', 'Synthetic qualification fixture')
CHECKSUMS = (None, 'ford-apim-additive-8bit')


def canonical(value):
    return json.dumps(value, sort_keys=True, separators=(',', ':'), allow_nan=False).encode()


def _input(path):
    path = Path(path).expanduser().absolute()
    if path.resolve().is_relative_to(ROOT):
        raise ValueError('Private factory data must remain outside the repository')
    if path.is_symlink() or any(p.is_symlink() and str(p) not in ('/tmp', '/var') for p in path.parents):
        raise ValueError('Symlinked configuration input is protected')
    descriptor = os.open(path, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK)
    with os.fdopen(descriptor, 'rb') as stream:
        info = os.fstat(stream.fileno())
        if not stat.S_ISREG(info.st_mode) or info.st_size > LIMIT:
            raise ValueError('Expected a bounded regular configuration file')
        raw = stream.read(LIMIT + 1)
        after = os.fstat(stream.fileno())
    if not raw or len(raw) > LIMIT or (info.st_size, info.st_mtime_ns) != (after.st_size, after.st_mtime_ns):
        raise ValueError('Configuration input changed or exceeded its bound')
    suffix = path.suffix.lower()
    if suffix in ('.xml', '.ab'): kind = 'motorcraft-xml'
    elif suffix == '.abt': kind = 'forscan-abt'
    else: raise ValueError('Select a supported Motorcraft XML/AB or FORScan ABT file')
    return raw, kind


class FactoryProvider:
    def __init__(self, home, *, now=time.time, stale_days=180):
        candidate = Path(home).expanduser().absolute()
        if candidate.resolve().is_relative_to(ROOT):
            raise ValueError('Private factory storage must remain outside the repository')
        if type(stale_days) is not int or not 1 <= stale_days <= 3650:
            raise ValueError('Invalid factory cache review interval')
        self.home = private_root(candidate); self.now = now; self.stale_days = stale_days
        path = self.home / 'factory-provider.key'
        try:
            fd = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW, 0o600)
            with os.fdopen(fd, 'wb') as stream:
                stream.write(secrets.token_bytes(32)); stream.flush(); os.fsync(stream.fileno())
        except FileExistsError: pass
        descriptor = os.open(path, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK)
        with os.fdopen(descriptor, 'rb') as stream:
            info = os.fstat(stream.fileno())
            if not stat.S_ISREG(info.st_mode) or info.st_mode & 0o077:
                raise ValueError('Factory integrity key must be a private regular file')
            self.key = stream.read(33)
        if len(self.key) != 32: raise ValueError('Invalid factory integrity key')

    def _validate_profile(self, profile):
        if not isinstance(profile, str) or not re.fullmatch(r'[A-Za-z0-9_-]{1,64}', profile) or VIN.fullmatch(profile.upper()):
            raise ValueError('Invalid private vehicle profile reference')

    def _identity(self, profile):
        self._validate_profile(profile)
        folder = _folder(self.home, profile)
        path = folder / 'identity.json'
        if not path.exists(): raise ValueError('Vehicle onboarding is required before factory import')
        identity = bounded_read(path, 32768)
        vin = identity.get('vin') if isinstance(identity, dict) else None
        if not isinstance(vin, str) or not VIN.fullmatch(vin):
            raise ValueError('A pinned private vehicle identity is required')
        return folder, vin

    def _sign(self, value):
        return hmac.new(self.key, canonical(value), hashlib.sha256).hexdigest()

    def _write(self, path, value):
        if Path(path).is_symlink(): raise ValueError('Symlinked factory archive')
        atomic_json(path, {'record': value, 'hmac': self._sign(value)})
        Path(path).chmod(0o600)

    def _read(self, path):
        envelope = bounded_read(path, LIMIT)
        if not isinstance(envelope, dict) or set(envelope) != {'record', 'hmac'} or not isinstance(envelope['record'], dict) or not isinstance(envelope['hmac'], str) or not hmac.compare_digest(self._sign(envelope['record']), envelope['hmac']):
            raise ValueError('Factory cache integrity check failed')
        return envelope['record']

    def _parse(self, folder, vin, raw, kind, checksum_profile=None):
        if checksum_profile not in CHECKSUMS: raise ValueError('Unknown checksum profile')
        with tempfile.TemporaryDirectory(prefix='.factory-parse-', dir=folder) as temp:
            source = Path(temp) / ('source.abt' if kind == 'forscan-abt' else 'source.ab')
            _write_private(source, raw)
            parsed = import_snapshot(source, kind, expected_vin=vin, authorized=True, checksum_profile=checksum_profile)
        return parsed

    def _load(self, profile):
        folder, vin = self._identity(profile); root = private_root(folder / 'factory-provider')
        latest = self._read(root / 'latest.json')
        if set(latest) != {'schema_version', 'profile', 'source_sha256'} or latest['schema_version'] != 1 or latest['profile'] != profile or not isinstance(latest['source_sha256'], str) or not re.fullmatch('[a-f0-9]{64}', latest['source_sha256']):
            raise ValueError('Invalid factory cache index')
        sha = latest['source_sha256']; record = self._read(root / (sha + '.json'))
        expected = hashlib.sha256(vin.encode()).hexdigest()
        if record.get('schema_version') != 1 or record.get('profile') != profile or record.get('vehicle_identity_sha256') != expected or record.get('source_sha256') != sha or record.get('source') not in SOURCES or record.get('format') not in ('motorcraft-xml', 'forscan-abt') or type(record.get('retrieved_at')) not in (int, float):
            raise ValueError('Factory cache identity or provenance changed')
        raw = _read_private(root / (sha + '.source'))
        if hashlib.sha256(raw).hexdigest() != sha:
            raise ValueError('Factory cache source bytes changed')
        parsed = self._parse(root, vin, raw, record['format'], record.get('checksum_profile'))
        if parsed['blocks'] != record.get('blocks') or parsed['vin_associated'] != record.get('vin_associated') or parsed['source_sha256'] != sha:
            raise ValueError('Factory normalized cache changed')
        return record, parsed, raw

    @staticmethod
    def authentication():
        return {'status': 'Owner-controlled official authentication', 'entry_url': 'https://www.motorcraftservice.com/AsBuilt',
                'registration': 'Register Today; choose email, verify email, create password and review Ford terms directly',
                'credentials_in_chat': False, 'plaintext_credential_storage': False, 'browser_cookie_extraction': False,
                'credential_boundary': 'Official vendor browser and operating-system credential facilities only; no credential API in this provider'}

    def report(self, profile):
        self._validate_profile(profile)
        base = {'schema_version': 1, 'profile': profile, 'provider': 'Ford/Motorcraft Manager provider',
                'authentication': self.authentication(), 'physical_execution': False, 'restoration_available': False,
                'factory_originality_verified': False, 'radio_networking': False}
        try:
            folder, vin = self._identity(profile)
        except (ValueError, OSError):
            return {**base, 'status': 'onboarding-required', 'message': 'A private pinned vehicle profile is required'}
        if not (folder / 'factory-provider/latest.json').exists():
            status = 'account-required'
            summary = folder / 'summary.json'
            if summary.exists():
                try:
                    candidate = bounded_read(summary, 32768).get('factory', {}).get('status')
                    if candidate in ('account-required', 'authorization-required', 'interactive-workflow-required', 'unavailable'): status = candidate
                except (ValueError, OSError, AttributeError): pass
            legacy = folder / 'factory.ab'
            return {**base, 'status': status, 'block_count': 0, 'legacy_cache_present': legacy.is_file() and not legacy.is_symlink(),
                    'message': 'No verified provider baseline is archived; account access does not block other engineering'}
        try: record, parsed, raw = self._load(profile)
        except (ValueError, OSError, UnicodeError):
            return {**base, 'status': 'cache-invalid', 'block_count': 0, 'message': 'Private factory archive failed integrity or vehicle association; original data retained'}
        age = self.now() - record['retrieved_at']
        clock = age < -300
        stale = age > self.stale_days * 86400
        return {**base, 'status': 'clock-untrusted' if clock else 'stale-review-required' if stale else 'cached',
                'source': record['source'], 'format': record['format'], 'source_sha256': record['source_sha256'],
                'archive_bytes': len(raw), 'retrieved_at': record['retrieved_at'], 'age_seconds': max(0, age),
                'review_interval_days': self.stale_days, 'clock_confidence': 'host wall clock; not externally authenticated',
                'module_count': len({label.split('-')[0] for label in parsed['blocks']}), 'block_count': len(parsed['blocks']),
                'vin_associated': parsed['vin_associated'], 'association': 'embedded VIN verified' if parsed['vin_associated'] else 'Owner-selected profile only; ABT contains no verified VIN',
                'baseline_kind': 'VIN-associated factory-source candidate' if parsed['vin_associated'] and record['source']=='Owner-authorized official download' else 'Owner-exported reference snapshot; not factory data',
                'checksum_validation': parsed['checksum_validation'], 'checksum_execution_qualified': False,
                'comparison_available': not clock, 'factory_deployment_available': not stale and not clock and parsed['vin_associated'] and record['source']=='Owner-authorized official download',
                'current_configuration_verified': False}

    def import_file(self, profile, path, source='Owner-authorized official download', *, checksum_profile=None):
        if source not in SOURCES: raise ValueError('Select an approved provenance description')
        folder, vin = self._identity(profile); raw, kind = _input(path)
        if kind == 'forscan-abt' and source == SOURCES[0]:
            raise ValueError('An ABT export cannot be labeled an official factory download')
        parsed = self._parse(folder, vin, raw, kind, checksum_profile)
        sha = hashlib.sha256(raw).hexdigest(); root = private_root(folder / 'factory-provider')
        records = list(root.glob('*.source'))
        if len(records) >= 128 and not (root / (sha + '.source')).exists():
            raise ValueError('Factory history capacity reached; existing baselines are preserved')
        record = {'schema_version': 1, 'profile': profile, 'vehicle_identity_sha256': hashlib.sha256(vin.encode()).hexdigest(),
                  'source_sha256': sha, 'source': source, 'format': kind, 'retrieved_at': self.now(),
                  'clock_confidence': 'host wall clock', 'blocks': parsed['blocks'], 'vin_associated': parsed['vin_associated'],
                  'checksum_profile': checksum_profile, 'physical_execution': False, 'factory_originality_verified': False}
        previous = root / (sha + '.json')
        if previous.exists():
            archived = self._read(previous)
            if archived.get('profile') != profile or archived.get('vehicle_identity_sha256') != record['vehicle_identity_sha256'] or archived.get('blocks') != parsed['blocks'] or archived.get('format') != kind or archived.get('checksum_profile') != checksum_profile:
                raise ValueError('Existing factory source association changed')
            # Re-importing identical bytes is not a new retrieval and must not
            # hide an old baseline's review age or relabel its provenance.
            record = archived
        # Commit the index only after source and normalized record are durable.
        # An interrupted import leaves the prior baseline selected, never a partial one.
        _write_private(root / (sha + '.source'), raw)
        self._write(root / (sha + '.json'), record)
        self._write(root / 'latest.json', {'schema_version': 1, 'profile': profile, 'source_sha256': sha})
        return self.report(profile)

    def compare(self, profile, currentpath):
        record, baseline, _ = self._load(profile); folder, vin = self._identity(profile)
        raw, kind = _input(currentpath)
        current = self._parse(folder, vin, raw, kind, record.get('checksum_profile'))
        result = compare_snapshots(baseline, current)
        result.update({'schema_version': 1, 'profile': profile, 'baseline_sha256': record['source_sha256'],
                       'current_sha256': current['source_sha256'], 'baseline_vin_associated': baseline['vin_associated'],
                       'current_vin_associated': current['vin_associated'], 'baseline_age_status': self.report(profile)['status'],
                       'warning': 'Factory source, Owner reference and current configuration are distinct. Differences are not feature conclusions or restoration authority.'})
        root = private_root(folder / 'factory-provider')
        atomic_json(root / 'last-comparison.json', result)
        return result

    def deployment_files(self, profile):
        report = self.report(profile)
        if report.get('status') != 'cached' or report.get('vin_associated') is not True or report.get('source')!='Owner-authorized official download':
            raise ValueError('Fresh, integrity-checked, VIN-associated factory data is required for this offline bundle')
        record, parsed, raw = self._load(profile)
        association = {'schema_version': 1, 'profile': profile, 'vehicle_identity_sha256': record['vehicle_identity_sha256'],
                       'source_sha256': record['source_sha256'], 'format': 'motorcraft-xml', 'vin_associated': True,
                       'provenance': record['source'], 'retrieved_at': record['retrieved_at'],
                       'checksum_validation': parsed['checksum_validation'], 'factory_originality_verified': False,
                       'purpose': 'offline baseline comparison only; not a configuration-write authorization', 'physical_execution': False}
        normalized = {'schema_version': 1, 'blocks': parsed['blocks'], 'association': association}
        return {'files': {'factory/factory.ab': raw, 'factory/normalized.json': canonical(normalized),
                          'factory/association.json': canonical(association)}, 'association': association}
