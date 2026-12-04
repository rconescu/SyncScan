"""SyncScan Ford Knowledge Base: bounded data ingestion and reviewed offline indexes.

External definitions never register executors, prove applicability or promote
hardware qualification. Native policies remain the final dispatch boundary.
"""
import copy
import ast
import csv
import ctypes as C
import hashlib
import io
import json
import math
import os
from pathlib import Path, PurePosixPath
import re
import sqlite3
import stat
import tempfile
import xml.etree.ElementTree as ET
import zipfile

from .integrity import atomic_json, unique_object, sync_directory
from .native import Native
from .package import ROOT

STATES = ('discovered','parsed','normalized','corroborated','conflicting','simulator validated',
          'hardware validated','production qualified','unsupported','prohibited')
KINDS = ('configuration','combination','pid','dtc','service','module','capability')
CLASSES = {'unknown':0,'read-only':1,'convenience':2,'infotainment':3,'storage':4,
           'installation':5,'service':6,'authorized-key-programming':7,
           'immobilizer-bypass':10,'unauthorized-key-enrollment':11,'authentication-bypass':12,
           'anti-theft-defeat':13,'odometer-manipulation':14,'critical-safety-defeat':15,
           'emissions-defeat':16,'protected-security':17}
PROHIBITED = frozenset(k for k,v in CLASSES.items() if v>=10)
# Deliberately compiled, empty trust boundary. No imported state, source license,
# owner checkbox or simulator success can add a physical executable definition.
PRODUCTION_QUALIFIED_IDS = frozenset()
MAX_BYTES = 4*1024*1024
MAX_ROWS = 4096
ALIASES = {'BDYCM':'BCM','BCMII':'BCM','BODY CONTROL MODULE':'BCM',
           'AUDIO CONTROL MODULE':'ACM','ACCESSORY PROTOCOL INTERFACE MODULE':'APIM',
           'INSTRUMENT PANEL CLUSTER':'IPC','ENGINE CONTROL MODULE':'PCM'}


def canonical(value):
    return json.dumps(value,sort_keys=True,separators=(',',':'),allow_nan=False).encode()


def digest(value):return hashlib.sha256(canonical(value)).hexdigest()


def bounded_file(path, limit=MAX_BYTES):
    path=Path(path)
    if path.is_symlink() or any(p.is_symlink() and str(p) not in ('/var','/tmp') for p in path.parents):
        raise ValueError('Symlinked knowledge input is protected')
    fd=os.open(path,os.O_RDONLY|os.O_NOFOLLOW|os.O_NONBLOCK)
    with os.fdopen(fd,'rb') as stream:
        info=os.fstat(stream.fileno())
        if not stat.S_ISREG(info.st_mode) or info.st_size>limit:raise ValueError('Knowledge input size/type rejected')
        raw=stream.read(limit+1)
    if len(raw)>limit:raise ValueError('Knowledge input grew beyond its bound')
    return raw


def json_data(raw):
    return json.loads(raw,object_pairs_hook=unique_object,
        parse_constant=lambda _: (_ for _ in ()).throw(ValueError('Nonfinite JSON')))


def short(value,maximum=200,*,empty=False):
    if not isinstance(value,str) or len(value)>maximum or (not empty and not value.strip()) or any(ord(c)<32 for c in value):
        raise ValueError('Expected bounded plain text')
    return value.strip()


def module_name(value):
    name=short(value,40).upper()
    name=ALIASES.get(name,name)
    if not re.fullmatch(r'[A-Z][A-Z0-9_-]{1,23}',name):raise ValueError('Invalid module family')
    return name


def address(value):
    text=short(value,30).upper().replace('0X','')
    parts=re.split(r'[-\s]+',text)
    if len(parts)!=3 or not re.fullmatch(r'[0-9A-F]{3}',parts[0]) or any(not re.fullmatch(r'[0-9A-F]{1,2}',p) for p in parts[1:]):raise ValueError('Invalid As-Built address')
    return f'{parts[0]}-{int(parts[1],16):02X}-{int(parts[2],16):02X}'


def hex_value(value,width=None):
    text=short(value,80).upper().removeprefix('0X').replace(' ','').replace('_','')
    if not re.fullmatch(r'(?:[0-9A-F]{2}){1,8}',text):raise ValueError('Invalid hexadecimal bytes')
    if width is not None and len(text)!=width*2:raise ValueError('Field width mismatch')
    return text


def apim_checksum(label,payload):
    """Explicit APIM additive file profile; never a physical write authorizer."""
    if not isinstance(label,str) or not re.fullmatch('7D0-[0-9A-F]{2}-[0-9A-F]{2}',label):raise ValueError('APIM checksum profile/address mismatch')
    if not isinstance(payload,bytes) or not 1<=len(payload)<=7:raise ValueError('APIM checksum payload length rejected')
    _,line,block=label.split('-')
    return (7+0xD0+int(line,16)+int(block,16)+sum(payload))&255


def pattern_facts(pattern):
    """Report explicit hexadecimal nibbles without guessing wildcard meaning."""
    text=short(pattern,80).replace(' ','').upper()
    if len(text)%2 or not 2<=len(text)<=16 or not re.fullmatch(r'[0-9A-FXN?]+',text):raise ValueError('Unknown wildcard notation')
    return {'known_mask':''.join('F' if c in '0123456789ABCDEF' else '0' for c in text),
            'known_value':''.join(c if c in '0123456789ABCDEF' else '0' for c in text),
            'unresolved_positions':[i for i,c in enumerate(text) if c in 'XN?'],
            'mutation_available':False}


def _strings(value,limit=64,maximum=100):
    if not isinstance(value,list) or len(value)>limit:raise ValueError('Bounded list required')
    return sorted(set(short(v,maximum) for v in value))


def _xml(raw):
    text=raw.decode('utf-8-sig')
    if '<!' in text or '\x00' in text:raise ValueError('XML declarations/entities are unavailable')
    try:root=ET.fromstring(text)
    except ET.ParseError as exc:raise ValueError('Malformed knowledge XML') from exc
    count=0; stack=[(root,0)]
    while stack:
        element,depth=stack.pop();count+=1
        if count>20000 or depth>32:raise ValueError('XML complexity bound exceeded')
        stack.extend((child,depth+1) for child in element)
    return root


def _year_filter(value,*,debug=False):
    if not isinstance(value,dict) or set(value)-{'from','to','years'}:raise ValueError('Unsupported upstream year constraint')
    for key in ('from','to'):
        if key in value and (type(value[key]) is not int or not 1900<=value[key]<=2100):raise ValueError('Invalid upstream year bound')
    if not debug and 'from' in value and 'to' in value and value['from']>value['to']:raise ValueError('Reversed upstream year bounds')
    if 'years' in value and (not isinstance(value['years'],list) or len(value['years'])>128 or any(type(year) is not int or not 1900<=year<=2100 for year in value['years']) or len(set(value['years']))!=len(value['years'])):raise ValueError('Invalid upstream year list')
    return value


def _source_constraints(value):
    if not isinstance(value,dict) or set(value)!={'year_filter','debug_year_filter','debug_only'} or type(value['debug_only']) is not bool:raise ValueError('Upstream constraints are explicit metadata')
    _year_filter(value['year_filter']);_year_filter(value['debug_year_filter'],debug=True)
    return value


