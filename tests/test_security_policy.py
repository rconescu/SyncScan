"""Direct backend security-policy regressions; no UI or physical executor."""
import copy
from pathlib import Path
import sys
import tempfile
import unittest

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'tools'))
from syncscan.assurance import Ledger, Policies


PROTECTED=('immobilizer-bypass','unauthorized-key-enrollment','authentication-bypass',
           'anti-theft-defeat','odometer-manipulation','critical-safety-defeat',
           'emissions-defeat','protected-security','authorized-key-programming')


class BackendSecurityTests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory();self.addCleanup(self.tmp.cleanup)
        self.root=Path(self.tmp.name).resolve();self.ledger=Ledger(self.root)

    def row(self,ledger=None,**overrides):
        values={'target':'fixture','module':'module','firmware':'f1',
                'operation':'fixture-multimodule','before':{'x':0},'intended':{'x':1}}
        values.update(overrides)
        return (ledger or self.ledger).create(**values)

    def test_native_registry_rejects_unknown_protected_and_c_string_aliases(self):
        policy=Policies()
        for operation in (*PROTECTED,'unknown','imported-executor','configuration\0immobilizer-bypass',
                          'CONFIGURATION','configuration ','configuration;anything',None,[],True,'é'):
            with self.subTest(operation=operation):
                self.assertFalse(policy.operation(operation))
                with self.assertRaises(ValueError):self.row(operation=operation)
        self.assertEqual(self.ledger.records,[])

    def test_truthy_values_cannot_enable_simulated_or_physical_dispatch(self):
        for simulated in (False,0,1,'true','false',[],None):
            with self.subTest(simulated=simulated),self.assertRaises(ValueError):self.row(simulated=simulated)
        self.assertEqual(self.ledger.records,[])

    def test_registered_fixture_operations_remain_usable(self):
        operations=('configuration','audio-adjustment','synthetic-service',
                    'storage-cleanup','application-installation','fixture-multimodule')
        for operation in operations:
            ledger=Ledger(self.root/operation)
            data={'welcome_lighting':True} if operation=='configuration' else {'x':0}
            row=self.row(ledger,operation=operation,before=data,intended=data)
            ledger.begin(row,{'fixture':True});ledger.finish(row,readback=True)
            self.assertEqual(row['state'],'completed')
            self.assertEqual(Ledger(self.root/operation).records[0]['state'],'completed')

    def test_protected_fields_cannot_hide_behind_configuration_operation(self):
        for field in (*PROTECTED,'unknown-field','welcome_lighting\0protected-security'):
            with self.subTest(field=field),self.assertRaises(ValueError):
                self.row(operation='configuration',before={field:0},intended={field:1})
        with self.assertRaises(ValueError):
            self.row(operation='configuration',before={'welcome_lighting':True},intended={'welcome_lighting':False,'unknown':True})
        self.assertEqual(self.ledger.records,[])

    def test_direct_prepare_and_begin_reject_relabeled_records(self):
        row=self.row();disk=self.ledger.path.read_bytes()
        for operation in (*PROTECTED,'unknown','application-installation'):
            row['operation']=operation
            with self.subTest(operation=operation),self.assertRaises(ValueError):self.ledger.begin(row,{'gear':'P'})
            self.assertEqual(self.ledger.path.read_bytes(),disk)

    def test_detached_record_cannot_claim_durable_dispatch(self):
        row=self.row();other=copy.deepcopy(row);disk=self.ledger.path.read_bytes()
        with self.assertRaises(ValueError):self.ledger.begin(other,{})
        with self.assertRaises(ValueError):self.ledger.move(other,'validated')
        self.assertEqual(self.ledger.path.read_bytes(),disk)

    def test_readback_undo_and_recovery_reject_unknown_historical_record(self):
        row=self.row();self.ledger.begin(row,{});self.ledger.finish(row,readback=True)
        # A locally signed envelope is an integrity receipt, not authority to
        # register an operation. Historical evidence can remain visible.
        row['operation']='protected-security';self.ledger._write(self.ledger.records)
        reopened=Ledger(self.root);unknown=reopened.records[0];disk=reopened.path.read_bytes()
        with self.assertRaises(ValueError):reopened.finish(unknown,readback=True)
        with self.assertRaises(ValueError):reopened.reconcile(unknown,{'x':1})
        with self.assertRaises(ValueError):reopened.move(unknown,'recovering',durable=True,authorized=True,storage=True,motion=True)
        self.assertFalse(reopened.eligible(unknown,{'x':1},target='fixture',firmware='f1',dependencies={}))
        with self.assertRaises(ValueError):self.row(reopened,operation='application-recovery',related=unknown['id'])
        self.assertEqual(reopened.path.read_bytes(),disk)

    def test_reconciliation_acknowledgement_rechecks_operation(self):
        row=self.row();self.ledger.begin(row,{});self.ledger.finish(row,readback=False)
        self.ledger.reconcile(row,{'x':1});row['operation']='immobilizer-bypass'
        with self.assertRaises(ValueError):self.ledger.acknowledge_reconciled(row)

    def test_recovery_and_undo_need_known_matching_original(self):
        original=self.row();self.ledger.begin(original,{});self.ledger.finish(original,readback=True)
        for operation in ('application-recovery','scoped-undo'):
            for kwargs in ({},{'related':'unknown'},{'related':original['id'],'target':'different'},
                           {'related':original['id'],'module':'different'},{'related':original['id'],'firmware':'different'}):
                with self.subTest(operation=operation,kwargs=kwargs),self.assertRaises(ValueError):
                    self.row(operation=operation,**kwargs)
            row=self.row(operation=operation,related=original['id'])
            self.ledger.begin(row,{});self.ledger.finish(row,readback=True)
            self.assertEqual(row['state'],'completed')

    def test_undo_preview_copy_remains_read_only_and_eligible(self):
        row=self.row();self.ledger.begin(row,{});self.ledger.finish(row,readback=True)
        preview=copy.deepcopy(row)
        self.assertTrue(self.ledger.eligible(preview,{'x':1},target='fixture',firmware='f1',dependencies={}))
        preview['operation']='audio-adjustment'
        self.assertFalse(self.ledger.eligible(preview,{'x':1},target='fixture',firmware='f1',dependencies={}))

    def test_changed_configuration_fields_are_rejected_before_dispatch(self):
        row=self.row(operation='configuration',before={'welcome_lighting':True},intended={'welcome_lighting':False})
        row['intended']={'immobilizer-bypass':True}
        with self.assertRaises(ValueError):self.ledger.begin(row,{})

    def test_failed_creation_does_not_leave_unsigned_memory_authority(self):
        self.ledger._write=lambda _: (_ for _ in ()).throw(OSError('injected full storage'))
        with self.assertRaises(OSError):self.row()
        self.assertEqual(self.ledger.records,[])


if __name__=='__main__':unittest.main()
