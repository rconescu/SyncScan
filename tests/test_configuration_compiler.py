"""Authored synthetic plans; no real Ford configuration blocks or transports."""
import copy
import json
from pathlib import Path
import sys
import unittest
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'tools'))
from syncscan.configuration_compiler import ConfigurationCompiler,ServiceFramework,additive_checksum
from syncscan.knowledge import KnowledgeBase,validate_definition,digest

PROFILE={'manufacturer':'Synthetic','model':'Fixture','platform':'virtual-network-v1','year':2026,'hardware':'fixture-hw1','firmware':'fixture-fw1','equipment':['virtual-modules'],'modules':{'BCM':{'hardware':'bcm1','firmware':'v1'},'APIM':{'hardware':'apim1','firmware':'v1'}}}
SNAPSHOT={'BCM:726-01-01':'AAFE','APIM:7D0-01-01':'55CF'}

class FixtureKnowledge:
    def __init__(self,rows):self.rows=rows;self.conflicted_ids=set()
    def definitions(self):return copy.deepcopy(self.rows)

class CompilerTests(unittest.TestCase):
    def setUp(self):
        self.definition=KnowledgeBase(include_fixtures=True).definitions()[-1]
        self.compiler=ConfigurationCompiler(FixtureKnowledge([self.definition]))
        self.choice={self.definition['id']:{'0':True,'1':True}}
    def plan(self):return self.compiler.compile_plan(self.choice,SNAPSHOT,PROFILE,simulated=True)
    def test_boolean_multimodule_shared_masks_order_and_readback(self):
        p=self.plan();self.assertEqual([x['after'] for x in p['changes']],['AAFD','55EF']);self.assertEqual(p['feature_order'],['fixture.multi-module']);self.assertFalse(p['executable']);self.assertTrue(p['transaction_required'])
        snap={c['module']+':'+c['address']:c['after'] for c in p['changes']}
        self.assertTrue(self.compiler.verify_readback(p,snap,PROFILE)['verified'])
        snap['BCM:726-01-01']='AAFC';r=self.compiler.verify_readback(p,snap,PROFILE)
        self.assertFalse(r['verified']);self.assertTrue(r['recovery_required']);self.assertFalse(r['automatic_retry'])
    def test_enum_and_numeric_compilation_preserve_unrelated_bits(self):
        d=copy.deepcopy(self.definition);f=d['fields'][0];f['type']='enum';f['values']=[{'id':'quiet','value':'0002'},{'id':'normal','value':'0001'}]
        d['fields'][1].update(type='numeric',minimum=0,maximum=3)
        c=ConfigurationCompiler(FixtureKnowledge([d]));p=c.compile_plan({d['id']:{'0':'quiet','1':1}},SNAPSHOT,PROFILE,simulated=True)
        # BCM already quiet is unchanged; APIM 0x30 becomes 0x10, upper/lower bits remain.
        self.assertEqual([r['after'] for r in p['changes']],['55DF'])
        for x in (True,4,-1,'1'):
            with self.subTest(x=x),self.assertRaises(ValueError):c.compile_plan({d['id']:{'0':'quiet','1':x}},SNAPSHOT,PROFILE,simulated=True)
    def test_checksum_profile_validates_original_and_regenerates_derived_byte(self):
        d=copy.deepcopy(self.definition);d['fields']=d['fields'][1:];d['ordering']=[0];d['modules']=['APIM']
        d['fields'][0].update(mask='3000',checksum='ford-apim-additive-8bit',values=[{'id':'enabled','value':'2000'},{'id':'disabled','value':'0000'}])
        raw=bytes([0x55]);original='55'+f'{additive_checksum("7D0-01-01",raw):02X}'
        c=ConfigurationCompiler(FixtureKnowledge([d]));p=c.compile_plan({d['id']:{'0':True}},{'APIM:7D0-01-01':original},PROFILE,simulated=True)
        change=p['changes'][0];self.assertEqual(change['after'],'65'+f'{additive_checksum("7D0-01-01",bytes([0x65])):02X}')
        with self.assertRaises(ValueError):c.compile_plan({d['id']:{'0':True}},{'APIM:7D0-01-01':'5500'},PROFILE,simulated=True)
        d['fields'][0]['mask']='0030';d['fields'][0]['values'][0]['value']='0020';c=ConfigurationCompiler(FixtureKnowledge([d]))
        with self.assertRaises(ValueError):c.compile_plan({d['id']:{'0':True}},{'APIM:7D0-01-01':original},PROFILE,simulated=True)
    def test_dependencies_topological_order_cycles_conflicts_and_overlap(self):
        a=copy.deepcopy(self.definition);a['id']='fixture.a';a['fields']=a['fields'][:1];a['ordering']=[0];a['modules']=['BCM']
        b=copy.deepcopy(self.definition);b['id']='fixture.b';b['fields']=b['fields'][1:];b['ordering']=[0];b['modules']=['APIM'];b['dependencies']=['fixture.a']
        c=ConfigurationCompiler(FixtureKnowledge([a,b]));choices={'fixture.b':{'0':True},'fixture.a':{'0':True}}
        self.assertEqual(c.compile_plan(choices,SNAPSHOT,PROFILE,simulated=True)['feature_order'],['fixture.a','fixture.b'])
        for mode in ('missing','disabled','cycle','conflict','overlap'):
            aa=copy.deepcopy(a);bb=copy.deepcopy(b);cc=copy.deepcopy(choices)
            if mode=='missing':del cc['fixture.a']
            elif mode=='disabled':cc['fixture.a']['0']=False
            elif mode=='cycle':aa['dependencies']=['fixture.b']
            elif mode=='conflict':aa['conflicts']=['fixture.b']
            else:bb['fields']=copy.deepcopy(aa['fields']);bb['modules']=['BCM']
            with self.subTest(mode=mode),self.assertRaises(ValueError):ConfigurationCompiler(FixtureKnowledge([aa,bb])).compile_plan(cc,SNAPSHOT,PROFILE,simulated=True)
    def test_scoped_undo_preserves_new_unrelated_changes_and_is_idempotent(self):
        p=self.plan();now={'BCM:726-01-01':'BBFD','APIM:7D0-01-01':'66EF'}
        undo=self.compiler.scoped_undo(p,now,PROFILE)
        self.assertEqual([x['after'] for x in undo['changes']],['BBFE','66CF']);self.assertEqual(undo['recovery_of'],p['plan_id']);self.assertFalse(undo['executable'])
        restored={x['module']+':'+x['address']:x['after'] for x in undo['changes']}
        self.assertEqual(self.compiler.scoped_undo(p,restored,PROFILE)['status'],'already-restored')
        for current in ({'BCM:726-01-01':'BBFF','APIM:7D0-01-01':'66EF'},dict(now,**{'APIM:7D0-01-01':'66CF'})):
            with self.assertRaises(ValueError):self.compiler.scoped_undo(p,current,PROFILE)
    def test_identity_change_readback_faults_and_integrity_fail_closed(self):
        p=self.plan();snap={x['module']+':'+x['address']:x['after'] for x in p['changes']}
        replaced=copy.deepcopy(PROFILE);replaced['modules']['APIM']['firmware']='new'
        with self.assertRaises(ValueError):self.compiler.scoped_undo(p,snap,replaced)
        with self.assertRaises(ValueError):self.compiler.verify_readback(p,snap,replaced)
        self.assertFalse(self.compiler.verify_readback(p,snap,PROFILE,current_faults=['U0100'])['verified'])
        self.assertTrue(self.compiler.verify_readback(p,snap,PROFILE,prior_faults=['U0100'],current_faults=['U0100'])['verified'])
        identified=copy.deepcopy(PROFILE);identified['modules']['APIM']['identity_sha256']='1'*64
        observed=self.compiler.compile_plan(self.choice,SNAPSHOT,identified,simulated=True)
        replacement=copy.deepcopy(identified);replacement['modules']['APIM']['identity_sha256']='2'*64
        with self.assertRaises(ValueError):self.compiler.scoped_undo(observed,snap,replacement)
        p['changes'][0]['after']='0000'
        with self.assertRaises(ValueError):self.compiler.scoped_undo(p,snap,PROFILE)
    def test_direct_calls_imported_security_labels_and_real_applicability_cannot_execute(self):
        for flag in (False,1,'true',None):
            with self.assertRaises(ValueError):self.compiler.compile_plan(self.choice,SNAPSHOT,PROFILE,simulated=flag)
        for classification in ('read-only','unknown','immobilizer-bypass','authentication-bypass','protected-security','authorized-key-programming','critical-safety-defeat','emissions-defeat','odometer-manipulation'):
            d=copy.deepcopy(self.definition);d['security']['classification']=classification
            with self.subTest(classification=classification),self.assertRaises(ValueError):ConfigurationCompiler(FixtureKnowledge([d])).compile_plan(self.choice,SNAPSHOT,PROFILE,simulated=True)
        d=copy.deepcopy(self.definition);d['applicability']['manufacturers']=['Ford'];ctx=dict(PROFILE,manufacturer='Ford')
        with self.assertRaises(ValueError):ConfigurationCompiler(FixtureKnowledge([d])).compile_plan(self.choice,SNAPSHOT,ctx,simulated=True)
        d=copy.deepcopy(self.definition);d['security']['operation']='arbitrary-imported-operation'
        with self.assertRaises(ValueError):ConfigurationCompiler(FixtureKnowledge([d])).compile_plan(self.choice,SNAPSHOT,PROFILE,simulated=True)
        for key in ('modules','hardware','firmware'):
            ctx=copy.deepcopy(PROFILE);ctx.pop(key)
            with self.assertRaises(ValueError):self.compiler.compile_plan(self.choice,SNAPSHOT,ctx,simulated=True)
    def test_documented_prerequisites_resets_and_functional_verification_are_not_ignored(self):
        d=copy.deepcopy(self.definition);d['fields'][0]['prerequisites']=['fixture-voltage-qualified'];d['fields'][0]['postconditions']=['fixture-display-health']
        c=ConfigurationCompiler(FixtureKnowledge([d]))
        with self.assertRaises(ValueError):c.compile_plan(self.choice,SNAPSHOT,PROFILE,simulated=True)
        p=c.compile_plan(self.choice,SNAPSHOT,PROFILE,simulated=True,verified_prerequisites=['fixture-voltage-qualified'])
        readback={r['module']+':'+r['address']:r['after'] for r in p['changes']}
        self.assertFalse(c.verify_readback(p,readback,PROFILE)['verified'])
        self.assertTrue(c.verify_readback(p,readback,PROFILE,verified_postconditions=['fixture-display-health'])['verified'])
        d['fields'][0]['reset']='undocumented-reset'
        with self.assertRaises(ValueError):ConfigurationCompiler(FixtureKnowledge([d])).compile_plan(self.choice,SNAPSHOT,PROFILE,simulated=True,verified_prerequisites=['fixture-voltage-qualified'])
    def test_rehashed_plan_cannot_override_definition_scope_or_source_identity(self):
        p=self.plan();p['changes'][0]['mask']='FFFF'
        p['plan_id']=digest({k:v for k,v in p.items() if k!='plan_id'})
        with self.assertRaises(ValueError):self.compiler.scoped_undo(p,SNAPSHOT,PROFILE)
        p=self.plan();p['selected_definitions']['fixture.multi-module']='0'*64
        p['plan_id']=digest({k:v for k,v in p.items() if k!='plan_id'})
        with self.assertRaises(ValueError):self.compiler.verify_readback(p,SNAPSHOT,PROFILE)
    def test_signed_numeric_field_is_encoded_without_touching_other_bits(self):
        d=copy.deepcopy(self.definition);d['fields'][0].update(type='numeric',minimum=-2,maximum=1,values=[{'id':'zero','value':'0000'}])
        c=ConfigurationCompiler(FixtureKnowledge([d]));p=c.compile_plan({d['id']:{'0':-1,'1':True}},SNAPSHOT,PROFILE,simulated=True)
        self.assertEqual(p['changes'][0]['after'],'AAFF')
    def test_explicit_selections_unknown_checksums_and_noncontiguous_numeric_masks_rejected(self):
        with self.assertRaises(ValueError):self.compiler.compile_plan({'fixture.multi-module':{'0':True}},SNAPSHOT,PROFILE,simulated=True)
        d=copy.deepcopy(self.definition);d['fields'][0].update(type='numeric',minimum=0,maximum=3,mask='0005',values=[{'id':'zero','value':'0000'}])
        with self.assertRaises(ValueError):ConfigurationCompiler(FixtureKnowledge([d])).compile_plan(self.choice,SNAPSHOT,PROFILE,simulated=True)

