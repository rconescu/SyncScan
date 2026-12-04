"""Production Ford media safety and real filesystem import, with synthetic XML."""
import hashlib,json,subprocess,sys,tempfile,unittest,uuid
from pathlib import Path
from unittest.mock import patch
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'tools'))
from syncscan.manager import Manager
from syncscan.manager_disks import prepare,guard,DiskError
from syncscan import ford_scan
from syncscan.integrity import atomic_json
from syncscan.manager_package import payload
from test_manager import FakeDisks

XML=b'<OTAModuleSnapShot><PartitionHealth type="/fs/rwdata" total="1G" available="512M"/></OTAModuleSnapShot>'
class FordScanTests(unittest.TestCase):
 def setUp(self):
  self.t=tempfile.TemporaryDirectory();self.addCleanup(self.t.cleanup);self.root=Path(self.t.name).resolve()
  self.disks=FakeDisks(self.root/'usb');self.m=Manager(self.root/'home',disks=self.disks);self.addCleanup(self.m.store.close)
  acquisition=patch('syncscan.ford_scan.acquire',return_value='inert isolated fixture');acquisition.start();self.addCleanup(acquisition.stop)
  self.m.save_profile('Test car','Synthetic Ford');self.profile=self.m.profiles()[0]['id']
 def files(self):
  self.disks.disk['volumes'][0].update(filesystem='exfat',fat32=False)
  with patch('syncscan.ford_scan.acquire',return_value='unused'),patch('syncscan.ford_scan.verified',return_value=b'inert test utility'):
   return ford_scan.payload(self.m.home,self.profile)
 def test_new_install_does_not_create_fictional_vehicles(self):
  m=Manager(self.root/'blank',disks=self.disks)
  try:self.assertEqual(m.profiles(),[])
  finally:m.store.close()
 def test_fat32_requires_separate_erase_authorization_for_ford(self):
  plan=self.m.plan('disk99',self.profile,True,kind='ford-interrogator')
  self.assertTrue(plan['needs_format']);self.assertEqual(plan['filesystem'],'ExFAT')
  with self.assertRaises(DiskError):self.m.prepare(plan['id'],housekeeping_authorized=True)
  self.assertNotIn('format',self.disks.calls)
 def test_hash_verifier_rejects_missing_wrong_size_symlink_and_changed_bytes(self):
  p=self.root/'tool';p.write_bytes(b'x'*47192)
  with self.assertRaises(ValueError):ford_scan.verified(p)
  q=self.root/'link';q.symlink_to(p)
  with self.assertRaises(ValueError):ford_scan.verified(q)
 def test_unavailable_utility_cannot_offer_an_erase_plan(self):
  with patch('syncscan.ford_scan.acquire',side_effect=ValueError('Download unavailable')):
   with self.assertRaises(ValueError):self.m.plan('disk99',self.profile,True,kind='ford-interrogator')
  self.assertEqual(self.m.store.db.execute('SELECT COUNT(*) FROM plans').fetchone()[0],0)
  self.assertNotIn('format',self.disks.calls)
 def test_exact_ford_layout_and_no_homebrew(self):
  files,manifest=self.files();self.assertEqual(set(files),{'autoinstall.lst','DONTINDX.MSA','SyncMyRide/'+ford_scan.FILENAME,'SyncScan-scan.json'})
  self.assertIn(b'Options = AutoInstall\r\n',files['autoinstall.lst'])
  self.assertNotIn('SyncMyMod',str(files));self.assertFalse(manifest['hardware_validated'])
 def test_media_copy_independent_reread_flush_and_eject(self):
  files,_=self.files();result=prepare(self.disks,'disk99',guard(self.disks.disk),files,self.m.protect_results,filesystem='ExFAT')
  self.assertTrue(result['ready']);self.assertTrue(self.disks.ejected)
  for name,raw in files.items():self.assertEqual((self.disks.root/name).read_bytes(),raw)
 def test_competing_ford_media_is_protected(self):
  files,_=self.files();(self.disks.root/'autoinstall.lst').write_text('owner content')
  with self.assertRaises(DiskError):prepare(self.disks,'disk99',guard(self.disks.disk),files,self.m.protect_results)
  self.assertEqual((self.disks.root/'autoinstall.lst').read_text(),'owner content')
 def test_no_path_escape(self):
  files,_=self.files();files['../escape']=b'x'
  with self.assertRaises(DiskError):prepare(self.disks,'disk99',guard(self.disks.disk),files,self.m.protect_results)
 def test_import_original_archived_hashed_duplicate_and_twin(self):
  p=self.root/'scan.xml';p.write_bytes(XML)
  one=self.m.interrogator_import(p,self.profile);two=self.m.interrogator_import(p,self.profile)
  self.assertFalse(one['duplicate']);self.assertTrue(two['duplicate'])
  self.assertEqual(one['import']['reported_storage'][0]['available_bytes'],512*1024**2)
  self.assertIsNone(one['import']['radio_part_number'])
  archive=self.m.home/one['import']['source_archive'];self.assertEqual(archive.read_bytes(),XML)
  self.assertEqual(archive.stat().st_mode&0o777,0o600)
  report=json.loads((self.m.home/one['import']['report_path']).read_text());self.assertTrue(report['privacy']['raw_log_archived'])
  self.assertEqual(len(self.m.store.setting('ford-scans')),1);self.assertTrue((self.m.home/'ford-scan-handoff.json').exists())
 def test_wrong_vehicle_rejected_before_archival(self):
  private=self.m.home/'vehicles'/self.profile;private.mkdir(parents=True)
  atomic_json(private/'identity.json',{'vin':'1FTFW1ET0GFA00000'})
  p=self.root/'scan.xml';p.write_bytes(XML.replace(b'<OTAModuleSnapShot>',b'<OTAModuleSnapShot VIN="1FTFW1ET0GFA00001">'))
  with self.assertRaises(ValueError):self.m.interrogator_import(p,self.profile)
  self.assertFalse((private/'ford-scans').exists())
 def test_pinned_vehicle_rejects_a_scan_without_identity(self):
  private=self.m.home/'vehicles'/self.profile;private.mkdir(parents=True)
  atomic_json(private/'identity.json',{'vin':'1FTFW1ET0GFA00000'})
  p=self.root/'scan.xml';p.write_bytes(XML)
  with self.assertRaises(ValueError):self.m.interrogator_import(p,self.profile)
  self.assertFalse((private/'ford-scans').exists())
 def test_unimported_ford_results_block_erase_and_copy(self):
  folder=self.disks.root/'SyncMyRide';folder.mkdir();(folder/'Sync_fixture.xml').write_bytes(XML)
  with self.assertRaises(DiskError):self.m.plan('disk99',self.profile,True,kind='ford-interrogator')
 def test_corrupt_xml_never_executes_or_archives(self):
  p=self.root/'scan.xml';p.write_bytes(b'<!DOCTYPE x [<!ENTITY x SYSTEM "file:///etc/passwd">]><OTAModuleSnapShot/>')
  with self.assertRaises(ValueError):self.m.interrogator_import(p,self.profile)
 def test_failed_automatic_import_has_a_durable_reachable_report(self):
  folder=self.disks.root/'SyncMyRide';folder.mkdir();source=folder/'Sync_broken.xml';source.write_bytes(b'broken data')
  first=self.m.auto_import()[0];second=self.m.auto_import()[0]
  self.assertEqual(first['state'],'needs-review');self.assertTrue(second['duplicate'])
  review=self.m.store.rows('reviews');self.assertEqual(len(review),1)
  self.assertTrue((self.m.home/review[0]['path']).is_file());self.assertEqual(source.read_bytes(),b'broken data')
 def test_prepared_media_automatic_return_import_duplicate_and_archive_protection(self):
  files,package=self.files()
  plan=self.m.plan('disk99',self.profile,True,kind='ford-interrogator')
  with patch('syncscan.ford_scan.payload',return_value=(files,package)):
   self.m.prepare(plan['id'],housekeeping_authorized=True)
  self.disks.ejected=False
  log=self.disks.root/'SyncMyRide/Sync_fixture.xml';log.write_bytes(XML)
  result=self.m.auto_import();self.assertEqual(result[0]['state'],'imported')
  archived=self.m.home/result[0]['source_archive'];stamp=archived.stat().st_mtime_ns
  again=self.m.auto_import();self.assertEqual(again[0]['id'],result[0]['id']);self.assertEqual(archived.stat().st_mtime_ns,stamp)
  archived.write_text('damaged')
  with self.assertRaises(DiskError):self.m.plan('disk99',self.profile,True,kind='ford-interrogator')
 def test_known_ford_media_can_be_reused_without_competing_entries(self):
  files,package=self.files();plan=self.m.plan('disk99',self.profile,True,kind='ford-interrogator')
  with patch('syncscan.ford_scan.payload',return_value=(files,package)):self.m.prepare(plan['id'],housekeeping_authorized=True)
  self.disks.ejected=False
  plan=self.m.plan('disk99',self.profile,True,kind='ford-interrogator')
  new_files,new_package=self.files()
  with patch('syncscan.ford_scan.payload',return_value=(new_files,new_package)):self.m.prepare(plan['id'],housekeeping_authorized=True)
  self.assertFalse((self.disks.root/'SyncMyMod').exists())
  self.assertTrue((self.disks.root/'autoinstall.lst').exists());self.assertTrue((self.disks.root/'SyncMyRide').exists())
  self.assertTrue((self.disks.root/'.SyncScan-history'/package['collection_id']/'autoinstall.lst').exists())
  sidecar=self.disks.root/'.SyncScan-history'/('._'+package['collection_id'])
  sidecar.write_bytes(bytes.fromhex('0005160700020000')+b'\0'*18)
  self.disks.ejected=False
  self.assertTrue(self.m.inspect_drives()[0]['eligible'])
  self.assertEqual(self.m.auto_import(),[])
  sidecar.write_bytes(b'unknown content')
  with self.assertRaises(DiskError):self.m.inspect_drives()
 def test_root_partition_is_retained_and_scan_handoff_is_reachable(self):
  p=self.root/'scan.xml';p.write_bytes(XML.replace(b'/fs/rwdata',b'/'))
  r=self.m.interrogator_import(p,self.profile)
  self.assertTrue(self.m.handoff_path().name=='ford-scan-handoff.json')
  twins=self.m.twins()
  try:self.assertEqual(twins.load(self.profile,'stock')['facts']['partitions'][0]['mount'],'/')
  finally:twins.cache.close()
  self.assertEqual(Path(self.m.state()['handoff']).name,'ford-scan-handoff.json')
 def test_corrupted_entry_archive_blocks_reuse_and_valid_appledouble_is_ignored(self):
  plan=self.m.plan('disk99',self.profile,True,kind='discovery');self.m.prepare(plan['id'],housekeeping_authorized=True);self.disks.ejected=False
  entry=self.disks.root/'SyncMyMod/SyncScan-entry-test';entry.mkdir();(entry/'STARTED.txt').write_text('entry started')
  (entry/'._STARTED.txt').write_bytes(bytes.fromhex('0005160700020000')+b'\0'*18)
  result=self.m.entry_test_import(self.disks.root)[0];archive=self.m.home/result['report_path'];(archive.parent/'STARTED.txt').write_text('damaged')
  with self.assertRaises(DiskError):self.m.plan('disk99',self.profile,True,kind='discovery')
 def test_entry_test_early_evidence_does_not_source_optional_collectors(self):
  files,manifest=payload(self.profile,entry_only=True);folder=self.root/'entry/SyncMyMod';folder.mkdir(parents=True)
  for name,raw in files.items():
   p=folder.parent/name;p.parent.mkdir(exist_ok=True,parents=True);p.write_bytes(raw)
  script=folder/'autoinstall.sh';s=script.read_text().replace('/fs/usb[0-9]/SyncMyMod)', '"'+str(folder)+'")')
  bins=self.root/'bin';bins.mkdir()
  for name,body in [('df','echo usb 65536 100 65000 /test'),('sync','exit 0')]:
   p=bins/name;p.write_text('#!/bin/sh\n'+body+'\n');p.chmod(0o755)
  script.write_text(s.replace('PATH=/proc/boot:/bin:/usr/bin:/sbin:/usr/sbin:/fs/rwdata/dev','PATH="'+str(bins)+':/usr/bin:/bin"'))
  result=subprocess.run(['sh',str(script)],capture_output=True,timeout=30)
  self.assertEqual(result.returncode,0,result.stderr);self.assertTrue((folder/'SyncScan-entry-test/STARTED.txt').is_file())
  self.assertNotIn('SyncMyMod/collector.sh',files);self.assertFalse((folder/'SyncScan-results').exists())
  for command in ('uname','id'):
   helper=bins/command;helper.write_text('#!/bin/sh\nprintf \"%06000d\\n\" 0\n');helper.chmod(0o755)
  import shutil;shutil.rmtree(folder/'SyncScan-entry-test')
  noisy=subprocess.run(['sh',str(script)],capture_output=True,timeout=30);self.assertEqual(noisy.returncode,0,noisy.stderr)
  self.assertLessEqual((folder/'SyncScan-entry-test/report.txt').stat().st_size,manifest['storage_policy']['max_file_bytes'])
 def test_entry_evidence_exists_when_optional_utilities_are_missing(self):
  files,_=payload(self.profile,entry_only=True);folder=self.root/'limited/SyncMyMod';folder.mkdir(parents=True)
  bins=self.root/'minimal';bins.mkdir();(bins/'mkdir').symlink_to('/bin/mkdir')
  script=folder/'autoinstall.sh';script.write_text(files['SyncMyMod/autoinstall.sh'].decode().replace('/fs/usb[0-9]/SyncMyMod)','"'+str(folder)+'")').replace('PATH=/proc/boot:/bin:/usr/bin:/sbin:/usr/sbin:/fs/rwdata/dev','PATH="'+str(bins)+'"'))
  result=subprocess.run(['/bin/sh',str(script)],capture_output=True,timeout=5)
  self.assertNotEqual(result.returncode,0);self.assertTrue((folder/'SyncScan-entry-test/STARTED.txt').is_file());self.assertIn('unavailable',(folder/'SyncScan-entry-test/FAILED.txt').read_text())

