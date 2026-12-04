"""Sanitized structural regression for a genuine invalid Ford response.

No original vehicle identifiers, configuration bytes or storage measurements are
used. The failure mechanism is six XML-forbidden VT characters in Response text.
"""
import hashlib
import json
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'tools'))
from syncscan import discovery,ford_results
from syncscan.integrity import atomic_json
import test_ford_scan as ford_tests


def returned_log():
    d='<d:DID didValue="{}" didType="{}"><d:Response>{}</d:Response></d:DID>'
    values=[d.format('8033','Embedded Consumer Operating System Part Number','TEST-14G381-AB'),
            d.format('8060','Packages',('TEST-14G423-AB\0').encode().hex())]
    values += [d.format(n,'Unavailable optional identification','\x0b') for n in ('F110','F111','F113','F124','F188','F18C')]
    values += [d.format('DE00','Current settings','Blank')]
    values += [d.format('F141','Private subnode serial','SIM-SERIAL-001'),d.format('F1D0','ECU MAC','02:00:00:00:00:01')]
    return ('<?xml version="1.0" encoding="UTF-8"?><p:OTAModuleSnapShot xmlns:p="urn:ford/com/productdesign/ipp/ModuleSnapshot/v2.0" xmlns:d="urn:ford/Vehicle/Module/Info"><d:VIN>1FTFW1ET0GFA00000</d:VIN>'+''.join(values)+
            '<d:AdditionalAttributes RAM="536870912" vmcuVersion="TEST_1.0"><d:PartitionHealth type="/fs/rwdata/" total="2G" available="1G"/><d:PartitionHealth type="/fs/sd/MAP/" total="5G" available="1M"/><d:PartitionHealth type="/fs/sd/MAP/" total="6G" available="2M"/></d:AdditionalAttributes></p:OTAModuleSnapShot>').encode()


class FordDocumentRecoveryTests(unittest.TestCase):
    def test_only_whole_bad_responses_are_quarantined_never_repaired_into_values(self):
        raw=returned_log();result=discovery.parse_interrogator(raw)
        self.assertEqual(result['source_sha256'],hashlib.sha256(raw).hexdigest())
        self.assertEqual(result['collection_quality']['quarantined_response_count'],6)
        self.assertEqual(result['collection_quality']['unavailable_placeholder_count'],1)
        self.assertEqual(result['collection_quality']['status'],'partial')
        self.assertIsNone(result['apim']['part_number'])
        self.assertEqual(result['apim']['sync_package'],'TEST-14G381-AB')
        self.assertEqual(len(result['partition_observations']),3)
        self.assertEqual(result['ambiguous_partition_mounts'],['/fs/sd/MAP'])
        self.assertEqual(result['system']['reported_ram_bytes'],536870912)
        altered=raw.replace(b'>\x0b<',b'>FAKE-14G371-AB\x0b<')
        self.assertIsNone(discovery.parse_interrogator(altered)['apim']['part_number'])
        self.assertNotIn('1FTFW1ET0GFA00000',json.dumps(result))
        with self.assertRaises(ValueError):
            discovery.parse_interrogator(b'<OTAModuleSnapShot><DID didValue="F113"><Response>Blank</Response></DID></OTAModuleSnapShot>')

    def test_invalid_markup_attributes_entities_and_controls_outside_leaf_still_rejected(self):
        for raw in (returned_log().replace(b'<p:OTAModule',b'<\x0bp:OTAModule'),
                    returned_log().replace(b'RAM="536870912"',b'RAM="53\x0b6870912"'),
                    returned_log().replace(b'>\x0b<',b'><nested>\x0b</nested><'),
                    returned_log().replace(b'<?xml version="1.0" encoding="UTF-8"?>',b'<!DOCTYPE x [<!ENTITY y SYSTEM "https://invalid.example/">]>')):
            with self.subTest(raw=raw[:50]),self.assertRaises(ValueError):discovery.parse_interrogator(raw)

    def test_utf16_bom_and_utf8_bom_preserve_original_identity(self):
        text=returned_log().decode().replace('encoding="UTF-8"','encoding="UTF-16"')
        for raw in (text.encode('utf-16'),b'\xef\xbb\xbf'+returned_log()):
            value=discovery.parse_interrogator(raw)
            self.assertEqual(value['source_sha256'],hashlib.sha256(raw).hexdigest())

    def test_bounded_nested_case_varied_discovery_and_no_links(self):
        with tempfile.TemporaryDirectory() as folder:
            root=Path(folder);p=root/'Results/Radio';p.mkdir(parents=True)
            (p/'SYNC_RETURN.XML').write_bytes(returned_log());(p/'unexpected.xml').write_bytes(returned_log())
            hidden=root/'.SyncScan-history';hidden.mkdir();(hidden/'Sync_old.xml').write_bytes(returned_log())
            self.assertEqual(len(ford_results.discover(root)),2)
            (root/'Sync_link.xml').symlink_to(p/'SYNC_RETURN.XML')
            self.assertEqual(len(ford_results.discover(root)),3)
            with self.assertRaises(ValueError):ford_results.read_result(root/'Sync_link.xml')