def validate_definition(value,*,external=False):
    if not isinstance(value,dict):raise ValueError('Knowledge definition object required')
    required={'id','title','kind','applicability','modules','fields','dependencies','conflicts',
              'ordering','security','recovery','validation','provenance','rights'}
    allowed=required|{'description','read','dtc','service','notes','external_claimed_state'}
    if set(value)-allowed or not required<=set(value):raise ValueError('Unknown or incomplete definition fields')
    d=copy.deepcopy(value);d['id']=short(d['id'],80)
    if not re.fullmatch(r'[a-z0-9][a-z0-9._-]{1,79}',d['id']):raise ValueError('Invalid definition ID')
    d['title']=short(d['title'],160)
    if 'description' in d:d['description']=short(d['description'],1000,empty=True)
    if d['kind'] not in KINDS:raise ValueError('Unsupported knowledge kind')
    a=d['applicability']
    if not isinstance(a,dict) or set(a)!={'manufacturers','models','platforms','model_years','hardware','firmware','equipment'}:raise ValueError('Explicit applicability dimensions required')
    for key in ('manufacturers','models','platforms','hardware','firmware','equipment'):a[key]=_strings(a[key])
    if set(a['manufacturers'])-{'Ford','Lincoln','Synthetic'}:raise ValueError('Unknown manufacturer applicability')
    years=a['model_years']
    if not isinstance(years,dict) or set(years)!={'from','to'} or any(v is not None and (type(v) is not int or not 1900<=v<=2100) for v in years.values()) or (years['from'] is not None and years['to'] is not None and years['from']>years['to']):raise ValueError('Invalid model-year interval')
    d['modules']=sorted(set(module_name(v) for v in _strings(d['modules'])))
    if not isinstance(d['fields'],list) or len(d['fields'])>32:raise ValueError('Field bound exceeded')
    touched={};widths={}
    for field in d['fields']:
        if not isinstance(field,dict) or set(field)-{'module','address','width_bytes','mask','values','type','minimum','maximum','checksum','prerequisites','postconditions','reset'} or not {'module','address','width_bytes','mask','values','type','checksum'}<=set(field):raise ValueError('Invalid field schema')
        field['module']=module_name(field['module']);field['address']=address(field['address'])
        if field['module'] not in d['modules'] or type(field['width_bytes']) is not int or not 1<=field['width_bytes']<=8:raise ValueError('Field/module width invalid')
        field['mask']=hex_value(field['mask'],field['width_bytes']);mask=int(field['mask'],16)
        for key in ('prerequisites','postconditions'):
            if key in field:field[key]=_strings(field[key],maximum=200)
        if 'reset' in field:field['reset']=short(field['reset'],200)
        if not mask or field['type'] not in ('enum','boolean','numeric'):raise ValueError('Invalid field mask/type')
        if field['checksum'] not in ('unknown','not-applicable','ford-apim-additive-8bit'):raise ValueError('Unknown checksum profile')
        key=(field['module'],field['address'])
        if key in widths and widths[key]!=field['width_bytes']:raise ValueError('Inconsistent width for one module block')
        widths[key]=field['width_bytes']
        if touched.get(key,0)&mask:raise ValueError('Overlapping masks in a multi-field definition')
        touched[key]=touched.get(key,0)|mask
        if not isinstance(field['values'],list) or not 1<=len(field['values'])<=256:raise ValueError('Permitted values required')
        ids=set()
        for option in field['values']:
            if not isinstance(option,dict) or set(option)!={'id','value'}:raise ValueError('Invalid field value')
            option['id']=short(option['id'],80);option['value']=hex_value(option['value'],field['width_bytes'])
            if option['id'] in ids or int(option['value'],16)&~mask:raise ValueError('Duplicate option or value outside mask')
            ids.add(option['id'])
        if field['type']=='numeric':
            if type(field.get('minimum')) is not int or type(field.get('maximum')) is not int or field['minimum']>field['maximum']:raise ValueError('Numeric bounds required')
    for key in ('dependencies','conflicts'):d[key]=_strings(d[key],maximum=80)
    if not isinstance(d['ordering'],list) or len(d['ordering'])>32 or any(type(n) is not int for n in d['ordering']):raise ValueError('Explicit bounded operation order required')
    if d['fields'] and sorted(d['ordering'])!=list(range(len(d['fields']))):raise ValueError('Operation order must include every field once')
    security=d['security']
    if not isinstance(security,dict) or set(security)!={'classification','operation'} or security['classification'] not in CLASSES:raise ValueError('Security classification required')
    security['operation']=short(security['operation'],80)
    recovery=d['recovery']
    if not isinstance(recovery,dict) or set(recovery)!={'classification','qualified','method'} or recovery['classification'] not in ('not-applicable','reversible','conditionally-reversible','requires-external-recovery','irreversible','unknown') or type(recovery['qualified']) is not bool:raise ValueError('Recovery classification required')
    recovery['method']=short(recovery['method'],200)
    v=d['validation']
    if not isinstance(v,dict) or set(v)!={'state','confidence','evidence','hardware_qualified','production_qualified'} or v['state'] not in STATES or type(v['hardware_qualified']) is not bool or type(v['production_qualified']) is not bool:raise ValueError('Invalid knowledge validation state')
    v['confidence']=short(v['confidence'],200);v['evidence']=_strings(v['evidence'],maximum=300)
    if external and (v['state'] in ('hardware validated','production qualified') or v['hardware_qualified'] or v['production_qualified']):raise ValueError('Imported promotion claims are rejected')
    if security['classification'] in PROHIBITED:v['state']='prohibited';v['hardware_qualified']=False;v['production_qualified']=False
    if not isinstance(d['provenance'],list) or not 1<=len(d['provenance'])<=16:raise ValueError('Source provenance required')
    for source in d['provenance']:
        if not isinstance(source,dict) or set(source)!={'source_id','revision','locator','attribution','license','changes'}:raise ValueError('Invalid provenance schema')
        for k in source:source[k]=short(source[k],1000)
    rights=d['rights']
    if not isinstance(rights,dict) or set(rights)!={'redistribution','license'} or rights['redistribution'] not in ('allowed-under-license','references-only','owner-local-only','unknown'):raise ValueError('Redistribution evidence required')
    rights['license']=short(rights['license'],80)
    if d['kind']=='pid':
        r=d.get('read')
        if not isinstance(r,dict) or not {'module','request_id','response_id','service','identifier','network','protocol','format'}<=set(r) or set(r)-{'module','request_id','response_id','service','identifier','network','protocol','format','source_constraints'}:raise ValueError('PID read metadata required')
        r['module']=module_name(r['module'])
        for key,length in (('request_id',3),('response_id',3),('service',2),('identifier',4)):
            if not isinstance(r[key],str) or not re.fullmatch('[0-9A-F]{'+str(length)+'}',r[key]):raise ValueError('Invalid diagnostic identifier')
        if r['service'] not in ('01','22'):raise ValueError('Only documented read requests may be research metadata')
        if r['module'] not in d['modules']:raise ValueError('PID module mismatch')
        fmt=r['format']
        if not isinstance(fmt,dict) or not {'bits','bit_offset','scale_numerator','scale_denominator','add','minimum','maximum','unit'}<=set(fmt) or set(fmt)-{'bits','bit_offset','scale_numerator','scale_denominator','add','minimum','maximum','unit','signed','null_minimum','null_maximum'}:raise ValueError('PID format required')
        if type(fmt['bits']) is not int or not 1<=fmt['bits']<=64 or type(fmt['bit_offset']) is not int or not 0<=fmt['bit_offset']<=512 or type(fmt['scale_denominator']) not in (int,float) or fmt['scale_denominator']<=0:raise ValueError('PID format out of range')
        for k in ('scale_numerator','add','minimum','maximum'):
            if type(fmt[k]) not in (int,float):raise ValueError('PID scalar required')
        if not all(math.isfinite(fmt[k]) for k in ('scale_numerator','scale_denominator','add','minimum','maximum')) or fmt['minimum']>fmt['maximum']:raise ValueError('PID bounds invalid')
        r['network']=short(r['network'],80);r['protocol']=short(r['protocol'],160)
        fmt['unit']=short(fmt['unit'],40)
        if 'signed' in fmt and type(fmt['signed']) is not bool:raise ValueError('PID signed flag must be Boolean')
        for key in ('null_minimum','null_maximum'):
            if key in fmt and (type(fmt[key]) not in (int,float) or not math.isfinite(fmt[key])):raise ValueError('PID null boundary must be finite')
        if 'null_minimum' in fmt and 'null_maximum' in fmt and fmt['null_minimum']>=fmt['null_maximum']:raise ValueError('PID null boundaries reversed')
        if 'source_constraints' in r:_source_constraints(r['source_constraints'])
    if d['kind']=='dtc':
        dtc=d.get('dtc')
        if not isinstance(dtc,dict) or set(dtc)!={'code','description','module','manufacturer_specific'} or not isinstance(dtc['code'],str) or not re.fullmatch(r'[PBCU][0-3][0-9A-F]{3}',dtc['code']) or type(dtc['manufacturer_specific']) is not bool:raise ValueError('Explicit DTC identity required')
        dtc['description']=short(dtc['description'],500);dtc['module']=module_name(dtc['module'])
        if dtc['module'] not in d['modules']:raise ValueError('DTC module mismatch')
    elif 'dtc' in d:raise ValueError('DTC metadata requires DTC kind')
    if d['kind']=='service':
        service=d.get('service')
        if not isinstance(service,dict) or set(service)!={'procedure_id','prerequisites','verification','reversible','execution_available'} or type(service['reversible']) is not bool or service['execution_available'] is not False:raise ValueError('Service metadata cannot register an executor')
        service['procedure_id']=short(service['procedure_id'],80)
        for key in ('prerequisites','verification'):service[key]=_strings(service[key],maximum=300)
    elif 'service' in d:raise ValueError('Service metadata requires service kind')
    if 'notes' in d:d['notes']=_strings(d['notes'],limit=16,maximum=500)
    if 'external_claimed_state' in d:d['external_claimed_state']=short(d['external_claimed_state'],80)
    if len(canonical(d))>16384:raise ValueError('Definition exceeds record bound')
    return d


