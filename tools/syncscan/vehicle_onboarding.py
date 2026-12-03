"""Owner-authorized official metadata onboarding; private archives, no vehicle I/O.

URLs are fixed templates. No account credentials, CAPTCHA circumvention, legacy
private download endpoints or third-party VIN lookup providers are used.
"""
import hashlib
import json
import os
from pathlib import Path
import re
import shutil
import stat
import subprocess
import tempfile
import time
import urllib.parse

from .asbuilt import VIN, parse as parse_asbuilt
from .package import ROOT
from .assurance import private_root, bounded_read
from .integrity import atomic_json, unique_object, sync_directory

VPIC = 'https://vpic.nhtsa.dot.gov/api/vehicles/DecodeVinValues/{vin}?format=json'
MOTORCRAFT = 'https://www.motorcraftservice.com/AsBuilt'
LIMIT = 1048576
FIELDS = ('Make', 'Model', 'ModelYear', 'Trim', 'Series', 'BodyClass', 'DriveType',
          'EngineCylinders', 'EngineModel', 'DisplacementL', 'EngineHP',
          'FuelTypePrimary', 'TransmissionStyle', 'TransmissionSpeeds',
          'ElectrificationLevel', 'Manufacturer', 'VehicleType')


def allowed_url(url):
    if not isinstance(url, str) or len(url) > 512 or any(ord(c) <= 32 for c in url) or any(c in url for c in ('\\', '"')):
        return False
    try:
        parsed = urllib.parse.urlsplit(url)
        port = parsed.port
    except ValueError:
        return False
    if parsed.scheme != 'https' or parsed.username or parsed.password or port or parsed.fragment:
        return False
    if parsed.hostname in ('vpic.nhtsa.dot.gov', 'backend-vpic-api.nhtsa.dot.gov'):
        return bool(re.fullmatch(r'/api/vehicles/DecodeVinValues/[A-HJ-NPR-Z0-9]{17}', parsed.path)) and parsed.query == 'format=json'
    return parsed.hostname == 'www.motorcraftservice.com' and parsed.path == '/AsBuilt' and not parsed.query


def fetch_official(url, limit=LIMIT):
    """System TLS implementation; URL travels through stdin, never process argv.

    A 3xx is returned for explicit review, not followed. In particular the Ford
    account redirect is an authorization boundary, not a download failure to evade.
    """
    if not allowed_url(url) or type(limit) is not int or not 1 <= limit <= LIMIT:
        raise ValueError('Unsupported official request')
    binary = '/usr/bin/curl' if Path('/usr/bin/curl').is_file() else shutil.which('curl')
    if not binary:
        raise ValueError('System HTTPS transport unavailable')
    with tempfile.TemporaryDirectory(prefix='syncscan-official-') as folder:
        folder = Path(folder)
        header, body = folder / 'headers', folder / 'body'
        config = 'url = "' + url + '"\n'
        result = subprocess.run([binary, '--disable', '--config', '-', '--proto', '=https',
                                 '--max-time', '25', '--max-filesize', str(limit),
                                 '--silent', '--show-error', '--dump-header', str(header),
                                 '--output', str(body), '--user-agent', 'SyncScan/0.5 Owner-authorized read-only request'],
                                input=config.encode(), capture_output=True, timeout=30)
        if result.returncode:
            # Never retain curl stderr: it may include the private request URL.
            raise ValueError('Official HTTPS request failed or exceeded its bound')
        if not header.is_file() or header.stat().st_size > 65536 or not body.is_file() or body.stat().st_size > limit:
            raise ValueError('Official response exceeded its bound')
        lines = header.read_text(errors='replace').splitlines()
        status, headers = None, {}
        for line in lines:
            if line.startswith('HTTP/'):
                status = int(line.split()[1]); headers = {}
            elif ':' in line:
                key, value = line.split(':', 1)
                if key.lower() in ('content-type', 'location'):
                    headers[key.lower()] = value.strip()
        return {'status': status, 'headers': headers, 'body': body.read_bytes()}


