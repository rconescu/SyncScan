import copy
import csv
import hashlib
import io
import json
from pathlib import Path
import sqlite3
import sys
import tempfile
import unittest
import zipfile
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'tools'))
from syncscan.knowledge import (KnowledgeBase,SharedKnowledgePolicy,validate_definition,semantic_key,normalize_apim_decoder,
    detect_conflicts,profile_match,pattern_facts,import_snapshot,compare_snapshots,xlsx_rows,bounded_file,verify_database,plan_database_transition,normalize_obdb)

PROFILE={'manufacturer':'Synthetic','model':'Fixture','platform':'virtual-network-v1','year':2026,
         'hardware':'fixture-hw1','firmware':'fixture-fw1','equipment':['virtual-modules']}

class KnowledgeTests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory();self.addCleanup(self.tmp.cleanup);self.root=Path(self.tmp.name).resolve()
        self.kb=KnowledgeBase();self.fixture=KnowledgeBase(include_fixtures=True).definitions()[-1]
    def file(self,content,name='input.json'):
        p=self.root/name;p.write_bytes(content.encode() if isinstance(content,str) else content);return p
    def test_registry_and_licensed_research_counts(self):
        stats=self.kb.statistics();self.assertEqual(stats['unique_normalized_definitions'],307)
        self.assertEqual(stats['hardware_qualified'],0);self.assertEqual(stats['production_qualified'],0)
        self.assertEqual(stats['simulator_validated'],0);self.assertEqual(stats['conflicted'],0)
        self.assertEqual(stats['source_count'],23)
        for d in self.kb.definitions():self.assertFalse(d['validation']['hardware_qualified'])
        self.assertEqual(len(self.kb.report(module='BDYCM')['definitions']),65)
    def test_manufacturer_service_availability_never_infers_executable_routines(self):
        services=[d for d in self.kb.definitions() if d['kind']=='service']
        self.assertEqual(len(services),3);self.assertEqual(self.kb.statistics()['normalized_services'],3)
        for d in services:
            self.assertFalse(d['service']['execution_available']);self.assertFalse(d['service']['reversible'])
            self.assertTrue(d['service']['prerequisites']);self.assertTrue(d['service']['verification'])
            self.assertEqual(d['fields'],[]);self.assertEqual(d['rights']['redistribution'],'references-only')
            self.assertFalse(self.kb.deployment_eligible(d,PROFILE))
    def test_useful_additional_pid_categories_are_read_metadata_not_safety_authority(self):
        by_id={d['id']:d for d in self.kb.definitions()}
        for identity in ('obdb.f150_lpfp_act','obdb.explorer_transfer_case_fluid_t','obdb.mkz_veh_bat_current','obdb.navigator_trans_fluid_fluid','obdb.focus_car_t','obdb.focus_driver_door_open'):
            d=by_id[identity];self.assertEqual(d['read']['service'],'22');self.assertFalse(d['validation']['hardware_qualified'])
            self.assertIn('Not an authority for operating-state safety', ' '.join(d['notes']))
    def test_definitions_copied_and_unknown_hardware_not_compatible(self):
        d=self.kb.definitions()[0];d['title']='Changed';self.assertNotEqual(self.kb.definitions()[0]['title'],'Changed')
        self.assertFalse(profile_match(d,{'manufacturer':'Ford','model':'F-150','year':2016},strict=True)['matches'])
        self.assertTrue(profile_match(self.fixture,PROFILE,strict=True)['matches'])
        for key in ('hardware','firmware','platform','year'):
            p=PROFILE.copy();p.pop(key);self.assertFalse(profile_match(self.fixture,p,strict=True)['matches'])
        self.assertFalse(profile_match(self.fixture,{**PROFILE,'equipment':[]},strict=True)['matches'])
    def test_mask_and_overlap_validation(self):
        for field,value in [('mask','0000'),('mask','FFFFF'),('width_bytes',0),('values',[{'id':'x','value':'FF00'}])]:
            d=copy.deepcopy(self.fixture);d['fields'][0][field]=value
            with self.subTest(field=field),self.assertRaises(ValueError):validate_definition(d)
        d=copy.deepcopy(self.fixture);d['fields'].append(copy.deepcopy(d['fields'][0]));d['ordering']=[0,1,2]
        with self.assertRaises(ValueError):validate_definition(d)
    def test_source_schema_and_promotion_rejected(self):
        for state in ('hardware validated','production qualified'):
            d=copy.deepcopy(self.fixture);d['validation']['state']=state
            with self.assertRaises(ValueError):validate_definition(d,external=True)
        for key in ('hardware_qualified','production_qualified'):
            d=copy.deepcopy(self.fixture);d['validation'][key]=True
            with self.assertRaises(ValueError):validate_definition(d,external=True)
        d=copy.deepcopy(self.fixture);d['executor']='dangerous'
        with self.assertRaises(ValueError):validate_definition(d)
    def test_security_cannot_be_promoted_by_definition(self):
        policy=SharedKnowledgePolicy()
        for classification in ('unknown','immobilizer-bypass','unauthorized-key-enrollment','authentication-bypass','anti-theft-defeat','odometer-manipulation','critical-safety-defeat','emissions-defeat','protected-security','authorized-key-programming'):
            self.assertFalse(policy.permitted(classification,mutation=True,qualified=True))
            d=copy.deepcopy(self.fixture);d['security']['classification']=classification
            with self.subTest(classification=classification),self.assertRaises(ValueError):self.kb.plan_combination(d,{},PROFILE,simulated=True)
    def test_shared_masked_combination_preserves_unrelated_bits(self):
        snapshot={'BCM:726-01-01':'AAFE','APIM:7D0-01-01':'55CF'}
        plan=self.kb.plan_combination(self.fixture,snapshot,PROFILE,simulated=True)
        self.assertEqual([c['after'] for c in plan['changes']],['AAFD','55EF'])
        self.assertEqual(snapshot['BCM:726-01-01'],'AAFE');self.assertFalse(plan['executable'])
        with self.assertRaises(ValueError):self.kb.plan_combination(self.fixture,snapshot,PROFILE,simulated=False)
        policy=SharedKnowledgePolicy()
        for args in ((256,1,1,8),(1,0,0,8),(1,1,2,8),(-1,1,1,8)):
            with self.assertRaises(ValueError):policy.masked(*args)
    def test_dependency_recovery_and_firmware_block_plans(self):
        for key,value in [('dependencies',['missing-feature']),('conflicts',['other-feature'])]:
            d=copy.deepcopy(self.fixture);d[key]=value
            with self.assertRaises(ValueError):self.kb.plan_combination(d,{},PROFILE,simulated=True)
        d=copy.deepcopy(self.fixture);d['recovery']['qualified']=False
        with self.assertRaises(ValueError):self.kb.plan_combination(d,{},PROFILE,simulated=True)
        with self.assertRaises(ValueError):self.kb.plan_combination(self.fixture,{},dict(PROFILE,firmware='replaced'),simulated=True)
    def test_semantic_dedup_and_conflicts(self):
        other=copy.deepcopy(self.fixture);other['id']='fixture.other';other['title']='Other title'
        self.assertEqual(semantic_key(other),semantic_key(self.fixture))
        other['fields'][0]['values'][0]['value']='0002'
        conflicts=detect_conflicts([self.fixture,other]);self.assertEqual(len(conflicts),1)
        other['applicability']['hardware']=['unrelated'];self.assertEqual(detect_conflicts([self.fixture,other]),[])
        other['applicability']=copy.deepcopy(self.fixture['applicability']);other['fields']=[];other['ordering']=[];other['conflicts']=[self.fixture['id']]
        self.assertEqual(detect_conflicts([self.fixture,other])[0]['reason'],'declared incompatible combination')
    def test_json_ingestion_never_commits_or_promotes(self):
        raw=json.dumps({'definitions':[self.fixture]});p=self.file(raw)
        with self.assertRaises(ValueError):self.kb.ingest(p,'json','syncscan-authored')
        result=self.kb.ingest(p,'json','syncscan-authored',authorized=True)
        self.assertFalse(result['committed']);self.assertFalse(result['production_promotion'])
        self.assertEqual(result['definitions'][0]['validation']['state'],'normalized')
        self.assertEqual(result['definitions'][0]['rights']['redistribution'],'owner-local-only')
        self.assertTrue(result['source_changed']);self.assertEqual(result['source_sha256'],hashlib.sha256(raw.encode()).hexdigest())
        d=copy.deepcopy(self.fixture);d['validation']['state']='production qualified'
        with self.assertRaises(ValueError):self.kb.ingest(self.file(json.dumps({'definitions':[d]})),'json','syncscan-authored',authorized=True)
    def test_json_duplicate_keys_and_ids_rejected(self):
        for raw in ('{"definitions":[],"definitions":[]}',json.dumps({'definitions':[self.fixture,self.fixture]})):
            with self.assertRaises(ValueError):self.kb.ingest(self.file(raw),'json','syncscan-authored',authorized=True)
    def test_csv_adapter_and_formula_rejection(self):
        output=io.StringIO();w=csv.DictWriter(output,fieldnames=['id','title','module','address','width_bytes','mask','values']);w.writeheader();w.writerow({'id':'candidate.feature','title':'Candidate','module':'BDYCM','address':'726-1-1','width_bytes':'2','mask':'0003','values':'[{"id":"on","value":"0001"}]'})
        p=self.file(output.getvalue(),'data.csv');result=self.kb.ingest(p,'google-sheets-csv','f150-sheet',authorized=True)
        self.assertEqual(result['definitions'][0]['fields'][0]['address'],'726-01-01')
        self.assertEqual(result['definitions'][0]['modules'],['BCM'])
        for formula in ('=EXEC()','@IMPORT','+cmd','-exec'):
            p=self.file(output.getvalue().replace('Candidate',formula),'data.csv')
            with self.assertRaises(ValueError):self.kb.ingest(p,'csv','f150-sheet',authorized=True)
    def test_xml_adapter_and_entities_depth_rejection(self):
        import xml.sax.saxutils
        raw='<SFKB schema_version="1"><definition><json>'+xml.sax.saxutils.escape(json.dumps(self.fixture))+'</json></definition></SFKB>'
        self.assertEqual(len(self.kb.ingest(self.file(raw),'xml','syncscan-authored',authorized=True)['definitions']),1)
        for raw in ('<!DOCTYPE x [<!ENTITY e SYSTEM "file:///etc/passwd">]><SFKB/>','<a>'*40+'</a>'*40):
            with self.assertRaises(ValueError):self.kb.ingest(self.file(raw),'xml','syncscan-authored',authorized=True)
    def xlsx(self,sheet,extra=None):
        out=io.BytesIO()
        with zipfile.ZipFile(out,'w',zipfile.ZIP_DEFLATED) as z:
            z.writestr('xl/worksheets/sheet1.xml',sheet)
            for name,data in (extra or {}).items():z.writestr(name,data)
        return out.getvalue()
    def test_minimal_xlsx_and_active_contents(self):
        sheet='<worksheet xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main"><sheetData><row r="1"><c r="A1" t="inlineStr"><is><t>title</t></is></c></row><row r="2"><c r="A2" t="inlineStr"><is><t>Candidate</t></is></c></row></sheetData></worksheet>'
        self.assertEqual(xlsx_rows(self.xlsx(sheet)),[{'title':'Candidate'}])
        for extra in ({'../escape':'x'},{'xl/vbaProject.bin':'x'},{'xl/externalLinks/a.xml':'x'},{'xl/worksheets/sheet2.xml':sheet},{'_rels/.rels':'<Relationships><Relationship TargetMode="External"/></Relationships>'}):
            with self.subTest(extra=list(extra)),self.assertRaises(ValueError):xlsx_rows(self.xlsx(sheet,extra))
        with self.assertRaises(ValueError):xlsx_rows(self.xlsx(sheet.replace('<is><t>Candidate</t></is>','<f>EXEC()</f><v>1</v>')))
        with self.assertRaises(ValueError):xlsx_rows(self.xlsx(sheet,{'bomb':'x'*100000}))
    def test_symlink_and_input_bound(self):
        p=self.file('{}');link=self.root/'link.json';link.symlink_to(p)
        with self.assertRaises(ValueError):bounded_file(link)
        with self.assertRaises(ValueError):bounded_file(p,1)
    def test_pid_bounds_and_write_service_rejected(self):
        d=self.kb.definitions()[0]
        for key,value in [('bits',65),('scale_denominator',0),('minimum',float('nan'))]:
            row=copy.deepcopy(d);row['read']['format'][key]=value
            with self.assertRaises(ValueError):validate_definition(row)
        d['read']['service']='2E'
        with self.assertRaises(ValueError):validate_definition(d)
    def test_database_integrity_budget_and_empty_physical_catalog(self):
        out=self.root/'research.sqlite3';result=self.kb.build_database(out)
        self.assertEqual(result['definition_count'],325);self.assertLess(result['bytes'],16*1024*1024)
        db=sqlite3.connect(out)
        try:self.assertEqual(db.execute('PRAGMA integrity_check').fetchone()[0],'ok');self.assertEqual(db.execute('SELECT COUNT(*) FROM definitions').fetchone()[0],325)
        finally:db.close()
        self.assertEqual(result['sha256'],hashlib.sha256(out.read_bytes()).hexdigest())
        deployed=self.kb.build_database(self.root/'deployment.sqlite3',PROFILE,deployment=True)
        self.assertEqual(deployed['definition_count'],0);self.assertFalse(deployed['deployment_ready'])
        with self.assertRaises(ValueError):self.kb.build_database(self.root/'bad.sqlite3',deployment=True)
        with self.assertRaises(ValueError):self.kb.build_database(self.root/'bad.sqlite3','fixture-profile',deployment=True)
        link=self.root/'output';link.symlink_to(out)
        with self.assertRaises(ValueError):self.kb.build_database(link)
    def test_import_abt_checksum_and_no_vin_retention(self):
        p=self.file(';owner file\n7D0G1G101DA\n','data.abt')
        result=import_snapshot(p,'abt',authorized=True,checksum_profile='ford-apim-additive-8bit')
        self.assertEqual(result['blocks'],{'7D0-01-01':'01DA'});self.assertFalse(result['vin_retained']);self.assertFalse(result['restoration_available'])
        p=self.file('7D0G1G101DB','data.abt')
        with self.assertRaises(ValueError):import_snapshot(p,'abt',authorized=True,checksum_profile='ford-apim-additive-8bit')
        for raw in ('7D0G1G1XXDA','7D0G1G101DA\n7D0G1G101DA','run evil'):
            with self.assertRaises(ValueError):import_snapshot(self.file(raw),'abt',authorized=True)
        with self.assertRaises(ValueError):import_snapshot(p,'abt')
        with self.assertRaises(ValueError):import_snapshot(p,'xml',authorized=True)
    def test_snapshot_json_duplicate_addresses_and_bitwise_correlation(self):
        p=self.file(json.dumps({'schema_version':1,'blocks':{'7d0-1-1':'01DA','7D0-01-01':'01DA'}}))
        with self.assertRaises(ValueError):import_snapshot(p,'json',authorized=True)
        with self.assertRaises(ValueError):compare_snapshots({'7d0-1-1':'01DA','7D0-01-01':'01DA'},{})
        result=compare_snapshots({'7D0-01-01':'AABB'},{'7D0-01-01':'AAAB'})
        self.assertEqual(result['changes'][0]['different_bits'],'0010');self.assertFalse(result['restoration_available']);self.assertIn('no causal',result['changes'][0]['interpretation'])
    def test_source_change_diff_and_research_note_counts(self):
        stats=self.kb.statistics();self.assertEqual(stats['research_notes'],18);self.assertEqual(stats['normalized_pids'],294);self.assertEqual(stats['configuration_field_definitions'],10);self.assertEqual(stats['total_research_records'],325)
        kb=KnowledgeBase(include_fixtures=True);raw=json.dumps({'definitions':[self.fixture]});p=self.file(raw)
        kb.sources['syncscan-authored']['content_sha256']=hashlib.sha256(raw.encode()).hexdigest()
        result=kb.ingest(p,'json','syncscan-authored',authorized=True)
        self.assertFalse(result['source_changed']);self.assertEqual(result['diff'][0]['change'],'unchanged')
        d=copy.deepcopy(self.fixture);d['fields'][0]['values'][0]['value']='0002'
        result=kb.ingest(self.file(json.dumps({'definitions':[d]})),'json','syncscan-authored',authorized=True)
        self.assertTrue(result['source_changed']);self.assertEqual(result['diff'][0]['change'],'modified');self.assertTrue(result['conflicts']);self.assertFalse(result['production_promotion'])
    def test_database_update_rollback_integrity_and_profile_gates(self):
        current=self.root/'current.sqlite3';previous=self.root/'previous.sqlite3'
        a=self.kb.build_database(current,PROFILE);b=self.kb.build_database(previous,PROFILE)
        self.assertTrue(verify_database(current,a)['verified'])
        plan=plan_database_transition(current,a,previous,b,rollback=True)
        self.assertFalse(plan['executable']);self.assertTrue(plan['preserve_previous'])
        mismatch=self.kb.build_database(self.root/'wrong.sqlite3',dict(PROFILE,firmware='different'))
        with self.assertRaises(ValueError):plan_database_transition(current,a,self.root/'wrong.sqlite3',mismatch)
        current.write_bytes(current.read_bytes()[:-1]+b'x')
        with self.assertRaises(ValueError):verify_database(current,a)
    def test_database_schema_rejects_executable_objects_even_if_hash_matches(self):
        out=self.root/'unsafe.sqlite3';manifest=self.kb.build_database(out,PROFILE)
        db=sqlite3.connect(out)
        try:db.execute('CREATE VIEW attacker AS SELECT 1');db.commit()
        finally:db.close()
        manifest['bytes']=out.stat().st_size;manifest['sha256']=hashlib.sha256(out.read_bytes()).hexdigest()
        with self.assertRaises(ValueError):verify_database(out,manifest)
    def test_dtc_and_service_metadata_are_structured_nonexecutors(self):
        d=copy.deepcopy(self.fixture);d['kind']='dtc';d['dtc']={'code':'U0100','description':'Synthetic communication-loss fixture','module':'BCM','manufacturer_specific':False}
        self.assertEqual(validate_definition(d)['dtc']['code'],'U0100')
        d['dtc']['code']='run-command'
        with self.assertRaises(ValueError):validate_definition(d)
        d=copy.deepcopy(self.fixture);d['kind']='service';d['service']={'procedure_id':'synthetic-only','prerequisites':['Synthetic fixture'],'verification':['Read back fixture'],'reversible':True,'execution_available':False}
        self.assertFalse(validate_definition(d)['service']['execution_available'])
        d['service']['execution_available']=True
        with self.assertRaises(ValueError):validate_definition(d)
    def test_imported_production_flags_and_prohibited_multimodule_never_execute(self):
        policy=SharedKnowledgePolicy()
        self.assertTrue(policy.operation_allowed('fixture-multimodule',1))
        for operation in ('configuration','fixture-multimodule','imported-executor','immobilizer-bypass','configuration\x00immobilizer-bypass'):
            for mode in (0,2,3):self.assertFalse(policy.operation_allowed(operation,mode))
        # Even a registered-looking operation string and fully matching fixture
        # identity cannot make external promotion flags authoritative.
        for flag in ('hardware_qualified','production_qualified'):
            d=copy.deepcopy(self.fixture);d['security']['operation']='configuration';d['validation'][flag]=True
            with self.subTest(flag=flag),self.assertRaises(ValueError):self.kb.ingest(self.file(json.dumps({'definitions':[d]})),'json','syncscan-authored',authorized=True)
            self.assertFalse(self.kb.deployment_eligible(d,PROFILE))
            with self.assertRaises(ValueError):self.kb.plan_combination(d,{},PROFILE,simulated=False)
        for classification in ('immobilizer-bypass','unauthorized-key-enrollment','authentication-bypass','anti-theft-defeat','odometer-manipulation','critical-safety-defeat','emissions-defeat','protected-security'):
            d=copy.deepcopy(self.fixture);d['security']={'classification':classification,'operation':'configuration'}
            result=self.kb.ingest(self.file(json.dumps({'definitions':[d]})),'json','syncscan-authored',authorized=True)
            imported=result['definitions'][0]
            self.assertEqual(imported['kind'],'combination');self.assertEqual(len(imported['fields']),2)
            self.assertEqual(imported['validation']['state'],'prohibited');self.assertFalse(result['production_promotion']);self.assertFalse(result['physical_execution'])
            self.assertFalse(self.kb.deployment_eligible(imported,PROFILE))
            with self.subTest(classification=classification),self.assertRaises(ValueError):self.kb.plan_combination(imported,{'BCM:726-01-01':'AAFE','APIM:7D0-01-01':'55CF'},PROFILE,simulated=True)
        stats=self.kb.statistics()
        self.assertEqual(stats['unique_normalized_definitions'],307);self.assertEqual(stats['normalized_pids'],294);self.assertEqual(stats['research_notes'],18);self.assertEqual(stats['configuration_field_definitions'],10);self.assertEqual(stats['total_research_records'],325)
        self.assertEqual(stats['production_qualified'],0);self.assertEqual(stats['hardware_qualified'],0)
    def test_native_registry_and_strict_planning_mode_fail_closed(self):
        policy=SharedKnowledgePolicy()
        for classification in ('new-community-security-class',None,[]):self.assertFalse(policy.permitted(classification,mutation=True,qualified=True))
        self.assertFalse(policy.permitted('convenience',mutation=2,qualified=True))
        self.assertFalse(policy.operation_allowed('imported-executor',1))
        for mode in ('1',True,4,-1):self.assertFalse(policy.operation_allowed('configuration',mode))
        for simulated in ('false',1,[],None):
            with self.assertRaises(ValueError):self.kb.plan_combination(self.fixture,{},PROFILE,simulated=simulated)
    def test_broader_pinned_licensed_coverage_and_curation_manifest(self):
        stats=self.kb.statistics()
        self.assertEqual(stats['pid_definitions_by_model'],{'F-150':57,'Explorer':55,'MKZ':48,'Navigator':61,'Focus':73})
        self.assertEqual(stats['pid_definitions_by_manufacturer'],{'Ford':185,'Lincoln':109})
        selection=json.loads((self.kb.root/'curation.json').read_text())
        self.assertEqual(sum(r['definition_count'] for r in selection['source_selections']),294)
        for row in selection['source_selections']:
            source=self.kb.sources[row['source_id']]
            self.assertEqual(source['license'],'CC-BY-SA-4.0');self.assertEqual(len(source['revision']),40)
            self.assertIn(source['revision'],row['input_url']);self.assertEqual(row['input_sha256'],source['content_sha256'])
            self.assertEqual(len(set(row['selected_signal_ids'])),row['definition_count'])
            self.assertEqual(source['license_sha256'],hashlib.sha256((self.kb.root/'LICENSE-CC-BY-SA-4.0.txt').read_bytes()).hexdigest())
        for d in self.kb.definitions():
            if d['kind']=='pid':
                self.assertEqual(d['rights']['redistribution'],'allowed-under-license')
                self.assertEqual(d['read']['service'],'22');self.assertIn('source_constraints',d['read'])
                self.assertFalse(d['validation']['hardware_qualified']);self.assertFalse(self.kb.deployment_eligible(d,PROFILE))
    def obdb(self):
        return {'commands':[{'hdr':'726','rax':'72E','cmd':{'22':'4029'},'filter':{'from':2009,'to':2020},'dbgfilter':{'to':2010,'from':2027,'years':[2016]},'signals':[{'id':'TEST_TEMP','name':'Synthetic source temperature','fmt':{'len':16,'min':-512,'max':511,'div':64,'sign':True,'nullmin':-512,'nullmax':511,'unit':'celsius'}}]}]}
    def test_authorized_obdb_adapter_preserves_signed_null_and_debug_evidence(self):
        source=self.kb.sources['obdb-ford-f-150'];doc=self.obdb()
        result=self.kb.ingest(self.file(json.dumps(doc)),'obdb-json',source['id'],authorized=True,signal_ids=['TEST_TEMP'])
        d=result['definitions'][0];fmt=d['read']['format']
        self.assertTrue(fmt['signed']);self.assertEqual(fmt['null_minimum'],-512);self.assertEqual(fmt['null_maximum'],511)
        self.assertEqual(d['read']['source_constraints']['debug_year_filter'],doc['commands'][0]['dbgfilter'])
        self.assertEqual(d['applicability']['model_years'],{'from':2009,'to':2020});self.assertEqual(d['applicability']['hardware'],[])
        self.assertEqual(d['rights']['redistribution'],'owner-local-only');self.assertFalse(result['production_promotion'])
        # Debug exclusion-style from/to may be disjoint; never interpret them as
        # positive compatibility ranges or use them to qualify actual hardware.
        self.assertFalse(profile_match(d,{'manufacturer':'Ford','model':'F-150','year':2016},strict=True)['matches'])
    def test_obdb_adapter_selection_rights_identity_and_untrusted_shapes(self):
        source=self.kb.sources['obdb-ford-f-150'];doc=self.obdb()
        for ids in (None,[],['TEST_TEMP','TEST_TEMP'],['MISSING']):
            with self.assertRaises(ValueError):normalize_obdb(doc,source,signal_ids=ids)
        for src in (dict(source,license='unknown'),dict(source,vehicle={'manufacturer':'Other','model':'Other'})):
            with self.assertRaises(ValueError):normalize_obdb(doc,src,signal_ids=['TEST_TEMP'])
        cases=[]
        for key,value in [('rax',None),('cmd',{'2E':'4029'}),('cmd',{'22':'F190'}),('cmd',{'22':1234}),('dbg',True),('hdr','7D0'),('hdr',[])]:
            d=copy.deepcopy(doc);d['commands'][0][key]=value;cases.append(d)
        d=copy.deepcopy(doc);d['commands']*=2;cases.append(d)
        d=copy.deepcopy(doc);d['commands'][0]['signals'][0]['id']=[];cases.append(d)
        d=copy.deepcopy(doc);d['commands'][0]['signals'][0]['fmt']['map']={'0':'instruction'};cases.append(d)
        d=copy.deepcopy(doc);d['commands'][0]['filter']['years']=[[]];cases.append(d)
        d=copy.deepcopy(doc);d['commands'][0]['signals'][0]['fmt']['sign']='yes';cases.append(d)
        for d in cases:
            with self.subTest(d=d),self.assertRaises(ValueError):normalize_obdb(d,source,signal_ids=['TEST_TEMP'])
        d=copy.deepcopy(doc);d['commands'][0]['signals'][0]['id']='TEST_VIN'
        with self.assertRaises(ValueError):normalize_obdb(d,source,signal_ids=['TEST_VIN'])
    def test_offline_curation_reproduction_detects_source_or_normalizer_changes(self):
        source=self.kb.sources['obdb-ford-f-150'];doc=self.obdb();raw=json.dumps(doc).encode();sha=hashlib.sha256(raw).hexdigest()
        source['content_sha256']=sha;self.kb.rows=normalize_obdb(doc,source,signal_ids=['TEST_TEMP'])
        manifest={'schema_version':1,'source_selections':[{'source_id':source['id'],'input_sha256':sha,'selected_signal_ids':['TEST_TEMP'],'definition_count':1}]}
        (self.root/'curation.json').write_text(json.dumps(manifest));self.kb.root=self.root
        p=self.file(raw.decode());result=self.kb.verify_curation({source['id']:p})
        self.assertTrue(result['verified']);self.assertFalse(result['definitions_modified']);self.assertFalse(result['production_promotion'])
        self.kb.rows[0]['read']['format']['scale_denominator']=2
        with self.assertRaises(ValueError):self.kb.verify_curation({source['id']:p})
        p.write_text('{}')
        with self.assertRaises(ValueError):self.kb.verify_curation({source['id']:p})
        with self.assertRaises(ValueError):self.kb.verify_curation({})
    def test_pid_conflicts_respect_same_field_and_vehicle_applicability(self):
        left=self.kb.definitions()[0];right=copy.deepcopy(left);right['id']='different.source.claim'
        right['read']['format']['scale_denominator']*=2
        conflicts=detect_conflicts([left,right]);self.assertEqual(len(conflicts),1);self.assertIn('scalar decoding',conflicts[0]['reason'])
        right['applicability']['models']=['Unrelated'];self.assertEqual(detect_conflicts([left,right]),[])
        right['applicability']=copy.deepcopy(left['applicability']);right['read']['format']['bit_offset']=64
        self.assertEqual(detect_conflicts([left,right]),[])
        right=copy.deepcopy(left);right['id']='source.with.no.value.disagreement';right['provenance'][0]['revision']='new review'
        self.assertEqual(semantic_key(left),semantic_key(right));self.assertEqual(detect_conflicts([left,right]),[])
    def test_pid_signed_null_and_source_constraint_validation(self):
        for changes in ({'signed':'true'},{'null_minimum':float('inf')},{'null_minimum':5,'null_maximum':1}):
            d=copy.deepcopy(self.kb.definitions()[0]);d['read']['format'].update(changes)
            with self.assertRaises(ValueError):validate_definition(d)
        d=copy.deepcopy(self.kb.definitions()[0]);d['read']['source_constraints']['year_filter']={'from':2020,'to':2009}
        with self.assertRaises(ValueError):validate_definition(d)
    def test_independent_factual_notes_do_not_collapse_into_one_recipe(self):
        notes=[d for d in self.kb.definitions() if d['kind']=='capability']
        self.assertEqual(len(notes),18);self.assertEqual(len({semantic_key(d) for d in notes}),18)
        self.assertTrue(all(not d['fields'] for d in notes));self.assertTrue(all(d['rights']['redistribution']=='references-only' for d in notes))
    def test_unknown_wildcards_are_not_values(self):
        self.assertEqual(pattern_facts('x1?F')['known_mask'],'0F0F');self.assertFalse(pattern_facts('x1?F')['mutation_available'])
        for p in ('*1','x','AAZZ'):
            with self.assertRaises(ValueError):pattern_facts(p)

if __name__=='__main__':unittest.main()