def semantic_key(d):
    body={k:d[k] for k in ('kind','applicability','modules','fields','dependencies','conflicts','ordering','security')}|{k:d[k] for k in ('read','dtc','service') if k in d}
    if d['kind'] in ('capability','module'):body['factual_claim']=d.get('description',d['title'])
    return digest(body)


def scopes_overlap(a,b):
    for key in ('manufacturers','models','platforms','hardware','firmware'):
        if a[key] and b[key] and not set(a[key])&set(b[key]):return False
    ay,by=a['model_years'],b['model_years']
    return max(ay['from'] or 1900,by['from'] or 1900)<=min(ay['to'] or 2100,by['to'] or 2100)


def detect_conflicts(definitions):
    # Compare only fields sharing an address. Stop at a fixed work bound rather
    # than letting an untrusted broad applicability catalog exhaust the host.
    if len(definitions)>MAX_ROWS*2:raise ValueError('Conflict catalog bound exceeded')
    conflicts=[];by_id={};groups={};pid_groups={};work=0
    for d in definitions:
        by_id.setdefault(d['id'],[]).append(d)
        for f in d['fields']:groups.setdefault((f['module'],f['address']),[]).append((d,f))
        if d['kind']=='pid':
            r=d['read'];f=r['format'];key=tuple(r[k] for k in ('module','request_id','response_id','service','identifier'))+(f['bit_offset'],f['bits'])
            pid_groups.setdefault(key,[]).append(d)
    seen=set()
    for left in definitions:
        for target in left['conflicts']:
            for right in by_id.get(target,[]):
                pair=tuple(sorted((left['id'],right['id'])))
                if pair not in seen and scopes_overlap(left['applicability'],right['applicability']):
                    conflicts.append({'left':pair[0],'right':pair[1],'reason':'declared incompatible combination'});seen.add(pair)
    for (module,label),fields in groups.items():
        for i,(left,l) in enumerate(fields):
            for right,r in fields[i+1:]:
                work+=1
                if work>100000:raise ValueError('Conflict analysis complexity exceeded; split catalog by profile')
                if left is right or not scopes_overlap(left['applicability'],right['applicability']):continue
                overlap=int(l['mask'],16)&int(r['mask'],16)
                if overlap and (l['width_bytes']!=r['width_bytes'] or {v['id']:int(v['value'],16)&overlap for v in l['values']}!={v['id']:int(v['value'],16)&overlap for v in r['values']}):
                    conflicts.append({'left':left['id'],'right':right['id'],'module':module,'address':label,'mask':format(overlap,'X'),'reason':'potentially overlapping applicability and contradictory masked values'})
    for key,rows in pid_groups.items():
        for i,left in enumerate(rows):
            for right in rows[i+1:]:
                work+=1
                if work>100000:raise ValueError('Conflict analysis complexity exceeded; split catalog by profile')
                if scopes_overlap(left['applicability'],right['applicability']) and left['read']['format']!=right['read']['format']:
                    conflicts.append({'left':left['id'],'right':right['id'],'module':key[0],'identifier':key[4],'reason':'same diagnostic response field has contradictory scalar decoding'})
    return conflicts


def profile_match(d,profile,*,strict=False):
    a=d['applicability'];unknown=[]
    mapping={'manufacturers':'manufacturer','models':'model','platforms':'platform','hardware':'hardware','firmware':'firmware'}
    for dimension,key in mapping.items():
        actual=profile.get(key)
        if actual is None or not a[dimension]:unknown.append(key)
        elif actual not in a[dimension]:return {'matches':False,'unknown':unknown,'reason':'incompatible '+key}
    year=profile.get('year');interval=a['model_years']
    if year is None:unknown.append('year')
    elif type(year) is not int or not (interval['from'] or 1900)<=year<=(interval['to'] or 2100):return {'matches':False,'unknown':unknown,'reason':'incompatible year'}
    if not set(a['equipment'])<=set(profile.get('equipment',[])):return {'matches':False,'unknown':unknown,'reason':'missing required equipment'}
    return {'matches':not strict or not unknown,'unknown':unknown,'reason':'unqualified applicability' if unknown else 'metadata matches; operation qualification still required'}


class SharedKnowledgePolicy:
    def __init__(self):
        self.lib=Native().lib
        try:
            self.lib.ss_security_class_check.argtypes=[C.c_int]*3
            self.lib.ss_security_class_check.restype=C.c_int
            self.lib.ss_security_operation.argtypes=[C.c_char_p,C.c_int]
            self.lib.ss_security_operation.restype=C.c_int
            self.lib.ss_masked_field.argtypes=[C.c_uint64,C.c_uint64,C.c_uint64,C.c_uint,C.POINTER(C.c_uint64)]
            self.lib.ss_masked_field.restype=C.c_int
        except AttributeError as exc:raise ValueError('Build the shared security/knowledge core before native planning') from exc
    def permitted(self,classification,*,mutation=False,qualified=False):
        if not isinstance(classification,str) or classification not in CLASSES or type(mutation) is not bool or type(qualified) is not bool:return False
        return self.lib.ss_security_class_check(CLASSES[classification],mutation,qualified)==1
    def operation_allowed(self,operation_id,mode):
        # Consult the immutable native registry, never dispatch a command. Even
        # recognized operations remain unavailable in every physical mode.
        if not isinstance(operation_id,str) or not re.fullmatch(r'[a-z][a-z0-9-]{0,79}',operation_id) or type(mode) is not int or not 0<=mode<=3:return False
        return self.lib.ss_security_operation(operation_id.encode('ascii'),mode)==1
    def masked(self,current,mask,value,bits):
        out=C.c_uint64()
        if any(type(v) is not int or v<0 or v>=2**64 for v in (current,mask,value)) or type(bits) is not int or not 1<=bits<=64 or self.lib.ss_masked_field(current,mask,value,bits,C.byref(out))!=1:raise ValueError('Shared masked-field planner rejected input')
        return out.value