def normalize_vpic(raw, vin):
    if not isinstance(raw, bytes) or len(raw) > LIMIT:
        raise ValueError('Invalid vPIC response size')
    data = json.loads(raw, object_pairs_hook=unique_object)
    if not isinstance(data, dict):
        raise ValueError('Invalid vPIC object')
    rows = data.get('Results')
    if type(data.get('Count')) is not int or data.get('Count') != 1 or not isinstance(rows, list) or len(rows) != 1 or not isinstance(rows[0], dict):
        raise ValueError('One vPIC vehicle result required')
    row = rows[0]
    if row.get('VIN', '').upper() != vin:
        raise ValueError('vPIC VIN association failed')
    error = row.get('ErrorCode')
    if not isinstance(error, str) or not re.fullmatch(r'[0-9]{1,3}(?:,[0-9]{1,3}){0,15}', error):
        raise ValueError('Invalid vPIC decode status')
    def safe(value):
        if value in ('', None):
            return None
        if not isinstance(value, str) or len(value) > 1024 or any(ord(c) < 32 for c in value):
            raise ValueError('Invalid vPIC field')
        value = re.sub(re.escape(vin), '[private VIN]', value, flags=re.IGNORECASE)
        return re.sub(r'(?<![A-Z0-9])[A-HJ-NPR-Z0-9]{17}(?![A-Z0-9])', '[private identifier]', value, flags=re.IGNORECASE)
    codes = [int(code) for code in error.split(',')]
    return {'status': 'decoded' if codes == [0] else 'decoded-with-limitations',
            'source': 'NHTSA vPIC; manufacturer-submitted VIN metadata',
            'source_documentation': 'https://vpic.nhtsa.dot.gov/api/',
            'source_sha256': hashlib.sha256(raw).hexdigest(), 'error_codes': codes,
            'error_text': safe(row.get('ErrorText')), 'fields': {key: safe(row.get(key)) for key in FIELDS},
            'missing_fields_mean': 'unknown, not evidence that equipment is absent',
            'current_equipment_verified': False, 'apim_hardware_verified': False}


def _folder(home, profile):
    if not isinstance(profile, str) or not re.fullmatch(r'[A-Za-z0-9_-]{1,64}', profile):
        raise ValueError('Invalid vehicle profile reference')
    if Path(home).absolute().is_relative_to(ROOT):
        raise ValueError('Private vehicle data must remain outside the repository')
    return private_root(private_root(Path(home) / 'vehicles') / profile)


def _write_private(path, raw):
    if not isinstance(raw, bytes) or len(raw) > LIMIT:
        raise ValueError('Private archive limit exceeded')
    if path.is_symlink():
        raise ValueError('Symlinked vehicle archive')
    fd, name = tempfile.mkstemp(prefix='.vehicle-', dir=path.parent)
    try:
        os.fchmod(fd, 0o600)
        with os.fdopen(fd, 'wb') as stream:
            stream.write(raw); stream.flush(); os.fsync(stream.fileno())
        os.replace(name, path); sync_directory(path.parent)
    finally:
        if os.path.exists(name): os.unlink(name)


def _read_private(path):
    descriptor = os.open(path, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK)
    with os.fdopen(descriptor, 'rb') as stream:
        if not stat.S_ISREG(os.fstat(stream.fileno()).st_mode):
            raise ValueError('Private archive is not a regular file')
        raw = stream.read(LIMIT + 1)
    if len(raw) > LIMIT:
        raise ValueError('Private archive exceeds bound')
    return raw


def _response(fetch, url):
    reply = fetch(url, LIMIT)
    if not isinstance(reply, dict) or type(reply.get('status')) is not int or not isinstance(reply.get('headers'), dict) or not isinstance(reply.get('body'), bytes) or len(reply['body']) > LIMIT:
        raise ValueError('Invalid bounded official response')
    return reply


def status(home, profile):
    folder = _folder(home, profile)
    path = folder / 'summary.json'
    return bounded_read(path, 32768) if path.exists() else {'status': 'not-onboarded', 'physical_writes': False}


