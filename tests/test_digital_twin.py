import copy
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
import uuid
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'tools'))
from syncscan.digital_twin import DigitalTwins,VirtualOverlay,LEVELS,normalize
from syncscan.manager import Manager
from syncscan.packages import PackageCache
from syncscan.integrity import atomic_json

class DigitalTwinTests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory();self.addCleanup(self.tmp.cleanup)
        self.root=Path(self.tmp.name).resolve();self.twins=DigitalTwins(self.root)
        self.addCleanup(self.twins.cache.close)
        self.profile=str(uuid.uuid4())
        self.facts={'apim':{'part_number':'XX7T-14G371-AB','sync_version':'unknown'},'system':{'os':'QNX','release':'6.5.0','architecture':'armle-v7'},'packages':[{'part_number':'XX7T-14G381-AB','exact_version':None}],'partitions':[{'mount':'/fs/rwdata','total_bytes':128000000,'available_bytes':20000000}]}
    def build(self,env='stock'):return self.twins.build(self.profile,'Generic reference',self.facts,environment=env)
    def test_exact_missing_versions_never_substituted(self):
        m=self.build();self.assertEqual(m['packages'][0]['state'],'unavailable');self.assertFalse(m['deployment_ready']);self.assertEqual(m['required_package_ids'],[])
    def test_stock_homebrew_isolated_content_referenced(self):
        a=self.build();b=self.build('homebrew');self.assertNotEqual(a['replication_id'],b['replication_id']);self.assertEqual(a['storage']['virtual_disk_allocated_bytes'],0)
        self.assertEqual(self.twins.cache.inventory()['objects'],0)
        self.assertEqual(len(self.twins.report()['profiles']),2)
    def test_restart_idempotent_manifest_and_fidelity(self):
        a=self.build();b=self.twins.load(self.profile,'stock');self.assertEqual(a['replication_id'],b['replication_id'])
        self.assertEqual(b['headless_qualification']['result'],'passed');self.assertEqual(len(b['fidelity']),10)
        self.assertTrue(all(x['status']=='not-executed' for x in b['fidelity'][2:]))
    def test_tampered_facts_and_requests_rejected(self):
        a=self.build()
        for key,value in [('facts',{}),('required_package_ids',['research-ecc-header']),('environment','other')]:
            b=copy.deepcopy(a);b[key]=value
            with self.assertRaises(ValueError):self.twins.refresh(b)
    def test_edited_qualification_cannot_promote(self):
        a=self.build();a['capabilities']={'real_qnx':True};a['deployment_ready']=True
        a['fidelity']=[{'level':x,'status':'qualified'} for x in LEVELS]
        b=self.twins.refresh(a);self.assertFalse(b['capabilities']['real_qnx']);self.assertFalse(b['deployment_ready']);self.assertEqual(b['fidelity'][-1]['status'],'not-executed')
    def test_input_path_bounds_and_capacity_contradictions(self):
        for facts in ({'partitions':[{'mount':'/fs/../private'}]},{'partitions':[{'mount':'/fs/rwdata','total_bytes':1,'available_bytes':2}]},{'packages':[{'part_number':'bad'}]},{'packages':[{}]*257}):
            with self.assertRaises(ValueError):normalize(facts)
        for profile in ('../a','bad/name','a'*81):
            with self.assertRaises(ValueError):self.twins.build(profile,'Generic',{})
    def test_no_private_configuration_or_identifiers_copied(self):
        facts=copy.deepcopy(self.facts);facts.update(vin='PRIVATE',esn='SECRET',configuration={'VIN':'PRIVATE'},code='arbitrary')
        facts['system']['environment']={'TOKEN':'SECRET'}
        value=normalize(facts);self.assertNotIn('PRIVATE',json.dumps(value));self.assertNotIn('SECRET',json.dumps(value));self.assertNotIn('arbitrary',json.dumps(value))
    def test_index_corruption_and_symlink_refused(self):
        a=self.build();folder=self.twins.root/a['id'];atomic_json(folder/'latest.json',{'manifest':'../external','replication_id':a['replication_id']})
        with self.assertRaises(ValueError):self.twins.load(self.profile,'stock')
    def test_quota_forecast_unknown_packages_no_fake_savings(self):
        m=self.build();self.assertEqual(m['storage']['cache_forecast']['additional_download_bytes'],0);self.assertTrue(m['missing_components'])
    def test_copy_on_write_isolation_and_shared_base(self):
        source=self.root/'local';source.write_bytes(b'original')
        entry=self.twins.cache.import_local(source,authorized=True);sha=entry['sha256']
        a=VirtualOverlay(self.twins.cache,'one','stock',maximum=1024)
        b=VirtualOverlay(self.twins.cache,'two','homebrew',maximum=1024)
        a.attach('/fs/app/config',sha);b.attach('/fs/app/config',sha)
        a.write('/fs/app/config',b'changed')
        self.assertEqual(a.read('/fs/app/config'),b'changed');self.assertEqual(b.read('/fs/app/config'),b'original')
        self.assertEqual(self.twins.cache.path(sha).read_bytes(),b'original')
        a.remove('/fs/app/config')
        with self.assertRaises(FileNotFoundError):a.read('/fs/app/config')
        self.assertEqual(b.read('/fs/app/config'),b'original')
    def test_overlay_path_quota_and_corruption_guards(self):
        a=VirtualOverlay(self.twins.cache,'one','stock',maximum=32)
        for name in ('/fs/../system','/fs//file','../../host','/fs/./file'):
            with self.assertRaises(ValueError):a.write(name,b'x')
        with self.assertRaises(ValueError):a.write('/fs/data',b'x'*33)
        a.write('/fs/data',b'x'*20)
        with self.assertRaises(ValueError):a.write('/fs/other',b'y'*20)
        obj=next((self.twins.cache.root/'objects').iterdir());obj.chmod(0o600);obj.write_bytes(b'bad')
        with self.assertRaises(ValueError):a.read('/fs/data')
    def test_manager_native_worker_contract(self):
        manager=Manager(self.root/'manager');profile=manager.save_profile('Reference','Vehicle')[0]['id']
        m=manager.digital_twin_build(profile);self.assertFalse(m['deployment_ready'])
        report=manager.knowledge_report(query='',platform='',module='',hardware='',firmware='')
        self.assertEqual(report['statistics']['unique_definitions'],316);self.assertEqual(len(report['definitions']),334)
        db=manager.knowledge_build(profile,True);self.assertEqual(db['definition_count'],0)
        path=Path(__file__).resolve().parents[1]/'tools/manager_worker.py'
        run=subprocess.run([sys.executable,str(path),'--home',str(self.root/'manager')],input=json.dumps({'action':'digital-twin-report'}),text=True,capture_output=True,timeout=20)
        self.assertEqual(run.returncode,0,run.stdout+run.stderr);self.assertEqual(len(json.loads(run.stdout)['result']['profiles']),1)
    def test_official_import_sanitizes_and_preserves_profile(self):
        from test_discovery_inventory import xml
        manager=Manager(self.root/'manager');profile=manager.save_profile('Reference','Vehicle')[0]['id']
        raw=xml(extra='<VIN>PRIVATE-VIN</VIN><ESN>PRIVATE-ESN</ESN>');path=self.root/'input.xml';path.write_bytes(raw)
        report=manager.interrogator_import(path,profile);self.assertEqual(report['vehicle_profile'],profile)
        self.assertEqual(path.read_bytes(),raw)
        self.assertNotIn('PRIVATE',json.dumps(manager.digital_twin_report()))
        self.assertFalse((manager.home/'imports').exists())
if __name__=='__main__':unittest.main()