class KnowledgeBase:
    def __init__(self,root=None,*,include_fixtures=False):
        self.root=Path(root or ROOT/'data/sfkb')
        registry=json_data(bounded_file(self.root/'sources.json'))
        if not isinstance(registry,dict) or not isinstance(registry.get('sources'),list) or len(registry['sources'])>256:raise ValueError('Bounded source registry required')
        if registry.get('schema_version')!=1:raise ValueError('Unsupported source registry')
        self.sources={}
        for source in registry['sources']:
            if not isinstance(source,dict) or not {'id','attribution','license','url'}<=set(source):raise ValueError('Source registry entry incomplete')
            for key in ('id','attribution','license','url'):short(source[key],1000)
            if source['id'] in self.sources:raise ValueError('Duplicate source ID')
            self.sources[source['id']]=source
        envelope=json_data(bounded_file(self.root/'definitions.json'))
        if envelope.get('schema_version')!=1 or envelope.get('kind')!='syncscan-ford-knowledge' or len(envelope['definitions'])>MAX_ROWS:raise ValueError('Unsupported knowledge schema')
        rows=list(envelope['definitions'])
        notes=json_data(bounded_file(self.root/'research_notes.json'))
        if notes.get('schema_version')!=1 or notes.get('kind')!='syncscan-ford-knowledge' or not isinstance(notes.get('definitions'),list) or len(notes['definitions'])>MAX_ROWS:raise ValueError('Unsupported research note schema')
        rows+=notes['definitions']
        apim=self.root/'apim_configuration.json'
        if apim.exists():
            selected=json_data(bounded_file(apim))
            if selected.get('schema_version')!=1 or selected.get('kind')!='syncscan-ford-knowledge' or not isinstance(selected.get('definitions'),list):raise ValueError('Unsupported APIM definition schema')
            rows+=selected['definitions']
        if len(rows)>MAX_ROWS:raise ValueError('Combined catalog exceeds its bound')
        if include_fixtures:
            rows+=json_data(bounded_file(self.root/'fixtures.json'))['definitions']
        unique={};ids=set();self.duplicates=[]
        for row in rows:
            d=validate_definition(row)
            if d['id'] in ids:raise ValueError('Duplicate definition ID')
            ids.add(d['id'])
            if any(p['source_id'] not in self.sources for p in d['provenance']):raise ValueError('Unknown source reference')
            key=semantic_key(d)
            if key in unique:self.duplicates.append({'kept':unique[key]['id'],'duplicate':d['id']})
            else:unique[key]=d
        self.rows=list(unique.values());self.conflicts=detect_conflicts(self.rows)
        self.conflicted_ids={c[k] for c in self.conflicts for k in ('left','right')}
    def definitions(self):return copy.deepcopy(self.rows)
    def verify_curation(self,inputs):
        """Reproduce reviewed selections from local pinned source inputs offline.

        This verifies data semantics, not physical compatibility or authorization
        to collect another source. It never fetches or updates definitions.
        """
        manifest=json_data(bounded_file(self.root/'curation.json'))
        selections=manifest.get('source_selections') if isinstance(manifest,dict) else None
        if not isinstance(manifest,dict) or manifest.get('schema_version')!=1 or not isinstance(selections,list) or not 1<=len(selections)<=64:raise ValueError('Unsupported curation manifest')
        ids=[row.get('source_id') for row in selections if isinstance(row,dict)]
        if len(ids)!=len(selections) or any(not isinstance(identity,str) for identity in ids) or len(set(ids))!=len(ids) or not isinstance(inputs,dict) or set(inputs)!=set(ids):raise ValueError('Exact reviewed source inputs required')
        existing={d['id']:d for d in self.rows};results=[]
        for selection in selections:
            source=self.sources.get(selection['source_id'])
            if source is None or source.get('content_sha256')!=selection.get('input_sha256'):raise ValueError('Source revision/hash association changed')
            raw=bounded_file(inputs[source['id']]);sha=hashlib.sha256(raw).hexdigest()
            if sha!=selection['input_sha256']:raise ValueError('Curated source content changed; review required')
            rows=normalize_obdb(json_data(raw),source,signal_ids=selection.get('selected_signal_ids'))
            if len(rows)!=selection.get('definition_count') or any(d['id'] not in existing or semantic_key(existing[d['id']])!=semantic_key(d) for d in rows):raise ValueError('Curated normalization differs; review required')
            results.append({'source_id':source['id'],'source_sha256':sha,'definition_count':len(rows),'semantic_sha256':digest({d['id']:semantic_key(d) for d in rows})})
        return {'kind':'sfkb-curation-verification','verified':True,'sources':results,'normalized_count':sum(r['definition_count'] for r in results),'definitions_modified':False,'production_promotion':False,'physical_execution':False}
    def statistics(self):
        states={state:0 for state in STATES};models={};manufacturers={}
        for d in self.rows:
            if d['kind']=='pid':
                for make in d['applicability']['manufacturers']:manufacturers[make]=manufacturers.get(make,0)+1
                for model in d['applicability']['models']:models[model]=models.get(model,0)+1
        for d in self.rows:states['conflicting' if d['id'] in self.conflicted_ids else d['validation']['state']]+=1
        return {'unique_normalized_definitions':sum(d['kind'] in ('pid','configuration','combination','dtc','service') and 'Synthetic' not in d['applicability']['manufacturers'] for d in self.rows),'total_research_records':sum('Synthetic' not in d['applicability']['manufacturers'] for d in self.rows),'research_notes':sum(d['kind'] in ('capability','module') for d in self.rows),'normalized_pids':sum(d['kind']=='pid' for d in self.rows),'normalized_services':sum(d['kind']=='service' for d in self.rows),'configuration_field_definitions':sum(bool(d['fields']) and 'Synthetic' not in d['applicability']['manufacturers'] for d in self.rows),'duplicates':len(self.duplicates),'conflicted':len(self.conflicted_ids),'simulator_validated':states['simulator validated'],'synthetic_fixture_count':sum('Synthetic' in d['applicability']['manufacturers'] for d in self.rows),'hardware_qualified':sum(d['validation']['hardware_qualified'] for d in self.rows),'production_qualified':sum(self.deployment_eligible(d,{}) for d in self.rows),'states':states,'source_count':len(self.sources),'pid_definitions_by_model':models,'pid_definitions_by_manufacturer':manufacturers,'physical_execution':False}
    def deployment_eligible(self,d,profile):
        return d['id'] in PRODUCTION_QUALIFIED_IDS and d['id'] not in self.conflicted_ids and d['validation']['state']=='production qualified' and d['validation']['hardware_qualified'] is True and d['validation']['production_qualified'] is True and d['rights']['redistribution']=='allowed-under-license' and d['security']['classification'] not in PROHIBITED|{'unknown','authorized-key-programming'} and profile_match(d,profile,strict=True)['matches']
    def report(self,query='',platform=None,module=None,hardware=None,firmware=None,model=None,manufacturer=None,year=None):
        query=short(query,100,empty=True).casefold();found=[]
        for d in self.rows:
            if query and query not in (d['id']+' '+d['title']+' '+json.dumps(d['fields'])+' '+d.get('description','')).casefold():continue
            a=d['applicability']
            if model and model not in a['models']:continue
            if manufacturer and manufacturer not in a['manufacturers']:continue
            if year is not None and (type(year) is not int or not (a['model_years']['from'] or 1900)<=year<=(a['model_years']['to'] or 2100)):continue
            if platform and platform not in a['platforms']:continue
            if module and module_name(module) not in d['modules']:continue
            if hardware and hardware not in a['hardware']:continue
            if firmware and firmware not in a['firmware']:continue
            found.append({**copy.deepcopy(d),'effective_state':'conflicting' if d['id'] in self.conflicted_ids else d['validation']['state'],'physical_execution':False,'availability':'Research only; no executable production registration'})
        return {'name':'SyncScan Ford Knowledge Base','schema_version':1,'statistics':self.statistics(),'definitions':found,'sources':list(self.sources.values()),'conflicts':self.conflicts,'limitations':['No physical definition is qualified','Imported definitions cannot register executors','Unknown hardware/firmware never establishes compatibility']}
    def ingest(self,path,format,source_id,*,authorized=False,signal_ids=None):
        if authorized is not True or source_id not in self.sources:raise ValueError('Owner-authorized source association required')
        raw=bounded_file(path);sha=hashlib.sha256(raw).hexdigest();source=self.sources[source_id]
        if format=='obdb-json':
            rows=normalize_obdb(json_data(raw),source,signal_ids=signal_ids)
        elif format in ('json','structured-json'):
            envelope=json_data(raw);rows=envelope.get('definitions') if isinstance(envelope,dict) else None
        elif format in ('csv','google-sheets-csv'):
            text=raw.decode('utf-8-sig');reader=csv.DictReader(io.StringIO(text))
            if not reader.fieldnames or len(set(reader.fieldnames))!=len(reader.fieldnames):raise ValueError('CSV header invalid')
            rows=[]
            for row in reader:
                if len(rows)>=MAX_ROWS:raise ValueError('CSV row limit exceeded')
                rows.append(self._tabular(row,source_id,sha))
        elif format=='xlsx':rows=[self._tabular(r,source_id,sha) for r in xlsx_rows(raw)]
        elif format=='xml':
            root=_xml(raw)
            if root.tag!='SFKB' or root.attrib!={'schema_version':'1'}:raise ValueError('Unsupported knowledge XML')
            rows=[]
            for item in root:
                if item.tag!='definition' or item.attrib or len(item)!=1 or item[0].tag!='json' or item[0].attrib or list(item[0]):raise ValueError('Unknown XML definition format')
                rows.append(json_data((item[0].text or '').encode()))
        else:raise ValueError('Unsupported definition adapter; snapshot ABT/XML uses import_snapshot')
        if not isinstance(rows,list) or len(rows)>MAX_ROWS:raise ValueError('Knowledge row bound exceeded')
        normalized=[];seen={};duplicates=[];import_ids=set()
        for row in rows:
            d=validate_definition(row,external=True)
            if d['id'] in import_ids:raise ValueError('Duplicate imported definition ID')
            import_ids.add(d['id'])
            # Association and content hash are owned by this importer, never an
            # external document's purported license or qualification claim.
            d['validation']={'state':'prohibited' if d['security']['classification'] in PROHIBITED else 'normalized','confidence':'unreviewed imported candidate','evidence':['local content SHA-256 '+sha],'hardware_qualified':False,'production_qualified':False}
            d['provenance']=[{'source_id':source_id,'revision':'sha256:'+sha,'locator':'owner-authorized local import','attribution':source['attribution'],'license':source['license'],'changes':'Normalized locally; applicability and source authenticity not established'}]
            d['rights']={'redistribution':'owner-local-only','license':source['license']}
            key=semantic_key(d)
            if key in seen:duplicates.append({'kept':seen[key],'duplicate':d['id']})
            else:seen[key]=d['id'];normalized.append(d)
        current={r['id']:r for r in self.rows};diff=[]
        for d in normalized:diff.append({'id':d['id'],'change':'added' if d['id'] not in current else 'unchanged' if semantic_key(d)==semantic_key(current[d['id']]) else 'modified','before_sha256':digest(current[d['id']]) if d['id'] in current else None,'after_sha256':digest(d)})
        return {'schema_version':1,'kind':'sfkb-import-review','source_id':source_id,'source_sha256':sha,'source_changed':source.get('content_sha256')!=sha,'definitions':normalized,'duplicates':duplicates,'conflicts':detect_conflicts(self.rows+normalized),'diff':diff,'committed':False,'production_promotion':False,'physical_execution':False}
    def _tabular(self,row,source_id,sha):
        if None in row or set(row)-{'id','title','kind','module','address','width_bytes','mask','values','type','checksum','model','platform','hardware','firmware','security','operation'}:raise ValueError('Unknown tabular columns')
        for value in row.values():
            if not isinstance(value,str) or len(value)>8192 or value.startswith(('=','@')) or re.match(r'^[+-][A-Za-z]',value):raise ValueError('Formula or unbounded tabular cell rejected')
        source=self.sources[source_id];fields=[]
        if row.get('address'):
            fields=[{'module':row['module'],'address':row['address'],'width_bytes':int(row['width_bytes']),'mask':row['mask'],'values':json_data(row['values'].encode()),'type':row.get('type') or 'enum','checksum':row.get('checksum') or 'unknown'}]
        return {'id':row['id'],'title':row['title'],'kind':row.get('kind') or 'configuration','applicability':{'manufacturers':['Ford'],'models':[row['model']] if row.get('model') else [],'platforms':[row['platform']] if row.get('platform') else [],'model_years':{'from':None,'to':None},'hardware':[row['hardware']] if row.get('hardware') else [],'firmware':[row['firmware']] if row.get('firmware') else [],'equipment':[]},'modules':[row['module']],'fields':fields,'dependencies':[],'conflicts':[],'ordering':list(range(len(fields))),'security':{'classification':row.get('security') or 'unknown','operation':row.get('operation') or 'unregistered-research-definition'},'recovery':{'classification':'unknown','qualified':False,'method':'Unqualified; review required'},'validation':{'state':'parsed','confidence':'unreviewed tabular data','evidence':[],'hardware_qualified':False,'production_qualified':False},'provenance':[{'source_id':source_id,'revision':'sha256:'+sha,'locator':'owner-authorized local import','attribution':source['attribution'],'license':source['license'],'changes':'Independent normalization'}],'rights':{'redistribution':'owner-local-only','license':source['license']}}
    def build_database(self,output,profile=None,*,deployment=False):
        if profile is not None and not isinstance(profile,dict):raise ValueError('Knowledge profile must be a context object')
        profile=profile or {};rows=[r for r in self.rows if self.deployment_eligible(r,profile)] if deployment else self.rows
        if deployment and not profile:raise ValueError('A deployment profile with exact hardware/firmware is required')
        output=Path(output)
        if output.is_symlink() or any(p.is_symlink() and str(p) not in ('/var','/tmp') for p in output.parents):raise ValueError('Symlinked database output')
        output.parent.mkdir(parents=True,exist_ok=True)
        fd,temp=tempfile.mkstemp(prefix='.sfkb-',suffix='.sqlite3',dir=output.parent);os.close(fd);db=None
        try:
            db=sqlite3.connect(temp)
            db.executescript('PRAGMA page_size=4096; PRAGMA trusted_schema=OFF; CREATE TABLE metadata(key TEXT PRIMARY KEY,value TEXT NOT NULL); CREATE TABLE definitions(id TEXT PRIMARY KEY,title TEXT NOT NULL,kind TEXT NOT NULL,state TEXT NOT NULL,body TEXT NOT NULL); CREATE TABLE fields(definition_id TEXT,module TEXT,address TEXT,mask TEXT,FOREIGN KEY(definition_id) REFERENCES definitions(id)); CREATE INDEX field_lookup ON fields(module,address); CREATE INDEX definition_title ON definitions(title);')
            meta={'schema_version':1,'kind':'sfkb-deployment' if deployment else 'sfkb-research','profile_sha256':digest(profile),'definition_count':len(rows),'physical_execution':False,'provenance_included':True}
            for key,value in meta.items():db.execute('INSERT INTO metadata VALUES(?,?)',(key,json.dumps(value,sort_keys=True)))
            for d in sorted(rows,key=lambda r:r['id']):
                body=d if not deployment else {k:d[k] for k in ('id','kind','applicability','modules','fields','dependencies','conflicts','ordering','security','recovery','provenance','rights')}
                db.execute('INSERT INTO definitions VALUES(?,?,?,?,?)',(d['id'],d['title'],d['kind'],d['validation']['state'],canonical(body).decode()))
                db.executemany('INSERT INTO fields VALUES(?,?,?,?)',[(d['id'],f['module'],f['address'],f['mask']) for f in d['fields']])
            db.commit();db.execute('VACUUM')
            if db.execute('PRAGMA integrity_check').fetchone()[0]!='ok':raise ValueError('Database integrity check failed')
            db.close()
            maximum=262144 if deployment else 16*1024*1024
            if Path(temp).stat().st_size>maximum:raise ValueError('Knowledge database exceeds release budget')
            with open(temp,'rb') as f:os.fsync(f.fileno())
            raw=Path(temp).read_bytes();os.replace(temp,output);sync_directory(output.parent)
            result={**meta,'path':str(output),'bytes':len(raw),'sha256':hashlib.sha256(raw).hexdigest(),'deployment_ready':False,'qualification':'No hardware-qualified executable definitions registered'}
            atomic_json(output.with_suffix(output.suffix+'.manifest.json'),result);return result
        finally:
            if db is not None:db.close()
            if os.path.exists(temp):os.unlink(temp)
    def plan_combination(self,definition,snapshot,context,*,simulated=False,selection=None):
        d=validate_definition(definition);policy=SharedKnowledgePolicy()
        if simulated is not True:raise ValueError('Physical configuration planning cannot register or dispatch writes')
        if d['security']['classification'] in PROHIBITED|{'unknown','authorized-key-programming'} or not policy.permitted(d['security']['classification'],mutation=False):raise ValueError('Shared security policy rejects this definition')
        if d['id'] in self.conflicted_ids or d['validation']['state'] in ('conflicting','prohibited','unsupported'):raise ValueError('Definition conflicts or is unavailable')
        match=profile_match(d,context,strict=True)
        if not match['matches']:raise ValueError('Exact hardware/firmware applicability required even for an actionable fixture plan')
        if d['dependencies'] or d['conflicts'] or d['recovery']['qualified'] is not True:raise ValueError('Complete dependency/recovery qualification required')
        selection=selection or {};result=[];working=copy.deepcopy(snapshot)
        for index in d['ordering']:
            field=d['fields'][index];key=f"{field['module']}:{field['address']}"
            if key not in working:raise ValueError('Missing original snapshot block')
            original=hex_value(working[key],field['width_bytes']);option=selection.get(str(index),field['values'][0]['id'])
            selected=next((v for v in field['values'] if v['id']==option),None)
            if selected is None:raise ValueError('Unknown field option')
            changed=policy.masked(int(original,16),int(field['mask'],16),int(selected['value'],16),field['width_bytes']*8)
            after=f'{changed:0{field["width_bytes"]*2}X}';working[key]=after
            result.append({'order':index,'module':field['module'],'address':field['address'],'mask':field['mask'],'before':original,'after':after,'preserved_unmasked_bits':True})
        return {'definition':d['id'],'changes':result,'simulated':True,'physical_execution':False,'executable':False,'reason':'Offline shared-native masked planning only; transaction authorization/dispatch remains separate'}