def historical_reference(home, profile):
    """Allowlisted past observations; never populate current measured facts."""
    path = _folder(home, profile) / 'identity.json'
    if not path.exists(): return None
    identity = json.loads(_read_private(path), object_pairs_hook=unique_object)
    history = identity.get('history') or {}
    past = history.get('historical', {}) if isinstance(history, dict) else {}
    if not isinstance(past, dict): return None
    result = {'classification': 'historical Owner report; current inventory unverified',
              'current_inventory_verified': False, 'qnx_version': None, 'apim_hardware': None}
    for key, pattern in (('sync_version', r'[0-9]{1,2}\.[0-9]{1,2}'),
                         ('sync_build', r'[0-9]{4,6}(?:_PRODUCT)?'),
                         ('gracenote_version', r'[0-9.]{1,24}'),
                         ('gracenote_region', r'[A-Z]{2}-[0-9]{4}')):
        value = past.get(key)
        if isinstance(value, str) and re.fullmatch(pattern, value): result[key] = value
    for key in ('navigation', 'carplay'):
        if type(past.get(key)) is bool: result[key] = past[key]
    if type(past.get('display_inches')) in (int, float) and 4 <= past['display_inches'] <= 16:
        result['display_inches'] = past['display_inches']
    return result if len(result) > 4 else None


def import_factory(home, profile, vin, raw, *, authorized=False, source='Owner-authorized Motorcraft download'):
    if authorized is not True or not isinstance(vin, str) or not VIN.fullmatch(vin):
        raise ValueError('Explicit authorization and a valid VIN are required')
    folder = _folder(home, profile)
    identity_path = folder / 'identity.json'
    if identity_path.exists() and bounded_read(identity_path, 32768).get('vin') != vin:
        raise ValueError('Vehicle profile association changed')
    if not isinstance(source, str) or len(source) > 128 or VIN.search(source.upper()):
        raise ValueError('Invalid factory provenance description')
    with tempfile.TemporaryDirectory(prefix='.factory-', dir=folder) as temp:
        path = Path(temp) / 'factory.ab'; _write_private(path, raw)
        parsed = parse_asbuilt(path, vin)
    if not identity_path.exists():
        atomic_json(identity_path, {'vin': vin, 'authorization': 'Explicit Owner read-only factory file import', 'physical_writes': False})
    _write_private(folder / 'factory.ab', raw)
    private = {**parsed, 'source': source, 'retrieved_at': time.time()}
    atomic_json(folder / 'factory-normalized.json', private)
    modules = len({label.split('-')[0] for label in parsed['blocks']})
    report = {'status': 'archived', 'source': source, 'source_sha256': parsed['source_sha256'], 'module_count': modules,
            'block_count': len(parsed['blocks']), 'syntax_validation': 'shared production block parser',
            'checksum_validation': parsed['checksum_validation'], 'factory_originality_verified': False,
            'live_current_snapshot': False, 'comparison_available': False,
            'restoration_available': False, 'physical_writes': False}
    summary = status(home, profile)
    summary.update({'schema_version': 1, 'factory': report, 'physical_writes': False, 'updated_at': time.time()})
    atomic_json(folder / 'summary.json', summary)
    return report


