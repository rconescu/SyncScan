import copy
import decimal
import json
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest
import uuid

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'tools'))
from syncscan.discovery import executable_header,ingest,parse_interrogator,validate_run
from syncscan.manager_package import payload
from test_manager import fixture_v2

HEADER=bytes.fromhex('7f454c4601010100000000000000000002002800')
PN='ABCD-14G381-AAA'
APIM='ABCD-14G371-AAA'

def xml(*,pn=PN,package_hex=None,partitions='',extra='',namespace=True):
    package_hex=package_hex if package_hex is not None else (pn+'\x00').encode().hex()
    return (f'<OTAModuleSnapShot'+(' xmlns="urn:ford/com/productdesign/ipp/ModuleSnapshot/v2.0"' if namespace else '')+'>'
            f'<DID didType="ECU Delivery Assembly Number" didValue="F113"><Response>{APIM}</Response></DID>'
            f'<DID didType="Embedded Consumer Operating System Part Number" didValue="F188"><Response>{pn}</Response></DID>'
            f'<DID didType="Installed Package Identifiers" didValue="8060"><Response>{package_hex}</Response></DID>'
            +partitions+extra+'</OTAModuleSnapShot>').encode()

class InventoryDiscoveryTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp=tempfile.TemporaryDirectory();cls.root=Path(cls.tmp.name).resolve()
        def transform(script):
            (cls.root/'Version.inf').write_text(f'Version=3.4.23188\nAPIM_PART_NUMBER={APIM}\nCIP_VERSION=1.2\nVIP_VERSION=3.4\nVIN=PRIVATE-DO-NOT-COLLECT\n')
            script=script.replace('probe installed_packages ls -1 /fs/rwdata/.Version',f"probe installed_packages printf '%s\\n' '{PN}.inf' 'PRIVATE-PAIRED-DEVICE' 'bad.bin'")
            script=script.replace('probe package_images ls -1 /fs/images',"probe package_images printf '%s\\n' 'apps.img' 'gracenotes.img' 'PRIVATE-HOME.img'")
            return script.replace('probe executable_abi od -An -t x1 -N64 /proc/boot/procnto',f"probe executable_abi printf '%s\\n' '{HEADER.hex()}'")
        cls.fixture,cls.manifest,_=fixture_v2(cls.root,inventory=True,transform=transform)
    @classmethod
    def tearDownClass(cls):cls.tmp.cleanup()
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory();self.addCleanup(self.tmp.cleanup);self.root=Path(self.tmp.name).resolve()
    def test_new_pass_keeps_existing_storage_limits_and_probe_receipts(self):
        _,manifest,_,rows=validate_run(self.fixture)
        self.assertEqual(manifest['package_version'],'0.5.1');self.assertEqual(len(rows),24)
        files,package=payload(str(uuid.uuid4()))
        self.assertEqual(package['version'],'0.5.3');self.assertFalse(package['replication_inventory']['binary_copying'])
        self.assertLessEqual(package['storage_policy']['ram_staging_budget_bytes'],65536)
        self.assertEqual(package['storage_policy']['max_seconds'],180)
        self.assertEqual(package['storage_policy']['max_output_bytes'],1048576)
        self.assertEqual(package['storage_policy']['max_file_bytes'],32768)
        self.assertLess(sum(map(len,files.values())),65536)
    def test_safe_inventory_is_normalized_without_exact_binary_or_execution_claims(self):
        report=ingest(self.fixture,self.root/'report.json');facts=report['replication_inputs']
        self.assertEqual(facts['apim']['part_number'],APIM);self.assertEqual(facts['apim']['sync_version'],'3.4.23188')
        self.assertEqual(facts['apim']['cip_version'],'1.2')
        self.assertEqual([p['part_number'] for p in facts['packages']],[PN])
        self.assertIsNone(facts['packages'][0]['exact_version']);self.assertIsNone(facts['packages'][0]['sha256'])
        self.assertFalse(facts['package_inventory_complete']);self.assertFalse(facts['hardware_validated']);self.assertFalse(facts['live_transmit_enabled'])
        self.assertEqual(facts['image_names'],['apps.img','gracenotes.img'])
        self.assertEqual(facts['system']['executable_abi']['bits'],32);self.assertEqual(facts['system']['executable_abi']['endianness'],'little')
        self.assertEqual(facts['system']['executable_abi']['machine_name'],'ARM');self.assertFalse(facts['system']['executable_abi']['complete_abi_qualified'])
        self.assertEqual(report['hardware_inventory']['apim_part_number'],APIM)
        self.assertNotIn('PRIVATE',json.dumps(facts));self.assertNotIn('PRIVATE',(self.fixture/'probes/installed_packages.txt').read_text())
    def test_old_manager_package_remains_independently_buildable_and_importable(self):
        run,_,_=fixture_v2(self.root/'old',inventory=False)
        _,manifest,_,rows=validate_run(run)
        self.assertEqual(manifest['package_version'],'0.4.0');self.assertEqual(len(rows),21)
        facts=ingest(run,self.root/'old-report.json')['replication_inputs']
        self.assertEqual(facts['packages'],[]);self.assertFalse(facts['package_inventory_complete'])
    def test_probe_filters_discard_private_or_unqualified_names_before_usb(self):
        source=(Path(__file__).resolve().parents[1]/'discovery/manager/storage-preflight.sh').read_text()
        function=source[source.index('storage_stream()'):source.index('inventory_safe()')]
        raw=(PN+'.inf\nPRIVATE-VIN-log.txt\n'+PN+'_Version.inf\nBAD-PACKAGE.inf\n').encode()
        result=subprocess.run(['sh','-c',function+'\nstorage_stream installed_packages\n'],input=raw,capture_output=True,check=True).stdout
        self.assertEqual(result,(PN+'.inf\n'+PN+'_Version.inf\n').encode())
    def test_elf_header_rejects_invalid_and_never_claims_complete_abi(self):
        result=executable_header(HEADER.hex().encode());self.assertFalse(result['complete_abi_qualified'])
        for value in (b'',b'00'*20,b'7f454c46',HEADER.hex().encode()+b'00',b'PRIVATE'+HEADER.hex().encode()):
            self.assertIn('unavailable',executable_header(value)['status'])