def normalize_apim_decoder(raw,source,*,selected_fields):
    """Inert, explicit GPL data selection. Python source is never imported/run.

    Only first-segment APIM fields with unambiguous byte/bit locations are
    accepted. No security, safety, camera, chime or remote-start field is selected.
    The immutable native operation registry still denies physical execution.
    """
    allowed={'Extended Play','Extended Play Time','Auxiliary Input','Type of Volume Knob','Fader in Sound Menu','Bass/Mid/Treble Settings','Tuner Type','DAB','HD Radio','My Temp',
             'Android Auto Projection Mode Auxiliary Input','TMC','Climate Front Zones','Smart Auto (Climate)',
             'Radio Tuner Market','Rear Climate','Climate Domain (disable climate VR on Sync 3.4, ignores legacy climate in 3.4)',
             'Fan Repeater','Temperature Repeater'}
    if not isinstance(raw,bytes) or len(raw)>1048576 or source.get('license')!='GPL-3.0-only' or not isinstance(selected_fields,list) or not selected_fields or len(set(selected_fields))!=len(selected_fields) or set(selected_fields)-allowed:raise ValueError('Reviewed APIM field and GPL license selection required')
    tree=ast.parse(raw.decode('utf-8'))
    if sum(1 for _ in ast.walk(tree))>100000:raise ValueError('APIM syntax node bound exceeded')
    selected=set(selected_fields);found=set();rows=[]
    for cls in tree.body:
        if not isinstance(cls,ast.ClassDef) or cls.name!='Fields':continue
        for assignment in cls.body:
            if not isinstance(assignment,ast.Assign) or len(assignment.targets)!=1 or not isinstance(assignment.targets[0],ast.Name) or not re.fullmatch(r'de0[0-3]',assignment.targets[0].id) or not isinstance(assignment.value,ast.List):continue
            block=int(assignment.targets[0].id[2:],16)+1
            for node in assignment.value.elts:
                if not isinstance(node,ast.Dict):continue
                names=[v for k,v in zip(node.keys,node.values) if isinstance(k,ast.Constant) and k.value=='name']
                if len(names)!=1 or not isinstance(names[0],ast.Constant) or names[0].value not in selected:continue
                field=ast.literal_eval(node);name=field['name']
                if name in found or field.get('type')!='mask':raise ValueError('Ambiguous APIM field')
                byte,bit,size=(field.get(k) for k in ('byte','bit','size'))
                if any(type(v) is not int for v in (byte,bit,size)) or not 0<=byte<5 or not 0<=bit<8 or not 1<=size<=4 or bit+size>8 or field.get('items')!=2**size:raise ValueError('Unsupported APIM field position')
                shift=48-(byte*8+bit+size);mask=((1<<size)-1)<<shift
                options=[{'id':short(field[str(n)],80),'value':f'{n<<shift:012X}'} for n in range(2**size)]
                identity='apim.'+re.sub(r'[^a-z0-9]+','_',name.lower()).strip('_')
                row={'id':identity,'title':name,'kind':'configuration','description':'Read-only research interpretation. Exact APIM hardware, firmware and equipment applicability remain unverified; no physical write is enabled.',
                     'applicability':{'manufacturers':['Ford','Lincoln'],'models':[],'platforms':[],'model_years':{'from':None,'to':None},'hardware':[],'firmware':[],'equipment':[]},
                     'modules':['APIM'],'fields':[{'module':'APIM','address':f'7D0-{block:02X}-01','width_bytes':6,'mask':f'{mask:012X}','values':options,'type':'enum','checksum':'ford-apim-additive-8bit','prerequisites':['Exact installed hardware and firmware applicability must be established'],'postconditions':['No physical execution available']}],
                     'dependencies':[],'conflicts':[],'ordering':[0],'security':{'classification':'infotainment','operation':'unregistered-research-configuration'},
                     'recovery':{'classification':'unknown','qualified':False,'method':'Current configuration and independent recovery are not qualified'},
                     'validation':{'state':'normalized','confidence':'Single GPL community source; not hardware or simulator qualified','evidence':['Pinned literal field location and options only'] ,'hardware_qualified':False,'production_qualified':False},
                     'provenance':[{'source_id':source['id'],'revision':source['revision'],'locator':'src/statics.py#Fields.'+assignment.targets[0].id+':'+name,'attribution':source['attribution'],'license':'GPL-3.0-only','changes':'Selected literal definitions normalized to six-byte first-segment masks; execution and applicability gates added'}],
                     'rights':{'redistribution':'allowed-under-license','license':'GPL-3.0-only'}}
                rows.append(validate_definition(row));found.add(name)
    if found!=selected:raise ValueError('Selected APIM fields missing from pinned source')
    return sorted(rows,key=lambda d:d['id'])