def onboard(home, profile, vin, *, authorized=False, history=None, fetch=None):
    """One exact VIN, two official services; cached successes need no new requests."""
    if authorized is not True or not isinstance(vin, str) or not VIN.fullmatch(vin):
        raise ValueError('Explicit authorization and a valid VIN are required')
    folder = _folder(home, profile)
    identity_path = folder / 'identity.json'
    if identity_path.exists():
        previous_identity = bounded_read(identity_path, 32768)
        if previous_identity.get('vin') != vin:
            raise ValueError('Vehicle profile association changed')
        if history is None: history = previous_identity.get('history')
    identity = {'vin': vin, 'history': history, 'history_qualification': 'Owner reported; not current hardware evidence',
                'authorization': 'Explicit Owner read-only NHTSA and Ford retrieval',
                'authorized_destinations': ['vpic.nhtsa.dot.gov', 'backend-vpic-api.nhtsa.dot.gov', 'www.motorcraftservice.com'],
                'physical_writes': False}
    if len(json.dumps(identity).encode()) > 16384:
        raise ValueError('Historical metadata exceeds bound')
    atomic_json(identity_path, identity)
    summary = status(home, profile)
    # A cache hit requires the original bounded response, its recorded hash and
    # this profile's exact VIN association, rather than trusting a status label.
    if summary.get('vpic', {}).get('status') in ('decoded', 'decoded-with-limitations'):
        try:
            cached = normalize_vpic(_read_private(folder / 'vpic.json'), vin)
            if cached['source_sha256'] != summary['vpic'].get('source_sha256'):
                raise ValueError('Private metadata cache integrity mismatch')
            summary['vpic'] = cached
        except (ValueError, OSError, UnicodeError):
            summary['vpic'] = {'status': 'unavailable'}
    if summary.get('factory', {}).get('status') == 'archived':
        try:
            cached = parse_asbuilt(folder / 'factory.ab', vin)
            if cached['source_sha256'] != summary['factory'].get('source_sha256'):
                raise ValueError('Private factory cache integrity mismatch')
        except (ValueError, OSError, UnicodeError):
            summary['factory'] = {'status': 'unavailable'}
    fetch = fetch or fetch_official
    if summary.get('vpic', {}).get('status') not in ('decoded', 'decoded-with-limitations'):
        try:
            reply = _response(fetch, VPIC.format(vin=vin))
            if reply['status'] in (301, 302, 303, 307, 308):
                target = urllib.parse.urljoin(VPIC.format(vin=vin), reply['headers'].get('location', ''))
                if not allowed_url(target): raise ValueError('Unapproved vPIC redirect')
                reply = _response(fetch, target)
            if reply['status'] != 200: raise ValueError('vPIC temporarily unavailable or rate limited')
            normalized = normalize_vpic(reply['body'], vin)
            _write_private(folder / 'vpic.json', reply['body'])
            summary['vpic'] = normalized
        except (ValueError, OSError, subprocess.SubprocessError, UnicodeError):
            summary['vpic'] = {'status': 'unavailable', 'reason': 'Official metadata could not be validated; no inferred vehicle specifications'}
    if summary.get('factory', {}).get('status') != 'archived':
        try:
            reply = _response(fetch, MOTORCRAFT)
            location = reply['headers'].get('location', '')
            if reply['status'] in (301, 302, 303, 307, 308) and ('/Home/Index' in location or '/Account/' in location or 'log' in location.lower()):
                summary['factory'] = {'status': 'account-required', 'reason': 'Official Motorcraft As-Built redirects to its account sign-in; sign in through the native Manager browser action', 'entry_url': MOTORCRAFT}
            elif reply['status'] in (401, 403):
                summary['factory'] = {'status': 'authorization-required', 'reason': 'Official service rejected unauthenticated access; no bypass attempted', 'entry_url': MOTORCRAFT}
            elif reply['status'] == 200 and reply['body'].lstrip().startswith((b'<AS_BUILT_DATA', b'<?xml')):
                summary['factory'] = import_factory(home, profile, vin, reply['body'], authorized=True)
            else:
                summary['factory'] = {'status': 'interactive-workflow-required', 'reason': 'Official website requires its supported interactive form/account workflow', 'entry_url': MOTORCRAFT}
        except (ValueError, OSError, subprocess.SubprocessError, UnicodeError):
            summary['factory'] = {'status': 'unavailable', 'reason': 'Official factory data request could not be validated', 'entry_url': MOTORCRAFT}
    summary.update({'schema_version': 1, 'status': 'onboarded', 'historical_information': 'Owner reported, not current APIM evidence',
                    'current_configuration': 'not collected', 'physical_writes': False, 'updated_at': time.time()})
    # This summary intentionally contains no VIN, configuration blocks or private URL.
    atomic_json(folder / 'summary.json', summary)
    return summary
