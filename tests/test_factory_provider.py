"""Private factory provider fixtures are authored and contain synthetic VINs only."""
import hashlib
import json
import os
from pathlib import Path
import stat
import sys
import tempfile
import unittest
from unittest.mock import patch
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'tools'))
from syncscan.factory_provider import FactoryProvider
from syncscan.integrity import atomic_json
from syncscan.package import ROOT

VIN='1FTFW1ET0GFA00000'
OTHER='1FTFW1ET0GFA00001'

def xml(vin=VIN,code='01DA'):
    return f'<AS_BUILT_DATA><VEHICLE><VIN>{vin}</VIN><BCE_MODULE><DATA LABEL="7D0-01-01"><CODE>{code}</CODE></DATA></BCE_MODULE></VEHICLE></AS_BUILT_DATA>'.encode()

class FactoryTests(unittest.TestCase):
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory();self.addCleanup(self.temp.cleanup);self.root=Path(self.temp.name).resolve()
        self.home=self.root/'home';self.identity=self.home/'vehicles/profile/identity.json'
        atomic_json(self.identity,{'vin':VIN,'physical_writes':False})
        self.clock=[1000000000.0];self.provider=FactoryProvider(self.home,now=lambda:self.clock[0])
    def file(self,raw,name='source.ab'):
        p=self.root/name;p.write_bytes(raw);return p
    def load(self,raw=None,**kwargs):
        return self.provider.import_file('profile',self.file(raw or xml()),**kwargs)
    def test_account_gate_does_not_block_offline_provider_and_report_omits_vin(self):
        r=self.provider.report('profile');self.assertEqual(r['status'],'account-required');self.assertEqual(r['block_count'],0)
        self.assertFalse(r['authentication']['plaintext_credential_storage']);self.assertFalse(r['physical_execution'])
        self.assertNotIn(VIN,json.dumps(r));self.assertEqual(self.provider.report('new')['status'],'onboarding-required')
    def test_valid_factory_archive_deployment_private_association(self):
        r=self.load(checksum_profile='ford-apim-additive-8bit')
        self.assertEqual(r['status'],'cached');self.assertTrue(r['vin_associated']);self.assertEqual(r['block_count'],1)
        self.assertEqual(r['checksum_validation'],'ford-apim-additive-8bit');self.assertFalse(r['checksum_execution_qualified'])
        self.assertFalse(r['factory_originality_verified']);self.assertNotIn(VIN,json.dumps(r))
        payload=self.provider.deployment_files('profile')
        self.assertEqual(payload['files']['factory/factory.ab'],xml())
        self.assertEqual(payload['association']['vehicle_identity_sha256'],hashlib.sha256(VIN.encode()).hexdigest())
        self.assertFalse(payload['association']['physical_execution'])
        folder=self.home/'vehicles/profile/factory-provider'
        for p in folder.iterdir():self.assertEqual(stat.S_IMODE(p.stat().st_mode),0o600)
        self.assertEqual(stat.S_IMODE(folder.stat().st_mode),0o700)
    def test_unknown_checksum_remains_data_only_without_invented_algorithm(self):
        r=self.load(raw=xml(code='0000'));self.assertEqual(r['checksum_validation'],'unqualified; syntax only')
        self.assertFalse(r['checksum_execution_qualified']);self.assertFalse(self.provider.deployment_files('profile')['association']['physical_execution'])
        with self.assertRaises(ValueError):self.load(checksum_profile='guessed-universal-crc')
        with self.assertRaises(ValueError):self.load(raw=xml(code='01DB'),checksum_profile='ford-apim-additive-8bit')
    def test_vin_mismatch_and_invalid_xml_do_not_publish(self):
        for raw in (xml(OTHER),b'<!DOCTYPE x>'+xml(),b'not XML'):
            with self.subTest(raw=raw[:12]),self.assertRaises(ValueError):self.load(raw=raw)
        self.assertFalse((self.home/'vehicles/profile/factory-provider/latest.json').exists())
    def test_abt_import_cannot_impersonate_factory_or_deploy_factory_baseline(self):
        p=self.file(b'; authored export\n7D0G1G101DA\n','data.abt')
        with self.assertRaises(ValueError):self.provider.import_file('profile',p)
        r=self.provider.import_file('profile',p,source='Owner-authorized configuration export',checksum_profile='ford-apim-additive-8bit')
        self.assertEqual(r['status'],'cached');self.assertFalse(r['vin_associated']);self.assertFalse(r['factory_deployment_available'])
        self.assertIn('not factory data',r['baseline_kind'])
        with self.assertRaises(ValueError):self.provider.deployment_files('profile')
    def test_offline_comparison_preserves_unrelated_blocks_and_never_restores(self):
        self.load();current=self.file(xml(code='02DB'),'current.ab')
        r=self.provider.compare('profile',current)
        self.assertEqual(r['changes'][0]['different_bits'],'0301');self.assertFalse(r['physical_execution']);self.assertFalse(r['restoration_available'])
        self.assertTrue(r['baseline_vin_associated']);self.assertNotIn(VIN,json.dumps(r))
        with self.assertRaises(ValueError):self.provider.compare('profile',self.file(xml(OTHER),'other.ab'))
    def test_cache_tampering_and_identity_changes_fail_closed(self):
        r=self.load();folder=self.home/'vehicles/profile/factory-provider';sha=r['source_sha256']
        raw=folder/(sha+'.source');raw.write_bytes(b'corrupt')
        self.assertEqual(self.provider.report('profile')['status'],'cache-invalid')
        with self.assertRaises(ValueError):self.provider.deployment_files('profile')
        raw.write_bytes(xml());p=folder/(sha+'.json');record=json.loads(p.read_text());record['record']['source']='Synthetic qualification fixture';p.write_text(json.dumps(record))
        self.assertEqual(self.provider.report('profile')['status'],'cache-invalid')
        atomic_json(self.identity,{'vin':OTHER});self.assertEqual(self.provider.report('profile')['status'],'cache-invalid')
    def test_stale_age_clock_rollback_and_duplicate_import_do_not_fake_freshness(self):
        r=self.load();when=r['retrieved_at'];self.clock[0]+=181*86400
        self.assertEqual(self.provider.report('profile')['status'],'stale-review-required')
        with self.assertRaises(ValueError):self.provider.deployment_files('profile')
        duplicate=self.load();self.assertEqual(duplicate['retrieved_at'],when);self.assertEqual(duplicate['status'],'stale-review-required')
        self.clock[0]=when-301;self.assertEqual(self.provider.report('profile')['status'],'clock-untrusted')
        with self.assertRaises(ValueError):self.provider.deployment_files('profile')
    def test_interrupted_import_preserves_previous_committed_baseline(self):
        before=self.load();real=self.provider._write
        def fail(path,value):
            if Path(path).name=='latest.json':raise OSError('authored interruption')
            return real(path,value)
        with patch.object(self.provider,'_write',side_effect=fail),self.assertRaises(OSError):self.load(raw=xml(code='02DB'))
        after=self.provider.report('profile');self.assertEqual(after['source_sha256'],before['source_sha256']);self.assertEqual(after['status'],'cached')
    def test_path_symlink_repository_and_unsafe_provenance_rejected(self):
        source=self.file(xml());linked=self.root/'linked.ab';linked.symlink_to(source)
        with self.assertRaises(ValueError):self.provider.import_file('profile',linked)
        for profile in ('../escape','a/b',VIN):
            with self.assertRaises(ValueError):self.provider.import_file(profile,source)
            with self.assertRaises(ValueError):self.provider.report(profile)
        with self.assertRaises(ValueError):FactoryProvider(ROOT/'var/owner-private')
        for source_name in ('https://untrusted.invalid/'+VIN,'password=secret',VIN,{},None):
            with self.assertRaises(ValueError):self.provider.import_file('profile',source,source=source_name)
        bad=self.root/'unsafe-home';bad.symlink_to(self.home)
        with self.assertRaises(ValueError):FactoryProvider(bad)
        key=self.home/'factory-provider.key';key.chmod(0o644)
        with self.assertRaises(ValueError):FactoryProvider(self.home)
    def test_vin_matched_current_xml_is_not_promoted_to_factory_baseline(self):
        report=self.load(source='Owner-authorized configuration export')
        self.assertTrue(report['vin_associated'])
        self.assertFalse(report['factory_deployment_available'])
        self.assertNotIn('factory-source candidate',report['baseline_kind'])
        with self.assertRaises(ValueError):self.provider.deployment_files('profile')

    def test_no_network_or_imported_process_execution(self):
        with patch('subprocess.run',side_effect=AssertionError('No subprocess')),patch('urllib.request.urlopen',side_effect=AssertionError('No network')):
            self.load();self.provider.compare('profile',self.file(xml(),'current.xml'));self.provider.deployment_files('profile')

if __name__=='__main__':unittest.main()