class ServiceTests(unittest.TestCase):
    def setUp(self):
        self.framework=ServiceFramework();self.conditions={'park':True,'stationary':True,'fresh':True,'voltage':13.8}
        self.procedure={'id':'fixture.indicator','applicability':PROFILE,'prerequisites':{'voltage':13.8},'security':{'classification':'service','operation':'synthetic-service'},'recovery':'fixture-readback-reconciliation','steps':[{'id':'observe','kind':'observe','operation':'fixture-indicator-observation','expected':{'indicator':False},'timeout_ticks':5},{'id':'action','kind':'synthetic-action','operation':'fixture-indicator-action','expected':{'accepted':True},'timeout_ticks':5},{'id':'verify','kind':'verify','operation':'fixture-indicator-verification','expected':{'indicator':False,'health':'ok'},'timeout_ticks':5}]}
    def plan(self):return self.framework.plan(self.procedure,PROFILE,self.conditions,simulated=True)
    def receipts(self):return [{'step':s['id'],'started_tick':i,'finished_tick':i+1,'response':s['expected'],'conditions':self.conditions} for i,s in enumerate(self.procedure['steps'])]
    def test_explicit_service_contract_and_response_verification(self):
        p=self.plan();self.assertFalse(p['executable']);self.assertTrue(self.framework.verify_receipts(p,self.receipts())['verified'])
        for mode in ('timeout','mismatch','gear-change','missing','duplicate'):
            r=copy.deepcopy(self.receipts())
            if mode=='timeout':r[1]['finished_tick']=20
            elif mode=='mismatch':r[1]['response']={'accepted':False}
            elif mode=='gear-change':r[1]['conditions']['park']=False
            elif mode=='missing':r.pop()
            else:r[1]['step']='observe'
            with self.subTest(mode=mode):
                out=self.framework.verify_receipts(p,r);self.assertFalse(out['verified']);self.assertFalse(out['automatic_retry']);self.assertTrue(out['recovery_required'])
    def test_forged_service_plan_and_untyped_response_cannot_verify(self):
        p=self.plan();p['procedure']['steps'][1]['operation']='security-access'
        p['plan_id']=digest({k:v for k,v in p.items() if k!='plan_id'})
        with self.assertRaises(ValueError):self.framework.verify_receipts(p,self.receipts())
        p=self.plan();r=self.receipts();r[1]['response']={'accepted':1}
        self.assertFalse(self.framework.verify_receipts(p,r)['verified'])
    def test_prerequisites_registry_and_physical_dispatch_fail_closed(self):
        for k in ('park','fresh','stationary'):
            with self.assertRaises(ValueError):self.framework.plan(self.procedure,PROFILE,dict(self.conditions,**{k:False}),simulated=True)
        for flag in (False,1,'true'):
            with self.assertRaises(ValueError):self.framework.plan(self.procedure,PROFILE,self.conditions,simulated=flag)
        for operation in ('ecu-reset','security-access','clear-dtc','arbitrary-command'):
            p=copy.deepcopy(self.procedure);p['steps'][1]['operation']=operation
            with self.subTest(operation=operation),self.assertRaises(ValueError):self.framework.plan(p,PROFILE,self.conditions,simulated=True)

if __name__=='__main__':unittest.main()
