"""Only synthetic VIN/configuration fixtures; no real Owner identifiers."""
import json
from pathlib import Path
import stat
import sys
import tempfile
import unittest
from unittest.mock import patch
from types import SimpleNamespace

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'tools'))
from syncscan.vehicle_onboarding import onboard, status, normalize_vpic, import_factory, allowed_url, fetch_official, VPIC, MOTORCRAFT
from syncscan.package import ROOT

VIN = '1FTFW1ET0GFA00000'
XML = f'<AS_BUILT_DATA><VEHICLE><VIN>{VIN}</VIN><BCE_MODULE><DATA LABEL="7D0-01-01"><CODE>0000</CODE><CODE>0000</CODE><CODE>0000</CODE></DATA></BCE_MODULE></VEHICLE></AS_BUILT_DATA>'.encode()


def vpic(vin=VIN, errors='0'):
    return json.dumps({'Count': 1, 'Results': [{'VIN': vin, 'Make': 'FORD', 'Model': 'Synthetic Reference', 'ModelYear': '2016', 'ErrorCode': errors, 'ErrorText': 'Decoded clean', 'PlantAddress': 'NOT NEEDED', 'Trim': ''}]}).encode()


class OnboardingTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory(); self.addCleanup(self.temp.cleanup)
        self.home = Path(self.temp.name)
        self.requests = []
    def fetch(self, url, limit):
        self.requests.append(url)
        if url == MOTORCRAFT:
            return {'status': 302, 'headers': {'location': '/Home/Index?ReturnUrl=/AsBuilt&message=Please%20log%20in'}, 'body': b''}
        return {'status': 200, 'headers': {}, 'body': vpic()}
    def test_authorization_is_mandatory_before_network_or_archival(self):
        for authorization in (False, None, 1, 'true'):
            with self.assertRaises(ValueError): onboard(self.home, 'profile', VIN, authorized=authorization, fetch=self.fetch)
        self.assertEqual(self.requests, [])
        self.assertFalse((self.home / 'vehicles').exists())
    def test_official_decode_and_account_boundary_preserve_private_data(self):
        result = onboard(self.home, 'profile', VIN, authorized=True, history={'version': 'self-reported'}, fetch=self.fetch)
        self.assertEqual(result['vpic']['status'], 'decoded')
        self.assertEqual(result['factory']['status'], 'account-required')
        self.assertEqual(result['vpic']['fields']['Model'], 'Synthetic Reference')
        self.assertIsNone(result['vpic']['fields']['Trim'])
        self.assertNotIn(VIN, json.dumps(result)); self.assertNotIn('NOT NEEDED', json.dumps(result))
        self.assertFalse(result['physical_writes'])
        folder = self.home / 'vehicles/profile'
        self.assertEqual(stat.S_IMODE(folder.stat().st_mode), 0o700)
        for path in folder.iterdir():
            self.assertEqual(stat.S_IMODE(path.stat().st_mode), 0o600)
        self.assertIn(VIN.encode(), (folder / 'vpic.json').read_bytes())
        self.assertEqual(status(self.home, 'profile'), result)
    def test_successful_decode_is_reused_offline_and_profile_identity_pinned(self):
        onboard(self.home, 'profile', VIN, authorized=True, fetch=self.fetch)
        self.requests.clear()
        onboard(self.home, 'profile', VIN, authorized=True, fetch=self.fetch)
        self.assertEqual(self.requests, [MOTORCRAFT])
        with self.assertRaises(ValueError): onboard(self.home, 'profile', '1FTFW1ET0GFA00001', authorized=True, fetch=self.fetch)
        self.assertEqual(self.requests, [MOTORCRAFT])
    def test_unrecognized_host_paths_queries_and_url_injections_rejected(self):
        self.assertTrue(allowed_url(VPIC.format(vin=VIN)))
        self.assertTrue(allowed_url(MOTORCRAFT))
        for url in ('http://www.motorcraftservice.com/AsBuilt', 'https://evil.test/'+VIN, MOTORCRAFT+'?VIN='+VIN, 'https://user:pass@www.motorcraftservice.com/AsBuilt', 'https://vpic.nhtsa.dot.gov:443/api/vehicles/DecodeVinValues/'+VIN+'?format=json', 'https://www.motorcraftservice.com:bad/AsBuilt', MOTORCRAFT+'\noutput=x'):
            with self.subTest(url=url): self.assertFalse(allowed_url(url))
    def test_foreign_redirect_never_receives_vin(self):
        def fetch(url, limit):
            self.requests.append(url)
            return {'status': 302, 'headers': {'location': 'https://evil.test/'+VIN}, 'body': b''}
        result = onboard(self.home, 'profile', VIN, authorized=True, fetch=fetch)
        self.assertEqual(len(self.requests), 2)
        self.assertTrue(all(url.startswith(('https://vpic.nhtsa.dot.gov/', 'https://www.motorcraftservice.com/')) for url in self.requests))
        self.assertEqual(result['vpic']['status'], 'unavailable')
        self.assertNotIn(VIN, json.dumps(result))
    def test_vpic_association_status_limits_and_missing_fields(self):
        for raw in (vpic('1FTFW1ET0GFA00001'), b'[]', b'{bad', b'{}', b'x'*1048577):
            with self.assertRaises(ValueError): normalize_vpic(raw, VIN)
        result = normalize_vpic(vpic(errors='1,6'), VIN)
        self.assertEqual(result['status'], 'decoded-with-limitations')
        self.assertEqual(result['error_codes'], [1, 6])
        self.assertFalse(result['current_equipment_verified'])
        raw = json.loads(vpic()); raw['Results'][0]['ErrorText'] = VIN
        self.assertNotIn(VIN, json.dumps(normalize_vpic(json.dumps(raw).encode(), VIN)))
    def test_network_errors_do_not_leak_private_url_or_enable_guesses(self):
        def failed(url, limit): raise OSError('PRIVATE URL '+url)
        result = onboard(self.home, 'profile', VIN, authorized=True, fetch=failed)
        self.assertNotIn(VIN, json.dumps(result))
        self.assertEqual(result['vpic']['status'], 'unavailable')
        self.assertEqual(result['factory']['status'], 'unavailable')
        self.assertNotIn('fields', result['vpic'])
    def test_factory_import_is_private_read_only_and_strictly_associated(self):
        result = import_factory(self.home, 'profile', VIN, XML, authorized=True)
        self.assertEqual(result['module_count'], 1); self.assertEqual(result['block_count'], 1)
        self.assertFalse(result['restoration_available']); self.assertFalse(result['comparison_available'])
        self.assertNotIn(VIN, json.dumps(result)); self.assertNotIn('000000000000', json.dumps(result))
        self.assertEqual((self.home/'vehicles/profile/factory.ab').read_bytes(), XML)
        with self.assertRaises(ValueError): import_factory(self.home, 'other', '1FTFW1ET0GFA00001', XML, authorized=True)
        self.assertFalse((self.home/'vehicles/other/factory.ab').exists())
        with self.assertRaises(ValueError): import_factory(self.home, 'other', VIN, b'<!DOCTYPE x>'+XML, authorized=True)
    def test_factory_import_pins_profile_and_updates_status(self):
        import_factory(self.home, 'profile', VIN, XML, authorized=True)
        self.assertEqual(status(self.home, 'profile')['factory']['status'], 'archived')
        other = '1FTFW1ET0GFA00001'
        with self.assertRaisesRegex(ValueError, 'association'):
            import_factory(self.home, 'profile', other, XML.replace(VIN.encode(), other.encode()), authorized=True)
        with self.assertRaises(ValueError):
            import_factory(self.home, 'other', VIN, XML, authorized=True, source='private '+VIN)

    def test_cache_requires_original_hash_and_matching_vin(self):
        onboard(self.home, 'profile', VIN, authorized=True, fetch=self.fetch)
        (self.home/'vehicles/profile/vpic.json').write_bytes(vpic('1FTFW1ET0GFA00001'))
        self.requests.clear()
        result = onboard(self.home, 'profile', VIN, authorized=True, fetch=self.fetch)
        self.assertEqual(result['vpic']['status'], 'decoded')
        self.assertEqual(len(self.requests), 2)

    def test_bad_response_is_not_archived_or_promoted(self):
        def fetch(url, limit):
            return {'status': 200, 'headers': {}, 'body': b'x' * (limit+1)}
        result = onboard(self.home, 'profile', VIN, authorized=True, fetch=fetch)
        self.assertEqual(result['vpic']['status'], 'unavailable')
        self.assertFalse((self.home/'vehicles/profile/vpic.json').exists())
        raw = json.loads(vpic()); raw['Count'] = True
        with self.assertRaises(ValueError): normalize_vpic(json.dumps(raw).encode(), VIN)
        raw = json.loads(vpic()); raw['Results'][0]['ErrorText'] = VIN.lower()
        self.assertNotIn(VIN.lower(), json.dumps(normalize_vpic(json.dumps(raw).encode(), VIN)))
        self.assertFalse(allowed_url(MOTORCRAFT+'\n'))

    def test_system_transport_hides_private_url_from_argv_and_never_follows_redirects(self):
        def run(args, **kwargs):
            self.assertNotIn(VIN, ' '.join(args))
            self.assertNotIn('--location', args)
            self.assertIn(VIN.encode(), kwargs['input'])
            Path(args[args.index('--dump-header')+1]).write_text('HTTP/2 302\nlocation: /account\n')
            Path(args[args.index('--output')+1]).write_bytes(b'')
            return SimpleNamespace(returncode=0)
        with patch('syncscan.vehicle_onboarding.subprocess.run', run):
            result = fetch_official(VPIC.format(vin=VIN))
        self.assertEqual(result['status'], 302)

    def test_repo_paths_symlinks_and_traversal_are_protected(self):
        for profile in ('../escape', '/tmp/private', '.', 'x/y'):
            with self.assertRaises(ValueError): onboard(self.home, profile, VIN, authorized=True, fetch=self.fetch)
        with self.assertRaises(ValueError): onboard(ROOT/'var/test-onboarding-forbidden', 'profile', VIN, authorized=True, fetch=self.fetch)
        (self.home/'vehicles').symlink_to(self.home/'elsewhere')
        with self.assertRaises(ValueError): onboard(self.home, 'profile', VIN, authorized=True, fetch=self.fetch)
        self.assertEqual(self.requests, [])
