"""Deterministic private discovery continuation. Evidence is data, never authority."""
import re
from pathlib import Path
from .assurance import bounded_read, private_root
from .integrity import atomic_json

SHA = re.compile(r'[a-f0-9]{64}')


def analyze(home, summary, report, package_reports=(), *, publish_current=True):
    home = Path(home)
    identity = summary['id']
    if not isinstance(identity, str) or not SHA.fullmatch(identity):
        raise ValueError('Invalid discovery archive identity')
    facts = report.get('replication_inputs', {})
    apim = facts.get('apim', {})
    interfaces = report.get('interface_inventory', {})
    names = sorted({n for group in interfaces.values() for n in group
                    if isinstance(n, str) and re.fullmatch(r'[A-Za-z0-9_./:+-]{1,128}', n)})[:4096]
    def clues(pattern):
        return [n for n in names if re.search(pattern, n, re.I)][:128]
    local = []
    for item in list(package_reports)[:128]:
        sha = item.get('sha256')
        if not isinstance(sha, str) or not SHA.fullmatch(sha):
            continue
        try:
            r = bounded_read(home / 'reports/packages' / (sha + '.json'), 4*1024**2)
            blob = home / 'package-cache/objects' / sha
            if r.get('sha256') != sha or blob.is_symlink() or not blob.is_file() or blob.stat().st_size != r.get('bytes'):
                continue
            a = r.get('analysis', {})
            part = a.get('part_number') or a.get('outer', {}).get('package_part_number')
            version = a.get('version')
            if not isinstance(part, str) or not re.fullmatch(r'[A-Z0-9]{4}-[0-9]{2}[A-Z][0-9]{3}-[A-Z0-9]{1,8}', part): continue
            if version is not None and (not isinstance(version, str) or not re.fullmatch(r'SYNCGen3[.]0_[0-9.]{1,32}_PRODUCT', version)): continue
            local.append({'part_number': part,
                          'version': version, 'sha256': sha,
                          'trust': 'Previously indexed inert reference; rehash required before deployment'})
        except (OSError, ValueError, TypeError):
            continue
    matches = []
    for p in facts.get('packages', [])[:256]:
        candidates = [r for r in local if r['part_number'] == p['part_number']]
        current = apim.get('sync_version') if p['part_number'] == apim.get('sync_package') else None
        exact = [r for r in candidates if current and r['version'] == 'SYNCGen3.0_' + current + '_PRODUCT']
        matches.append({'part_number': p['part_number'], 'observed_version': current,
                        'status': 'exact-identifier-and-version-reference' if exact else 'part-number-reference-only' if candidates else 'missing-local-reference',
                        'references': exact or candidates, 'installed_content_hash_verified': False})
    graphics = clues(r'Qt|screen|photon|EGL|GLES|touch')
    native = clues(r'CAN|CIP|VIP|NS_Core|vehicle')
    bluetooth = clues(r'bluetooth|rfcomm|btspp|spp|btconfig')
    audio = clues(r'audio|acoustic|dsp|mixer|asound|amplifier')
    integration = clues(r'startup|fmods|hmicustom|instutility|utservice|recovery|rescue')
    tasks = []
    def task(key, title, evidence, gate):
        tasks.append({'priority': len(tasks)+1, 'id': key, 'title': title,
                      'evidence': evidence, 'gate': gate, 'physical_execution_authorized': False})
    if summary['state'] == 'failed':
        task('collection-repair', 'Resolve required collection/notification failures before another USB pass',
             report.get('failed_probes', []), 'Review archived failure and observed touchscreen behavior')
    task('target-build', 'Resolve measured QNX/ABI evidence and generate exact native build requirements',
         facts.get('system', report.get('system', {})), 'Licensed SDK/runtime required; ARM Linux is not QNX')
    task('graphics-notification', 'Qualify native rendering/input and FMods notification adapters',
         {'names': graphics, 'integration': integration, 'feedback': report.get('screen_feedback'), 'homebrew': report.get('homebrew_versions', {}), 'utility_presence': report.get('utility_presence', {})},
         'Documented/static candidates only; dedicated physical procedure still required')
    task('packages', 'Reconcile current software against exact cached reference identities', matches,
         'No automatic substitution, download, package execution or installation')
    task('storage-recovery', 'Derive measured per-partition installation/recovery budgets',
         facts.get('partitions', []), 'Reserve and peak installation requirements remain unqualified; cleanup disabled')
    task('native-vehicle-state', 'Review native vehicle interfaces and trustworthy Park/speed signal contracts', native,
         'Names do not authorize opening nodes, IPC messages or CAN transmission')
    task('original-mx', 'Choose a bounded original-MX Bluetooth Classic/SPP qualification adapter', bluetooth,
         'Original MX remains disconnected for this pass; pairing/requests need separate qualification')
    task('audio', 'Map audio/DSP candidates to actual installed equipment', audio,
         'No gain, chime, amplifier or factory audio modifications')
    missing = []
    if not apim.get('part_number'): missing.append('Exact APIM hardware part number')
    if facts.get('system', {}).get('executable_abi', {}).get('status') != 'observed-header': missing.append('Executable header/ABI evidence')
    if not apim.get('sync_package'): missing.append('Current application package identifier')
    missing.extend(['Trusted Park/speed signal semantics', 'Physical graphics/notification behavior',
                    'Current APIM configuration: separate authorized sanitized snapshot required'])
    value = {'schema_version': 1, 'kind': 'syncscan-post-discovery-plan', 'source_import': identity,
             'profile': summary.get('profile'), 'collection_state': summary['state'],
             'current_apim': apim, 'system': facts.get('system', report.get('system', {})),
             'package_reconciliation': matches, 'homebrew': report.get('homebrew_versions', {}),
             'graphics_candidates': graphics, 'native_interface_candidates': native,
             'bluetooth_candidates': bluetooth, 'audio_candidates': audio,
             'startup_notification_candidates': integration, 'utility_presence': report.get('utility_presence', {}),
             'storage': report.get('storage_inventory', {}),
             'recovery': {'independent_execution_qualified': False, 'physical_restore_available': False,
                          'requirement': 'Known-good baseline, trusted target, storage reserve and independently qualified rescue path'},
             'missing_evidence': missing, 'tasks': tasks, 'next_milestone': tasks[0]['title'],
             'historical_data_overwritten': False, 'factory_data_overwritten': False,
             'live_transmit_enabled': False, 'hardware_validated': False,
             'continuation_action': 'Manager > Continue Development; explicit supported Codex CLI action, no active-session injection'}
    folder = private_root(home / 'reports/post-discovery')
    atomic_json(folder / (identity + '.json'), value)
    if summary.get('profile') and publish_current:
        import uuid
        profile = str(uuid.UUID(summary['profile']))
        folder = private_root(home / 'vehicles' / profile)
        atomic_json(folder / 'current-environment.json', value)
    return value