def normalize_obdb(document,source,*,signal_ids):
    """Normalize explicitly selected licensed read metadata; never register I/O.

    No network is used. Source ownership, the license grant and applicability
    still need review independently of the local import authorization.
    """
    if not isinstance(source,dict) or source.get('license')!='CC-BY-SA-4.0' or not isinstance(source.get('vehicle'),dict) or set(source['vehicle'])!={'manufacturer','model'}:raise ValueError('Reviewed OBDb license and vehicle association required')
    vehicle=source['vehicle']
    if vehicle['manufacturer'] not in ('Ford','Lincoln'):raise ValueError('Unsupported source manufacturer')
    short(vehicle['model'],100)
    if not isinstance(signal_ids,list) or not 1<=len(signal_ids)<=256 or any(not isinstance(x,str) or not re.fullmatch(r'[A-Za-z0-9_]{1,100}',x) for x in signal_ids) or len(set(signal_ids))!=len(signal_ids):raise ValueError('An explicit bounded unique signal selection is required')
    if not isinstance(document,dict) or not isinstance(document.get('commands'),list) or len(document['commands'])>2048:raise ValueError('Bounded OBDb commands required')
    selected=set(signal_ids);found=set();rows=[];count=0
    modules={'720':'IPC','726':'BCM','7E0':'PCM','7E1':'TCM'}
    for command in document['commands']:
        if not isinstance(command,dict) or not isinstance(command.get('signals'),list) or len(command['signals'])>256:raise ValueError('Bounded OBDb signals required')
        count+=len(command['signals'])
        if count>MAX_ROWS:raise ValueError('OBDb signal count bound exceeded')
        for signal in command['signals']:
            if not isinstance(signal,dict) or not isinstance(signal.get('id'),str):raise ValueError('Malformed OBDb signal')
            if signal.get('id') not in selected:continue
            signal_id=signal['id']
            if signal_id in found:raise ValueError('Duplicate selected upstream signal ID')
            found.add(signal_id)
            if re.search(r'(?:^|_)(?:VIN|ODO|ODOMETER|PATS|KEY|IMMO|IMMOBILIZER|SECURITY)(?:_|$)',signal_id):raise ValueError('Private/security metadata outside curated adapter scope')
            request=command.get('hdr');response=command.get('rax');cmd=command.get('cmd')
            if not isinstance(request,str) or request not in modules or not isinstance(response,str) or not re.fullmatch(r'[0-9A-F]{3}',response) or not isinstance(cmd,dict) or len(cmd)!=1 or '22' not in cmd or not isinstance(cmd['22'],str) or not re.fullmatch(r'[0-9A-F]{4}',cmd['22']) or cmd['22'].startswith('F18') or cmd['22']=='F190':raise ValueError('Explicit permitted read identity and response required')
            fmt=signal.get('fmt')
            if not isinstance(fmt,dict) or set(fmt)-{'len','bix','min','max','mul','div','add','unit','sign','nullmin','nullmax'} or not {'len','max','unit'}<=set(fmt):raise ValueError('Unsupported upstream format; maps/expressions require separate review')
            constraints={'year_filter':copy.deepcopy(command.get('filter',{})),'debug_year_filter':copy.deepcopy(command.get('dbgfilter',{})),'debug_only':command.get('dbg',False)};_source_constraints(constraints)
            if constraints['debug_only']:raise ValueError('Debug-only signal is not an ordinary curated definition')
            app={'manufacturers':[vehicle['manufacturer']],'models':[vehicle['model']],'platforms':[],'model_years':{'from':constraints['year_filter'].get('from'),'to':constraints['year_filter'].get('to')},'hardware':[],'firmware':[],'equipment':[]}
            # An explicit disjoint year list is retained as source evidence. A
            # broad interval alone must never silently assert exact coverage.
            outfmt={'bits':fmt['len'],'bit_offset':fmt.get('bix',0),'scale_numerator':fmt.get('mul',1),'scale_denominator':fmt.get('div',1),'add':fmt.get('add',0),'minimum':fmt.get('min',0),'maximum':fmt['max'],'unit':fmt['unit'],'signed':fmt.get('sign',False)}
            for original,target in (('nullmin','null_minimum'),('nullmax','null_maximum')):
                if original in fmt:outfmt[target]=fmt[original]
            row={'id':'obdb.'+signal_id.lower(),'title':signal.get('name',signal_id),'kind':'pid','applicability':app,'modules':[modules[request]],'fields':[],'dependencies':[],'conflicts':[],'ordering':[],
                'security':{'classification':'read-only','operation':'unregistered-research-pid'},'recovery':{'classification':'not-applicable','qualified':False,'method':'No physical request or recovery operation enabled'},
                'validation':{'state':'normalized','confidence':'Single licensed community source; applicability and transport unqualified','evidence':['Pinned upstream metadata only; no hardware receipts'],'hardware_qualified':False,'production_qualified':False},
                'provenance':[{'source_id':source['id'],'revision':source.get('revision','owner-local-unpinned'),'locator':'signalsets/v3/default.json#'+signal_id,'attribution':source['attribution'],'license':source['license'],'changes':'Selected scalar read metadata independently normalized; source filters and null/signed semantics retained; no execution qualification'}],
                'rights':{'redistribution':'allowed-under-license','license':source['license']},'read':{'module':modules[request],'request_id':request,'response_id':response,'service':'22','identifier':cmd['22'],'network':'unqualified','protocol':'UDS read-data identifier (research only)','format':outfmt,'source_constraints':constraints},
                'notes':['Source year/debug filters are evidence only. No discovery, safety signal or transport is qualified by this record.']}
            rows.append(validate_definition(row,external=True))
    if found!=selected:raise ValueError('Requested upstream signal unavailable; no silent substitution')
    return rows