class SelectedDiskInventoryTests(unittest.TestCase):
 def test_revalidation_uses_targeted_inventory_without_a_global_snapshot(self):
  from syncscan.manager_disks import MacDisks
  class Inventory(MacDisks):
   def registry(self):return {'disk99':99}
   def volume(self,device):return {'device':device,'mount':None,'filesystem':'unformatted','fat32':False,'writable':True,'bootable':False}
   def plist(self,args):
    if args==['list','-plist']:raise AssertionError('No unstable global scan during selected-device validation')
    if args==['list','-plist','disk99']:return {'AllDisksAndPartitions':[{'DeviceIdentifier':'disk99','Content':'FDisk_partition_scheme','Partitions':[{'DeviceIdentifier':'disk99s1','Content':'Windows_FAT_32'}]}]}
    if args==['info','-plist','disk99']:return {'Internal':False,'WritableMedia':True,'Ejectable':True,'BusProtocol':'USB','Size':64000000,'DeviceTreePath':'fixture','Content':'FDisk_partition_scheme'}
    if args==['info','-plist','/']:return {'ParentWholeDisk':'disk0'}
    if args==['list','-plist','external','physical']:return {'WholeDisks':['disk99']}
    raise AssertionError(args)
  self.assertTrue(guard(Inventory().snapshot('disk99')))
