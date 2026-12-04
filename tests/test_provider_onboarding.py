"""Private lifecycle integration, with authored packages and synthetic identities."""
import io
import json
from pathlib import Path
import sys
import tarfile
import tempfile
import unittest
from unittest.mock import patch
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'tools'))
from syncscan.manager import Manager
from syncscan.vehicle_onboarding import onboard,historical_reference

VIN='1FTFW1ET0GFA00000'

class PrivateLifecycleTests(unittest.TestCase):
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory();self.addCleanup(self.temp.cleanup)
        self.home=Path(self.temp.name)/'manager';self.manager=Manager(self.home)
        self.manager.save_profile('Test vehicle','Synthetic Ford reference')
        self.addCleanup(self.manager.store.close)
        self.profile=self.manager.store.rows('profiles')[0]['id']
    def package(self,path):
        path.parent.mkdir(parents=True,exist_ok=True)
        with tarfile.open(path,'w:gz') as archive:
            raw=b'authored inert test data';entry=tarfile.TarInfo('payload.txt');entry.size=len(raw)
            archive.addfile(entry,io.BytesIO(raw))
    def test_partial_download_retried_then_restart_duplicate_suppressed(self):
        path=self.home/'provider-inbox/nested/5U5T-14G381-ZZ_123456789.TAR.GZ'
        path.parent.mkdir(parents=True);path.write_bytes(b'incomplete')
        self.assertEqual(self.manager.import_provider_downloads(),[])
        self.package(path)
        result=self.manager.import_provider_downloads()
        self.assertEqual(len(result),1);self.assertEqual(result[0]['status'],'indexed-untrusted')
        restarted=Manager(self.home)
        try:self.assertEqual(restarted.import_provider_downloads(),[])
        finally:restarted.store.close()
        report=json.loads(next((self.home/'reports/packages').glob('*.json')).read_text())
        self.assertFalse(report['physical_execution']);self.assertFalse(report['analysis']['executed'])
    def test_provider_symlink_does_not_import_external_files(self):
        external=Path(self.temp.name)/'5U5T-14G381-ZZ_123456789.TAR.GZ';self.package(external)
        root=self.home/'provider-inbox';root.mkdir();(root/external.name).symlink_to(external)
        self.assertEqual(self.manager.import_provider_downloads(),[])
    def test_history_survives_onboarding_refresh_without_becoming_measured_inventory(self):
        def fetch(url,limit):
            if 'motorcraft' in url:return {'status':302,'headers':{'location':'/Home/Index?message=login'},'body':b''}
            return {'status':200,'headers':{},'body':json.dumps({'Count':1,'Results':[{'VIN':VIN,'Make':'FORD','ErrorCode':'0','ErrorText':''}]}).encode()}
        history={'historical':{'sync_version':'3.4','sync_build':'21020_PRODUCT','gracenote_version':'1.1.1.2218','private_note':VIN}}
        onboard(self.home,self.profile,VIN,authorized=True,history=history,fetch=fetch)
        with patch('syncscan.vehicle_onboarding.fetch_official',fetch):
            result=self.manager.vehicle_onboarding(self.profile,VIN,True)
        self.assertNotIn(VIN,json.dumps(result));self.assertNotIn('private_note',json.dumps(result))
        self.assertEqual(historical_reference(self.home,self.profile)['sync_build'],'21020_PRODUCT')
        self.assertFalse(result['historical']['current_inventory_verified'])
        self.assertIsNone(result['historical']['qnx_version'])
        self.assertEqual(self.manager.digital_twin_report()['historical_references'][0]['reference']['sync_version'],'3.4')

if __name__=='__main__':unittest.main()