def xlsx_rows(raw):
    """Minimal single-sheet OOXML adapter, no formulas/macros/external links."""
    if len(raw)>MAX_BYTES:raise ValueError('XLSX archive limit exceeded')
    try:archive=zipfile.ZipFile(io.BytesIO(raw))
    except zipfile.BadZipFile as exc:raise ValueError('Invalid XLSX archive') from exc
    with archive:
        members=archive.infolist()
        if len(members)>64 or len({m.filename for m in members})!=len(members):raise ValueError('XLSX member count/duplicates rejected')
        total=0;blobs={}
        for item in members:
            path=PurePosixPath(item.filename)
            if path.is_absolute() or '..' in path.parts or '\\' in item.filename or item.file_size>MAX_BYTES or item.flag_bits&1 or stat.S_ISLNK(item.external_attr>>16):raise ValueError('Unsafe XLSX entry')
            lower=item.filename.lower()
            if any(s in lower for s in ('vbaproject','externallinks','embeddings')) or lower.endswith('.bin'):raise ValueError('Active XLSX content rejected')
            total+=item.file_size
            if total>8*1024*1024 or item.file_size>max(1024,item.compress_size*200):raise ValueError('XLSX expansion bound exceeded')
            if not item.is_dir():
                data=archive.read(item)
                if len(data)!=item.file_size:raise ValueError('XLSX size mismatch')
                if item.filename.endswith('.rels'):
                    rels=_xml(data)
                    if any(e.get('TargetMode')=='External' for e in rels):raise ValueError('External XLSX relationship rejected')
                blobs[item.filename]=data
        sheet=blobs.get('xl/worksheets/sheet1.xml')
        if sheet is None or any(n.startswith('xl/worksheets/sheet') and n!='xl/worksheets/sheet1.xml' for n in blobs):raise ValueError('Exactly one worksheet is supported')
        ns='{http://schemas.openxmlformats.org/spreadsheetml/2006/main}'
        strings=[]
        if 'xl/sharedStrings.xml' in blobs:
            strings=[''.join(n.itertext()) for n in _xml(blobs['xl/sharedStrings.xml'])]
            if len(strings)>16384:raise ValueError('XLSX string count exceeded')
        rows=[]
        for row in _xml(sheet).iter(ns+'row'):
            if len(rows)>MAX_ROWS:raise ValueError('XLSX row count exceeded')
            values={}
            for cell in row:
                if cell.tag!=ns+'c' or cell.find(ns+'f') is not None:raise ValueError('Formula or invalid cell rejected')
                ref=cell.get('r','');match=re.fullmatch(r'([A-Z]{1,2})[1-9][0-9]{0,6}',ref)
                if not match:raise ValueError('Invalid cell address')
                column=0
                for ch in match[1]:column=column*26+ord(ch)-64
                if column>32 or column in values:raise ValueError('XLSX column bound/duplicate rejected')
                kind=cell.get('t','n');text=cell.findtext(ns+'v','')
                if kind=='s':
                    if not text.isdigit() or int(text)>=len(strings):raise ValueError('Invalid shared string index')
                    text=strings[int(text)]
                elif kind=='inlineStr':text=''.join(cell.find(ns+'is').itertext()) if cell.find(ns+'is') is not None else ''
                elif kind not in ('n','str','b'):raise ValueError('Unsupported XLSX cell type')
                values[column]=text
            rows.append([values.get(i,'') for i in range(1,max(values,default=0)+1)])
        if not rows or not rows[0] or len(set(rows[0]))!=len(rows[0]):raise ValueError('XLSX header invalid')
        header=rows[0]
        if any(len(row)>len(header) for row in rows[1:]):raise ValueError('XLSX row wider than header')
        return [dict(zip(header,row+['']*(len(header)-len(row)))) for row in rows[1:]]