class OfficialInterrogatorTests(unittest.TestCase):
    def test_metadata_subset_and_rounded_partition_sizes(self):
        raw=xml(partitions='<PartitionHealth type="/fs/images/" total="3.7G" available="939M"/>',extra='<VIN>PRIVATEVIN</VIN><Serial>PRIVATE-SERIAL</Serial><SyncData>CERTIFICATE</SyncData><DID didType="Direct Configuraation DID DE" didValue="DE00"><Response>0123456789ABCDEF</Response></DID>')
        result=parse_interrogator(raw)
        self.assertEqual(result['apim']['part_number'],APIM);self.assertEqual(result['packages'][0]['part_number'],PN)
        self.assertEqual(result['partitions'][0]['total_bytes'],int(decimal.Decimal('3.7')*1024**3))
        self.assertIn('approximate',result['partitions'][0]['precision'])
        self.assertNotIn('PRIVATE',json.dumps(result));self.assertNotIn('CERTIFICATE',json.dumps(result));self.assertNotIn('0123456789ABCDEF',json.dumps(result))
        self.assertIsNone(result['system']['os']);self.assertFalse(result['hardware_validated']);self.assertFalse(result['configuration']['mutation_authority'])
    def test_package_hex_padding_and_duplicate_identifiers_are_normalized(self):
        encoded=(PN+'\x00\x00_'+PN+'\x00ABCD-14G423-AAA').encode().hex()
        result=parse_interrogator(xml(package_hex=encoded))
        self.assertEqual([p['part_number'] for p in result['packages']],[PN,'ABCD-14G423-AAA'])
        self.assertEqual(result['packages'][1]['kind'],'gracenote')
    def test_rejects_dtd_entities_invalid_encoding_and_structure(self):
        for raw in (b'<!DOCTYPE x [<!ENTITY s SYSTEM "file:///etc/passwd">]><OTAModuleSnapShot/>',b'\xffinvalid',b'<other/>',b'X'*1048577,b'<OTAModuleSnapShot/>'):
            with self.subTest(raw=raw[:20]),self.assertRaises(ValueError):parse_interrogator(raw)
        self.assertEqual(parse_interrogator(xml().decode().encode('utf-16'))['apim']['part_number'],APIM)
        with self.assertRaises(ValueError):parse_interrogator(b'<OTAModuleSnapShot>'+b'<x>'*26+b'</x>'*26+b'</OTAModuleSnapShot>')
    def test_duplicate_did_is_rejected_but_partition_alias_is_preserved_without_guessing(self):
        with self.assertRaises(ValueError):parse_interrogator(xml(extra=f'<DID didType="ECU Delivery Assembly Number" didValue="F113"><Response>{APIM}</Response></DID>'))
        result=parse_interrogator(xml(extra='<PartitionHealth type="/fs/images/" total="8G" available="1G"/><PartitionHealth type="/fs/images/" total="16G" available="1G"/>'))
        self.assertEqual(result['partitions'],[])
        self.assertEqual(result['ambiguous_partition_mounts'],['/fs/images'])
        self.assertEqual(len(result['partition_observations']),2)
    def test_rejects_invalid_package_or_capacity_instead_of_selecting_arbitrarily(self):
        for raw in (xml(package_hex='41'),xml(package_hex='Z0'),xml(partitions='<PartitionHealth type="/fs/images/" total="1G" available="2G"/>'),xml(partitions='<PartitionHealth type="/fs/images/" total="999999999999T" available="1G"/>')):
            with self.assertRaises(ValueError):parse_interrogator(raw)
    def test_private_unknown_partitions_and_security_fields_never_become_configuration(self):
        raw=xml(partitions='<PartitionHealth type="/private/PHONE-NAME" total="1G" available="1G"/>',extra='<DID didType="VIN" didValue="F190"><Response>PRIVATEVIN</Response></DID><DID didType="security" didValue="DEAD"><Response>RUN A SCRIPT</Response></DID>')
        result=parse_interrogator(raw);self.assertEqual(result['partitions'],[])
        self.assertNotIn('PRIVATE',json.dumps(result));self.assertNotIn('RUN A SCRIPT',json.dumps(result))
