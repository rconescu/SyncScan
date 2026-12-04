import ctypes as C
import hashlib
import json
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'tools'))
from syncscan.application import Application
from syncscan.assurance import Policies,Ledger,SandboxFiles,BoundedLog,inventory_owned_directory
from syncscan.recovery import FixtureDeployment,rescue_payload,rescue_result
from syncscan.model import Simulator
from syncscan.assurance_simulation import AssuranceSimulation

P={'total':128000000,'available':64000000,'minimum_free':8000000,'recovery_reserve':8000000,'writable':1,'policy_qualified':1}
B={'compressed':1024,'installed':4096,'extraction':65536,'existing':0,'rollback':4096,'journal':1048576,'overhead':4096,'runtime':98304,'external_staging':1}

class AssuranceTests(unittest.TestCase):
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory();self.addCleanup(self.temp.cleanup);self.root=Path(self.temp.name).resolve()
        self.app=Application();self.addCleanup(self.app.close)
    def row(self,ledger):return ledger.create(target='fixture',module='module',firmware='f1',operation='fixture-multimodule',before={'x':0},intended={'x':1})
    def test_partition_budget_and_extraction_peak(self):
        policy=Policies();self.assertTrue(policy.storage(P,B)['allowed'])
        for partition in ({**P,'available':1024},{**P,'policy_qualified':0},{**P,'writable':0},{**P,'available':128000001}):self.assertFalse(policy.storage(partition,B)['allowed'])
        self.assertFalse(policy.storage(P,{**B,'extraction':64000000})['allowed'])
        self.assertFalse(policy.storage(P,{**B,'installed':2**64-1})['allowed'])
    def test_storage_uses_separate_partitions_no_aggregate_credit(self):
        rig=AssuranceSimulation(self.app);self.addCleanup(rig.close)
        rig.scenario('full-images')
        self.assertTrue(Policies().storage(rig.partitions['rwdata'],B)['allowed'])
        with self.assertRaises(ValueError):rig.execute('install')
    def test_unknown_stale_reverse_and_contradictory_gear_block_direct_backend(self):
        for scenario in (1,9,10,11,12,13):
            self.app.scenario(scenario)
            for op in ('configuration','active-diagnostics','routine','undo','audio','storage','install','layout','developer'):
                with self.subTest(scenario=scenario,op=op),self.assertRaises(ValueError):self.app.require(op)
            with self.assertRaises(ValueError):self.app.audio_hardware(3)
        self.app.scenario(0);self.app.require('configuration')
    def test_park_to_drive_invalidates_prepared_command(self):
        self.app.backup();token=self.app.prepare({'welcome_lighting':False},True);self.app.scenario(1)
        with self.assertRaises(ValueError):self.app.commit(token,True)
        self.assertTrue(self.app.config()['welcome_lighting'])
        self.assertEqual(self.app.snapshot()['menu'],'Gauges')
        self.app.scenario(9);self.assertEqual(self.app.snapshot()['vehicle_state']['surface'],2)
        self.app.scenario(0);self.app.require('layout')
        with self.assertRaises(ValueError):self.app.commit(token,True)
    def test_layout_edit_backend_rejects_unknown_gear(self):
        model=Simulator();self.addCleanup(model.close);model.set_scenario('unknown-gear')
        with self.assertRaises(ValueError):model.save_layouts(model.layouts)
    def test_native_commit_requires_durable_sink(self):
        original=self.app.config();self.app.backup();token=self.app.prepare({'welcome_lighting':False},True)
        self.app.ledger._write=lambda rows: (_ for _ in ()).throw(OSError('disk full'))
        with self.assertRaises(ValueError):self.app.commit(token,True)
        self.assertEqual(original,self.app.config())
    def test_low_partition_blocks_actual_shared_configuration(self):
        self.app.backup();self.app.storage_available(0)
        with self.assertRaises(ValueError):self.app.prepare({'welcome_lighting':False},True)
    def test_ledger_fsync_intent_integrity_and_restart(self):
        ledger=Ledger(self.root/'ledger');row=self.row(ledger);ledger.begin(row,{'gear':'P'})
        reopened=Ledger(self.root/'ledger');self.assertEqual(reopened.records[0]['state'],'executing')
        with self.assertRaises(ValueError):self.row(reopened)
        raw=json.loads(ledger.path.read_text());raw['records'][0]['before']={'x':9};ledger.path.write_text(json.dumps(raw))
        with self.assertRaises(ValueError):Ledger(self.root/'ledger')
    def test_journal_serialized_capacity_preserves_existing(self):
        ledger=Ledger(self.root/'ledger');row=self.row(ledger);before=ledger.path.read_bytes()
        with self.assertRaises(ValueError):ledger._write([{**row,'before':[0]*200000}]*10)
        self.assertEqual(ledger.path.read_bytes(),before)
    def test_journal_never_evicts_unresolved_at_capacity(self):
        ledger=Ledger(self.root/'ledger');row=self.row(ledger)
        ledger.records=[{**row,'id':str(i)} for i in range(256)];ledger._write(ledger.records)
        with self.assertRaises(ValueError):self.row(ledger)
        self.assertEqual(len(Ledger(self.root/'ledger').records),256)
    def test_transaction_cannot_complete_without_health(self):
        ledger=Ledger(self.root/'ledger');row=self.row(ledger);ledger.begin(row,{'gear':'P'})
        ledger.finish(row,readback=True,reboot=False)
        self.assertEqual(row['state'],'indeterminate');self.assertFalse(row['verification']['reboot'])
    def test_undo_restores_previous_not_factory_and_preserves_unrelated(self):
        model=Simulator();self.addCleanup(model.close)
        model.backup();p=model.prepare({'courtesy_seconds':30});model.commit(p['token'],True)
        old=model.application.last_transaction
        model.backup();p=model.prepare({'welcome_lighting':False});model.commit(p['token'],True)
        model.undo(old['id']);self.assertEqual(model.config['courtesy_seconds'],20);self.assertFalse(model.config['welcome_lighting'])
        with self.assertRaises(ValueError):model.undo(old['id'])
    def test_undo_detects_later_value_dependency_and_identity_conflicts(self):
        ledger=Ledger(self.root/'ledger');row=self.row(ledger);ledger.begin(row,{});ledger.finish(row,readback=True)
        base=dict(target='fixture',firmware='f1',dependencies={})
        self.assertTrue(ledger.eligible(row,{'x':1},**base))
        self.assertFalse(ledger.eligible(row,{'x':2},**base))
        self.assertFalse(ledger.eligible(row,{'x':1},**{**base,'firmware':'f2'}))
        self.assertFalse(ledger.eligible(row,{'x':1},**{**base,'dependencies':{'runtime':'new'}}))
    def test_cleanup_preserves_protected_active_and_unknown(self):
        files=SandboxFiles(self.root/'files');path=files.root/'syncscan-temp-test';path.write_bytes(b'fixture');digest=hashlib.sha256(b'fixture').hexdigest()
        for options in ({'active':True},{'unresolved':True},{'authorized':False}):
            with self.assertRaises(ValueError):files.cleanup(path.name,digest,**({'authorized':True}|options))
            self.assertTrue(path.exists())
        for name in ('../settings','settings','sub/syncscan-temp-file'):
            with self.assertRaises(ValueError):files.cleanup(name,digest,authorized=True)
        with self.assertRaises(OSError):files.cleanup(path.name,digest,authorized=True,interrupt=True)
        self.assertTrue(path.exists());row=files.ledger.records[-1];files.ledger.reconcile(row,{'name':path.name,'sha256':digest});files.ledger.acknowledge_reconciled(row);report=files.cleanup(path.name,digest,authorized=True);self.assertFalse(path.exists());self.assertIn('measured_recovered',report)
    def test_cleanup_symlink_and_parent_symlink_rejected(self):
        files=SandboxFiles(self.root/'files');protected=self.root/'protected';protected.write_bytes(b'private')
        link=files.root/'syncscan-temp-link';link.symlink_to(protected)
        with self.assertRaises(OSError):files.cleanup(link.name,hashlib.sha256(b'private').hexdigest(),authorized=True)
        self.assertEqual(protected.read_bytes(),b'private')
        (self.root/'alias').symlink_to(files.root)
        with self.assertRaises(ValueError):SandboxFiles(self.root/'alias')
    def test_log_growth_rotation_and_verbose_expiry(self):
        for count in (1,3):
            log=BoundedLog(self.root/str(count),1024,count)
            for tick in range(1000):log.append('x'*600,tick)
            files=list(log.root.glob('*.log'));self.assertLessEqual(len(files),count);self.assertTrue(all(p.stat().st_size<=1024 for p in files))
            self.assertFalse(log.append('verbose',0,verbose=True));log.verbose(0,2);self.assertTrue(log.append('verbose',1,verbose=True));self.assertFalse(log.append('verbose',2,verbose=True))
            with self.assertRaises(ValueError):log.verbose(0,301)
    def test_recovery_manifest_auth_identity_and_idempotency(self):
        d=FixtureDeployment(self.root/'deploy');first=d.install(b'v1',P,B,authorized=True,parked=True);second=d.install(b'v2',P,B,authorized=True,parked=True)
        manifest=d.manifest(second)
        with self.assertRaises(ValueError):d.restore(manifest,authorized=False,parked=True)
        bad=json.loads(json.dumps(manifest));bad['body']['target']='other'
        with self.assertRaises(ValueError):d.restore(bad,authorized=True,parked=True)
        result=d.restore(manifest,authorized=True,parked=True);self.assertEqual(result['state'],'restored')
        self.assertEqual(d.restore(manifest,authorized=True,parked=True)['state'],'already-restored')
        self.assertEqual(json.loads(d.active.read_text()),first['intended'])
    def test_failed_installation_and_interrupted_restoration(self):
        for fault in ('storage-exhaustion','interrupted-replacement','readback','reboot','startup','factory-interface','dependency','new-dtc','disconnect'):
            with self.subTest(fault=fault):
                d=FixtureDeployment(self.root/fault);d.install(b'good',P,B,authorized=True,parked=True)
                row=d.install(b'bad',P,B,authorized=True,parked=True,fault=fault);self.assertEqual(row['state'],'indeterminate')
                manifest=d.manifest(row);d.restore(manifest,authorized=True,parked=True,interrupt=True)
                self.assertEqual(d.restore(manifest,authorized=True,parked=True)['state'],'restored')
    def test_simulator_restart_recovers_interrupted_install_without_erasing_history(self):
        path=self.root/'restart.json';model=Simulator(path)
        model.set_scenario('parked');model.assurance.scenario('interrupted-replacement')
        model.assurance.execute('install');original=model.assurance.last_install['id'];model.close()
        reopened=Simulator(path);self.addCleanup(reopened.close)
        self.assertEqual(reopened.assurance.report()['installation']['id'],original)
        self.assertEqual(reopened.application.ledger.records[-1]['state'],'indeterminate')
        with self.assertRaisesRegex(ValueError,'Storage Manager'):reopened.application.reconcile()
        reopened.assurance.execute('restore')
        rows=reopened.application.ledger.records
        self.assertEqual(rows[-1]['operation'],'application-recovery');self.assertEqual(rows[-1]['related'],original)
        self.assertEqual(rows[-1]['state'],'completed');count=len(rows)
        reopened.assurance.execute('restore');self.assertEqual(len(rows),count)
        reopened.simulate_service('virtual-indicator-check',True)
    def test_restart_restores_interrupted_recovery_and_keeps_profile_binding(self):
        root=self.root/'restart-deploy';d=FixtureDeployment(root)
        row=d.install(b'fixture',P,B,authorized=True,parked=True,fault='interrupted-replacement')
        d.restore(d.manifest(row),authorized=True,parked=True,interrupt=True)
        reopened=FixtureDeployment(root)
        candidate=reopened.recovery_candidate();self.assertEqual(candidate['id'],row['id'])
        self.assertEqual(reopened.restore(reopened.manifest(candidate),authorized=True,parked=True)['state'],'restored')
        reopened.target='different-profile';self.assertIsNone(reopened.recovery_candidate())
    def test_restarted_cleanup_is_not_confused_with_a_previous_install(self):
        path=self.root/'cleanup-restart.json';model=Simulator(path);model.set_scenario('parked')
        model.assurance.execute('install');before=model.assurance.deployment.active.read_bytes()
        model.assurance.scenario('interrupted-cleanup')
        with self.assertRaises(OSError):model.assurance.execute('cleanup')
        model.close();reopened=Simulator(path);self.addCleanup(reopened.close)
        self.assertIsNone(reopened.assurance.last_install)
        reopened.assurance.execute('restore')
        self.assertEqual(reopened.assurance.deployment.active.read_bytes(),before)
        self.assertEqual(reopened.application.ledger.records[-1]['state'],'reconciled')
        self.assertTrue((reopened.assurance.files.root/'syncscan-temp-fixture').is_file())
    def test_recovery_blocks_intervening_installation(self):
        d=FixtureDeployment(self.root/'deploy');d.install(b'v1',P,B,authorized=True,parked=True)
        row=d.install(b'v2',P,B,authorized=True,parked=True);manifest=d.manifest(row)
        d.install(b'v3',P,B,authorized=True,parked=True)
        with self.assertRaises(ValueError):d.restore(manifest,authorized=True,parked=True)
    def test_audio_hardware_gain_source_headroom_and_park(self):
        self.app.audio_hardware(3);audio=self.app.snapshot()['audio'];f=audio['frequencies'];q=[1]*3
        self.app.audio_apply(f,[0]*3,q,0)
        self.assertEqual(self.app.ledger.records[-1]['state'],'completed')
        for gains,preamp,source in (([7,0,0],-7,4),([2,2,0],-2,4),([0]*3,0,1),([0]*2,0,4)):
            with self.assertRaises(ValueError):self.app.audio_apply(f,gains,q,preamp,source)
        with self.assertRaises(ValueError):self.app.audio_apply(f,[.001,0,0],q,-1)
        self.app.scenario(1)
        with self.assertRaises(ValueError):self.app.audio_apply(f,[0]*3,q,0)
    def test_audio_indeterminate_readback_uses_audio_controls(self):
        self.app.audio_hardware(5);audio=self.app.snapshot()['audio'];self.app.audio_apply(audio['frequencies'],[0]*5,[1]*5,0)
        row=self.app.last_transaction
        # Simulate an interrupted health observation after dispatch.
        row['state']='indeterminate';self.app.ledger._write(self.app.ledger.records)
        self.app.reconcile();self.assertEqual(row['state'],'reconciled');self.assertIn('packed_controls',row['verification']['reconciled_values'])
    def test_warning_dismissal_in_drive_never_changes_diagnostics(self):
        self.app.scenario(1);before=self.app.snapshot();self.assertTrue(self.app.warning(1))
        self.assertFalse(self.app.warning(1));self.app.dismiss_warning(1);after=self.app.snapshot()
        self.assertTrue(after['warnings'][0]['dismissed']);self.assertEqual(before['dtcs'],after['dtcs']);self.assertEqual(before['config_values'],after['config_values'])
    def test_rescue_payload_has_no_physical_restoration_or_arbitrary_commands(self):
        import uuid
        files,manifest=rescue_payload(str(uuid.uuid4()));self.assertFalse(manifest['physical_restore_enabled'])
        script=files['SyncMyMod/autoinstall.sh'].decode();self.assertNotIn('rm ',script);self.assertNotIn('eval',script);self.assertNotIn('reboot',script)
        self.assertIn('restoration unavailable',script)

    def test_shallow_metadata_inventory_has_entry_and_recursion_bounds(self):
        folder=self.root/'inventory';folder.mkdir()
        (folder/'file').write_bytes(b'abc');(folder/'child').mkdir();(folder/'child/private').write_bytes(b'not-read')
        (folder/'alias').symlink_to(folder/'child')
        inventory=inventory_owned_directory(folder,2)
        self.assertLessEqual(len(inventory['entries']),2);self.assertFalse(inventory['complete'])
        complete=inventory_owned_directory(folder)
        self.assertTrue(complete['complete']);self.assertEqual(complete['apparent_bytes'],3)
        self.assertIsNone(complete['measured_recoverable_bytes'])
    def test_initialization_snapshot_cannot_bypass_motion_or_journal(self):
        self.app.scenario(1)
        with self.assertRaises(ValueError):self.app.restore(self.app.config(),2,False)
    def test_intervening_scoped_change_blocks_old_undo_even_if_value_returns(self):
        model=Simulator();self.addCleanup(model.close)
        model.backup();p=model.prepare({'courtesy_seconds':30});model.commit(p['token'],True);original=model.application.last_transaction
        for value in (40,30):
            model.backup();p=model.prepare({'courtesy_seconds':value});model.commit(p['token'],True)
        with self.assertRaises(ValueError):model.undo(original['id'])

    def test_audio_previous_state_undo_and_preset_persistence(self):
        model=Simulator(self.root/'sim.json');self.addCleanup(model.close)
        model.application.audio_hardware(3);audio=model.application.snapshot()['audio']
        model.application.audio_apply(audio['frequencies'],[2,0,0],audio['q'],-2);first=model.application.last_transaction
        model.save_audio_preset('Custom');model.undo(first['id'])
        self.assertEqual(model.application.snapshot()['audio']['gains'],[0,0,0])
        model.apply_audio_preset('Custom');self.assertEqual(model.application.snapshot()['audio']['gains'],[2,0,0])
        model.set_scenario('driving')
        with self.assertRaises(ValueError):model.apply_audio_preset('Custom')
        reopened=Simulator(self.root/'sim.json');self.addCleanup(reopened.close)
        self.assertIn('Custom',reopened.audio_presets)
        with self.assertRaises(ValueError):reopened.apply_audio_preset('Custom')
    def test_interrupted_cleanup_can_reconcile_without_deleting(self):
        rig=AssuranceSimulation(self.app);self.addCleanup(rig.close);rig.scenario('interrupted-cleanup')
        with self.assertRaises(OSError):rig.execute('cleanup')
        self.assertTrue((rig.files.root/'syncscan-temp-fixture').exists())
        rig.execute('restore');self.assertEqual(self.app.ledger.records[-1]['state'],'reconciled')
        self.assertTrue((rig.files.root/'syncscan-temp-fixture').exists())

    def test_replay_cannot_discard_durable_history_or_unresolved_operations(self):
        model=Simulator();self.addCleanup(model.close)
        model.backup();p=model.prepare({'welcome_lighting':False});model.commit(p['token'],True)
        row=model.application.last_transaction
        model.replay({'schema_version':1,'kind':'sanitized-simulation-events','events':[{'event':'step','count':1}]})
        self.assertEqual(model.application.ledger.records[0]['id'],row['id'])
        model.set_scenario('interrupted-write');model.backup();p=model.prepare({'welcome_lighting':True});model.commit(p['token'],True)
        with self.assertRaises(ValueError):model.replay({'schema_version':1,'kind':'sanitized-simulation-events','events':[]})
        with self.assertRaises(ValueError):model.reset_recording()
    def test_unhealthy_pointer_cannot_become_a_rollback_baseline(self):
        d=FixtureDeployment(self.root/'deploy');d.install(b'good',P,B,authorized=True,parked=True)
        row=d.install(b'bad',P,B,authorized=True,parked=True,fault='startup')
        d.ledger.reconcile(row,row['intended']);d.ledger.acknowledge_reconciled(row)
        with self.assertRaises(ValueError):d.install(b'next',P,B,authorized=True,parked=True)