class FordImportRecoveryTests(unittest.TestCase):
    setUp=ford_tests.FordScanTests.setUp
    files=ford_tests.FordScanTests.files
    def test_targeted_alternate_is_only_offered_after_missing_identification(self):
        with self.assertRaises(ValueError):self.m.plan('disk99',self.profile,True,kind='ford-interrogator-identification')
        p=self.root/'returned.xml';p.write_bytes(returned_log());self.m.interrogator_import(p,self.profile)
        self.disks.disk['volumes'][0].update(filesystem='exfat',fat32=False)
        plan=self.m.plan('disk99',self.profile,True,kind='ford-interrogator-identification')
        self.assertEqual(plan['filesystem'],'ExFAT')
        with patch('syncscan.ford_scan.acquire',return_value='isolated fixture'),patch('syncscan.ford_scan.verified',return_value=b'inert utility fixture'):
            files,manifest=__import__('syncscan.ford_scan',fromlist=['payload']).payload(self.m.home,self.profile,'AC')
        self.assertEqual(manifest['version'],'GB5T-14G386-AC')
        self.assertIn('SyncMyRide/GB5T-14G386-AC_1587495565000.TAR.GZ',files)
        self.assertNotIn('SyncMyMod',str(files))
    def test_actual_failure_shape_imports_without_touching_original(self):
        p=self.root/'returned.xml';raw=returned_log();p.write_bytes(raw)
        identity=self.m.home/'vehicles'/self.profile/'identity.json'
        atomic_json(identity,{'vin':'1FTFW1ET0GFA00000'})
        before=p.stat().st_mtime_ns;value=self.m.interrogator_import(p,self.profile)
        self.assertEqual(p.read_bytes(),raw);self.assertEqual(p.stat().st_mtime_ns,before)
        self.assertEqual(value['import']['collection_quality']['status'],'partial')
        report=json.loads((self.m.home/value['import']['report_path']).read_text())
        self.assertIn('did not return current settings',report['configuration']['status'])
        self.assertFalse((self.m.home/value['import']['report_path']).with_name('current-settings.json').exists())
        self.assertEqual((self.m.home/value['import']['source_archive']).read_bytes(),raw)
        self.assertTrue(self.m.interrogator_import(p,self.profile)['duplicate'])
        self.assertEqual(len(self.m.store.setting('ford-scans')),1)

    def test_one_bad_file_cannot_block_valid_results_and_all_are_saved(self):
        files,package=self.files();plan=self.m.plan('disk99',self.profile,True,kind='ford-interrogator')
        with patch('syncscan.ford_scan.payload',return_value=(files,package)):self.m.prepare(plan['id'],housekeeping_authorized=True)
        self.disks.ejected=False
        folder=self.disks.root/'results/nested';folder.mkdir(parents=True)
        (folder/'SYNC_GOOD.XML').write_bytes(returned_log());(folder/'Sync_bad.xml').write_bytes(b'<bad')
        result=self.m.auto_import()
        self.assertEqual({r['state'] for r in result},{'imported','needs-review'})
        self.assertEqual(len(list((self.m.home/'ford-inbox').glob('*/original.xml'))),2)
        self.assertTrue(all(x['duplicate'] for x in self.m.auto_import()))

    def test_vin_mismatch_is_saved_unassigned_and_explicit_reassociation_checks_vin(self):
        p=self.root/'returned.xml';raw=returned_log();p.write_bytes(raw)
        atomic_json(self.m.home/'vehicles'/self.profile/'identity.json',{'vin':'1FTFW1ET0GFA00001'})
        with self.assertRaises(ValueError):self.m.interrogator_import(p,self.profile)
        digest=hashlib.sha256(raw).hexdigest();self.assertEqual((self.m.home/'ford-inbox'/digest/'original.xml').read_bytes(),raw)
        self.assertEqual(self.m.store.setting('ford-scans',[]),[])
        with self.assertRaises(ValueError):self.m.import_saved_ford_scan(digest,self.profile)
        self.m.save_profile('Second test','Independent vehicle');second=self.m.profiles()[-1]['id']
        atomic_json(self.m.home/'vehicles'/second/'identity.json',{'vin':'1FTFW1ET0GFA00000'})
        self.assertEqual(self.m.import_saved_ford_scan(digest,second)['import']['profile'],second)

    def test_interrupted_import_restarts_from_verified_original(self):
        p=self.root/'returned.xml';p.write_bytes(returned_log())
        with patch.object(self.m,'twins',side_effect=OSError('interrupted build')):
            with self.assertRaises(OSError):self.m.interrogator_import(p,self.profile)
        self.assertEqual(len(list((self.m.home/'ford-inbox').glob('*/original.xml'))),1)
        self.disks.ejected=True
        result=self.m.auto_import()
        self.assertEqual(result[0]['state'],'imported')
        self.assertEqual(self.m.auto_import(),[])