def import_snapshot(path,format,*,expected_vin=None,authorized=False,checksum_profile=None):
    if authorized is not True:raise ValueError('Owner authorization required for configuration snapshots')
    raw=bounded_file(path,1048576);blocks={};vin_associated=False
    if format in ('motorcraft-xml','xml','ford-asbuilt'):
        if expected_vin is None:raise ValueError('Expected VIN association required for factory XML')
        from .asbuilt import parse
        parsed=parse(path,expected_vin);blocks=parsed['blocks'];vin_associated=True
    elif format in ('abt','forscan-abt'):
        for line in raw.decode('utf-8-sig').splitlines():
            line=line.strip()
            if not line or line.startswith(';'):continue
            compact=re.sub(r'\s+','',line).upper()
            m=re.fullmatch(r'([0-9A-F]{3})G([0-9A-F])G([0-9A-F])((?:[0-9A-F]{2}){2,6})',compact)
            if m:label=f'{m[1]}-{int(m[2],16):02X}-{int(m[3],16):02X}';value=m[4]
            else:
                m=re.fullmatch(r'([0-9A-F]{3})([0-9A-F]{2})([0-9A-F]{2})((?:[0-9A-F]{2}){2,6})',compact)
                if not m:
                    m=re.fullmatch(r'([0-9A-F]{3})-([0-9A-F]{2})-([0-9A-F]{2})((?:[0-9A-F]{2}){2,6})',compact)
                if not m:raise ValueError('Unsupported ABT line; no wildcard guessing or checksum repair')
                label=f'{m[1]}-{m[2]}-{m[3]}';value=m[4]
            if label in blocks or len(blocks)>=4096:raise ValueError('Duplicate or excessive snapshot blocks')
            blocks[label]=value
        if not blocks:raise ValueError('No snapshot blocks')
    elif format=='json':
        data=json_data(raw)
        if not isinstance(data,dict) or set(data)!={'schema_version','blocks'} or data['schema_version']!=1 or not isinstance(data['blocks'],dict) or not 1<=len(data['blocks'])<=4096:raise ValueError('Unsupported snapshot schema')
        blocks={address(k):hex_value(v) for k,v in data['blocks'].items()}
        if len(blocks)!=len(data['blocks']):raise ValueError('Duplicate normalized snapshot address')
    else:raise ValueError('Unsupported snapshot adapter')
    if checksum_profile is not None:
        if checksum_profile!='ford-apim-additive-8bit':raise ValueError('Unknown checksum profile')
        for label,value in blocks.items():
            if not label.startswith('7D0-'):raise ValueError('Checksum profile is APIM-specific')
            payload=bytes.fromhex(value)
            if len(payload)<2 or apim_checksum(label,payload[:-1])!=payload[-1]:raise ValueError('Snapshot checksum mismatch')
    return {'schema_version':1,'kind':'sfkb-owner-snapshot','blocks':blocks,'source_sha256':hashlib.sha256(raw).hexdigest(),'vin_associated':vin_associated,'vin_retained':False,'checksum_validation':checksum_profile or 'unqualified; syntax only','physical_execution':False,'restoration_available':False}


def compare_snapshots(left,right):
    def blocks(value):
        if isinstance(value,dict) and 'blocks' in value:value=value['blocks']
        if not isinstance(value,dict) or len(value)>4096:raise ValueError('Snapshot block bound exceeded')
        result={address(k):hex_value(v) for k,v in value.items()}
        if len(result)!=len(value):raise ValueError('Duplicate normalized snapshot address')
        return result
    l,r=blocks(left),blocks(right);changes=[]
    for key in sorted(l.keys()|r.keys()):
        before,after=l.get(key),r.get(key)
        if before==after:continue
        xor=f'{int(before,16)^int(after,16):0{len(before)}X}' if before is not None and after is not None and len(before)==len(after) else None
        changes.append({'address':key,'before':before,'after':after,'different_bits':xor,'interpretation':'Candidate correlation only; no causal feature or safe restoration inferred'})
    return {'kind':'sfkb-offline-bitwise-comparison','changes':changes,'physical_execution':False,'restoration_available':False}


def verify_database(path,manifest):
    """Authenticate bytes against a previously trusted manifest before SQLite opens.

    A hash imported alongside an untrusted database is not an authority root.
    This helper makes no trust/promotion claim and executes no imported SQL.
    """
    if not isinstance(manifest,dict) or manifest.get('schema_version')!=1 or manifest.get('kind') not in ('sfkb-research','sfkb-deployment') or not re.fullmatch('[0-9a-f]{64}',manifest.get('sha256','')):raise ValueError('Trusted database manifest required')
    maximum=262144 if manifest['kind']=='sfkb-deployment' else 16*1024*1024
    raw=bounded_file(path,maximum)
    if len(raw)!=manifest.get('bytes') or hashlib.sha256(raw).hexdigest()!=manifest['sha256']:raise ValueError('Knowledge database integrity mismatch')
    # SQLite files are treated as untrusted even after a content hash. Use a
    # private copy, readonly immutable connection, disabled schema trust and a
    # strict allowlist schema before any data query. No extension loading.
    with tempfile.TemporaryDirectory(prefix='sfkb-verify-') as folder:
        copy_path=Path(folder)/'database.sqlite3';copy_path.write_bytes(raw)
        db=sqlite3.connect(copy_path.as_uri()+'?mode=ro&immutable=1',uri=True)
        try:
            db.execute('PRAGMA trusted_schema=OFF')
            work=[0]
            def bounded_query():
                work[0]+=1
                return int(work[0]>10000)
            db.set_progress_handler(bounded_query,1000)
            schema=db.execute("SELECT type,name FROM sqlite_master WHERE name NOT LIKE 'sqlite_%'").fetchall()
            if set(schema)!={('table','metadata'),('table','definitions'),('table','fields'),('index','field_lookup'),('index','definition_title')}:raise ValueError('Unexpected database schema objects')
            expected_sql={
                'metadata':'CREATE TABLE metadata(key TEXT PRIMARY KEY,value TEXT NOT NULL)',
                'definitions':'CREATE TABLE definitions(id TEXT PRIMARY KEY,title TEXT NOT NULL,kind TEXT NOT NULL,state TEXT NOT NULL,body TEXT NOT NULL)',
                'fields':'CREATE TABLE fields(definition_id TEXT,module TEXT,address TEXT,mask TEXT,FOREIGN KEY(definition_id) REFERENCES definitions(id))',
                'field_lookup':'CREATE INDEX field_lookup ON fields(module,address)',
                'definition_title':'CREATE INDEX definition_title ON definitions(title)'}
            for name,sql in db.execute("SELECT name,sql FROM sqlite_master WHERE name NOT LIKE 'sqlite_%'"):
                if sql!=expected_sql[name]:raise ValueError('Knowledge schema does not match the versioned safe schema')
            if db.execute('PRAGMA integrity_check').fetchone()[0]!='ok':raise ValueError('Database integrity check failed')
            raw_metadata=db.execute('SELECT key,value FROM metadata LIMIT 65').fetchall()
            if len(raw_metadata)>64 or any(not isinstance(k,str) or not isinstance(v,str) or len(k)>100 or len(v)>2048 for k,v in raw_metadata):raise ValueError('Knowledge metadata bound exceeded')
            metadata={k:json_data(v) for k,v in raw_metadata}
            if metadata.get('physical_execution') is not False:raise ValueError('Database execution claims rejected')
            if metadata.get('schema_version')!=1 or metadata.get('kind')!=manifest['kind'] or metadata.get('profile_sha256')!=manifest.get('profile_sha256') or db.execute('SELECT COUNT(*) FROM definitions').fetchone()[0]!=manifest.get('definition_count'):raise ValueError('Knowledge metadata mismatch')
        finally:db.close()
    return {'verified':True,'schema_version':1,'sha256':manifest['sha256'],'bytes':len(raw),'physical_execution':False}


def plan_database_transition(current_path,current_manifest,next_path,next_manifest,*,rollback=False):
    current=verify_database(current_path,current_manifest);target=verify_database(next_path,next_manifest)
    if current_manifest['kind']!=next_manifest['kind'] or current_manifest.get('profile_sha256')!=next_manifest.get('profile_sha256'):raise ValueError('Database target profile mismatch')
    return {'kind':'sfkb-database-rollback-plan' if rollback else 'sfkb-database-update-plan','from_sha256':current['sha256'],'to_sha256':target['sha256'],'preserve_previous':True,'changed':current['sha256']!=target['sha256'],'executable':False,'physical_execution':False,'reason':'Integrity-checked offline plan; native transaction/storage authorization and target adapter remain mandatory'}
