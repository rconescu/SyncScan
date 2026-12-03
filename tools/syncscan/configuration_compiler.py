"""Offline feature compilation and receipt verification. No transport or executor.

Plans are inert data. Native immutable policy, target identity, per-command
vehicle-state enforcement and durable transaction authorization remain mandatory
at any future executor. Current actionable plans are synthetic fixtures only.
"""
import copy
import re

from .knowledge import (KnowledgeBase, SharedKnowledgePolicy, PROHIBITED,
                        canonical, digest, hex_value, module_name, profile_match,
                        short, validate_definition, apim_checksum)

MAX_FEATURES=32
MAX_BLOCKS=64
PROFILE_KEYS={'manufacturer','model','platform','year','hardware','firmware','equipment','modules','vehicle_profile'}


def _context(context):
    if not isinstance(context,dict) or set(context)-PROFILE_KEYS:raise ValueError('Explicit bounded target context required')
    value=copy.deepcopy(context)
    for key in ('manufacturer','model','platform','hardware','firmware'):
        value[key]=short(value.get(key),100)
    if type(value.get('year')) is not int or not 1900<=value['year']<=2100:raise ValueError('Target year required')
    equipment=value.get('equipment')
    if not isinstance(equipment,list) or len(equipment)>64:raise ValueError('Equipment evidence required')
    value['equipment']=sorted(set(short(item,100) for item in equipment))
    modules=value.get('modules',{})
    if not isinstance(modules,dict) or len(modules)>64:raise ValueError('Module identity evidence required')
    normalized={}
    for module,identity in modules.items():
        if not isinstance(identity,dict) or not {'hardware','firmware'}<=set(identity) or set(identity)-{'hardware','firmware','identity_sha256'}:raise ValueError('Exact module hardware and firmware required')
        name=module_name(module)
        if name in normalized:raise ValueError('Duplicate normalized module identity')
        normalized[name]={k:short(identity[k],100) for k in identity}
        if 'identity_sha256' in normalized[name] and not re.fullmatch('[a-f0-9]{64}',normalized[name]['identity_sha256']):raise ValueError('A verified opaque module identity hash is required')
    value['modules']=normalized
    if 'vehicle_profile' in value:
        if not isinstance(value['vehicle_profile'],str) or not re.fullmatch('[A-Za-z0-9_-]{1,64}',value['vehicle_profile']):raise ValueError('Opaque profile reference required')
    return value


def additive_checksum(label,payload):
    """Compatibility alias for the shared APIM offline file-format helper."""
    return apim_checksum(label,payload)


def _valid_checksum(label,raw,profile):
    if profile=='not-applicable':return
    if profile!='ford-apim-additive-8bit' or len(raw)<2 or additive_checksum(label,raw[:-1])!=raw[-1]:raise ValueError('Original checksum missing, unknown or invalid')


def _finish_checksum(label,value,width,profile):
    if profile=='not-applicable':return value
    raw=value.to_bytes(width,'big')
    return (value&~255)|additive_checksum(label,raw[:-1])


def _seal(body):
    return {**body,'plan_id':digest(body)}


def _plan(plan):
    if not isinstance(plan,dict) or len(canonical(plan))>128*1024:raise ValueError('Bounded plan required')
    body={k:v for k,v in plan.items() if k!='plan_id'}
    if plan.get('plan_id')!=digest(body) or body.get('schema_version')!=1 or body.get('physical_execution') is not False or body.get('executable') is not False or body.get('simulated') is not True:raise ValueError('Plan integrity or execution boundary failed')
    return body


def _value(field,choice):
    mask=int(field['mask'],16)
    if field['type']=='numeric':
        if type(choice) is not int or not field['minimum']<=choice<=field['maximum'] :raise ValueError('Numeric feature is outside its validated integer range')
        shift=(mask&-mask).bit_length()-1;packed=mask>>shift
        if packed&(packed+1):raise ValueError('Numeric encoding requires a contiguous mask')
        bits=packed.bit_length()
        if field['minimum']<0:
            if not -(1<<(bits-1))<=choice<(1<<(bits-1)):raise ValueError('Signed numeric value exceeds its mask')
            choice &= packed
        elif choice>packed:raise ValueError('Numeric encoding exceeds its mask')
        return choice<<shift
    if field['type']=='boolean':
        if type(choice) is not bool:raise ValueError('Boolean feature requires a Boolean value')
        candidates=('enabled','true','on') if choice else ('disabled','false','off')
        matches=[v for v in field['values'] if v['id'] in candidates]
        if len(matches)!=1:raise ValueError('Boolean encoding is ambiguous')
        return int(matches[0]['value'],16)
    if not isinstance(choice,str):raise ValueError('Enumerated feature requires an exact option identifier')
    selected=next((v for v in field['values'] if v['id']==choice),None)
    if selected is None:raise ValueError('Unknown enumerated option')
    return int(selected['value'],16)


class ConfigurationCompiler:
    def __init__(self,knowledge=None):
        self.knowledge=knowledge or KnowledgeBase(include_fixtures=True)
        self.policy=SharedKnowledgePolicy()

    def compile_plan(self,selections,snapshot,context,*,simulated=False,satisfied_dependencies=(),verified_prerequisites=()):
        if simulated is not True:raise ValueError('No physical configuration executor is registered')
        if not self.policy.operation_allowed('fixture-multimodule',1):raise ValueError('Immutable native registry rejects fixture planning')
        context=_context(context)
        if context['manufacturer']!='Synthetic':raise ValueError('Real configuration definitions remain unqualified for actionable planning')
        if not isinstance(selections,dict) or not 1<=len(selections)<=MAX_FEATURES or not isinstance(snapshot,dict) or len(snapshot)>MAX_BLOCKS:raise ValueError('Bounded feature selections and original snapshot required')
        if not isinstance(satisfied_dependencies,(list,tuple)) or len(satisfied_dependencies)>64:raise ValueError('Bounded dependency evidence required')
        satisfied=set(short(d,80) for d in satisfied_dependencies)
        if not isinstance(verified_prerequisites,(list,tuple)) or len(verified_prerequisites)>64:raise ValueError('Bounded prerequisite evidence required')
        prerequisites=set(short(d,200) for d in verified_prerequisites)
        by_id={d['id']:d for d in self.knowledge.definitions()};selected={};order=[];visiting=set()
        for identity,choice in selections.items():
            if identity not in by_id:raise ValueError('Unknown feature definition')
            d=validate_definition(by_id[identity])
            if d['kind'] not in ('configuration','combination') or not d['fields']:raise ValueError('Definition has no narrowly scoped configuration fields')
            if d['security']['classification'] in PROHIBITED|{'unknown','authorized-key-programming'} or not self.policy.permitted(d['security']['classification'],mutation=True,qualified=True):raise ValueError('Immutable security policy rejects definition')
            if d['security']['operation'] not in ('synthetic-knowledge-plan','fixture-multimodule'):raise ValueError('Unregistered configuration planning operation')
            if d['id'] in self.knowledge.conflicted_ids or d['validation']['state'] in ('unsupported','conflicting','prohibited'):raise ValueError('Definition is unavailable or conflicted')
            if not profile_match(d,context,strict=True)['matches'] or d['applicability']['manufacturers']!=['Synthetic']:raise ValueError('Exact fixture hardware/firmware and equipment applicability required')
            if d['recovery']['qualified'] is not True or d['recovery']['classification'] not in ('reversible','conditionally-reversible'):raise ValueError('Qualified scoped recovery is required')
            if not isinstance(choice,dict) or set(choice)!={str(i) for i in range(len(d['fields']))}:raise ValueError('Every affected field requires an explicit selection')
            if set(d['conflicts'])&(set(selections)|satisfied):raise ValueError('Selected feature conflict')
            if not set(d['modules'])<=set(context['modules']):raise ValueError('Every affected module identity must be observed')
            selected[identity]=d
        def visit(identity):
            if identity in order:return
            if identity in visiting:raise ValueError('Configuration dependency cycle')
            visiting.add(identity)
            for dep in selected[identity]['dependencies']:
                if dep in selected:
                    if any(value is False for value in selections[dep].values()):raise ValueError('Disabled feature cannot satisfy a dependency')
                    visit(dep)
                elif dep not in satisfied:raise ValueError('Missing feature dependency')
            visiting.remove(identity);order.append(identity)
        for identity in selections:visit(identity)
        working={};owned={};widths={};checksums={};originals={};steps=[]
        for identity in order:
            d=selected[identity]
            for index in d['ordering']:
                field=d['fields'][index];key=field['module']+':'+field['address'];mask=int(field['mask'],16);width=field['width_bytes']
                if not set(field.get('prerequisites',[]))<=prerequisites:raise ValueError('Field prerequisites are not verified')
                if field.get('reset','none') not in ('none','not-required'):raise ValueError('Required reset adapter is unqualified')
                if key not in snapshot:raise ValueError('Missing exact original configuration block')
                original=hex_value(snapshot[key],width);raw=bytes.fromhex(original)
                _valid_checksum(field['address'],raw,field['checksum'])
                if field['checksum']=='ford-apim-additive-8bit' and mask&255:raise ValueError('Feature mask cannot overwrite the derived checksum byte')
                if key in widths and (widths[key]!=width or checksums[key]!=field['checksum']):raise ValueError('Inconsistent block representation')
                if owned.get(key,0)&mask:raise ValueError('Overlapping configuration ownership')
                owned[key]=owned.get(key,0)|mask;widths[key]=width;checksums[key]=field['checksum'];originals[key]=original
                working[key]=self.policy.masked(working.get(key,int(original,16)),mask,_value(field,selections[identity][str(index)]),width*8)
                steps.append({'feature':identity,'field':index,'module':field['module'],'address':field['address'],'mask':field['mask'],'requires_fresh_park_before_command':True,'postconditions':field.get('postconditions',[])})
                if len(steps)>64:raise ValueError('Configuration transaction field budget exceeded')
        changes=[]
        for key,value in working.items():
            module,label=key.split(':');value=_finish_checksum(label,value,widths[key],checksums[key]);after=f'{value:0{widths[key]*2}X}'
            if after!=originals[key]:changes.append({'module':module,'address':label,'before':originals[key],'after':after,'mask':f'{owned[key]:0{widths[key]*2}X}','checksum':checksums[key],'module_identity':context['modules'][module]})
        body={'schema_version':1,'kind':'offline-configuration-plan','context':context,'context_sha256':digest(context),'selected_definitions':{i:digest(selected[i]) for i in order},'selections':copy.deepcopy(selections),'satisfied_dependencies':sorted(satisfied),'verified_prerequisites':sorted(prerequisites),'original_blocks':originals,'feature_order':order,'steps':steps,'changes':changes,'simulated':True,'physical_execution':False,'executable':False,'transaction_required':True,'qualification':'Synthetic shared-native masked planning; not authorization or a durable mutation journal'}
        return _seal(body)

    def _checked_configuration(self,plan):
        body=_plan(plan)
        if body.get('kind')!='offline-configuration-plan':raise ValueError('Configuration plan required')
        try:expected=self.compile_plan(body['selections'],body['original_blocks'],body['context'],simulated=True,satisfied_dependencies=body['satisfied_dependencies'],verified_prerequisites=body['verified_prerequisites'])
        except (KeyError,TypeError) as error:raise ValueError('Incomplete configuration plan') from error
        if plan!=expected:raise ValueError('Configuration plan no longer matches trusted definitions')
        return body

    def verify_readback(self,plan,snapshot,context,*,prior_faults=(),current_faults=(),verified_postconditions=()):
        body=self._checked_configuration(plan)
        if digest(_context(context))!=body['context_sha256']:raise ValueError('Vehicle/module hardware or firmware changed')
        if not isinstance(snapshot,dict) or len(snapshot)>MAX_BLOCKS:raise ValueError('Bounded readback required')
        for codes in (prior_faults,current_faults):
            if not isinstance(codes,(list,tuple)) or len(codes)>64 or any(not isinstance(c,str) or not re.fullmatch('[PBCU][0-3][0-9A-F]{3}',c) for c in codes):raise ValueError('Bounded diagnostic fault evidence required')
        mismatches=[c['module']+':'+c['address'] for c in body['changes'] if snapshot.get(c['module']+':'+c['address'])!=c['after']]
        faults=sorted(set(current_faults)-set(prior_faults))
        if not isinstance(verified_postconditions,(list,tuple)) or len(verified_postconditions)>64:raise ValueError('Bounded postcondition evidence required')
        pending=sorted({item for step in body['steps'] for item in step['postconditions']}-set(short(item,200) for item in verified_postconditions))
        return {'plan_id':plan['plan_id'],'verified':not mismatches and not faults and not pending,'readback_mismatches':mismatches,'new_faults':faults,'pending_postconditions':pending,'recovery_required':bool(mismatches or faults or pending),'automatic_retry':False,'physical_execution':False}

    def scoped_undo(self,plan,snapshot,context):
        body=self._checked_configuration(plan);context=_context(context)
        if digest(context)!=body['context_sha256']:raise ValueError('Target identity, equipment or firmware changed; reconcile first')
        if not isinstance(snapshot,dict) or len(snapshot)>MAX_BLOCKS:raise ValueError('Bounded current snapshot required')
        states=[];changes=[]
        for change in body['changes']:
            key=change['module']+':'+change['address'];width=len(change['before'])//2
            if key not in snapshot:raise ValueError('Missing current block; no blind Undo')
            current=hex_value(snapshot[key],width);_valid_checksum(change['address'],bytes.fromhex(current),change['checksum'])
            mask=int(change['mask'],16);value=int(current,16);before=int(change['before'],16);after=int(change['after'],16)
            if value&mask==before&mask:states.append('before');continue
            if value&mask!=after&mask:raise ValueError('Intervening change to an owned field; scoped Undo refused')
            states.append('after');restored=self.policy.masked(value,mask,before&mask,width*8)
            restored=_finish_checksum(change['address'],restored,width,change['checksum'])
            changes.append({**change,'before':current,'after':f'{restored:0{width*2}X}'})
        if 'before' in states and 'after' in states:raise ValueError('Partial previous restoration requires reconciliation')
        return _seal({'schema_version':1,'kind':'offline-scoped-undo-plan','recovery_of':plan['plan_id'],'context':context,'context_sha256':digest(context),'changes':changes,'status':'already-restored' if not changes else 'planned','simulated':True,'physical_execution':False,'executable':False,'transaction_required':True,'automatic_retry':False})


class ServiceFramework:
    """Validate explicit procedure contracts and verify completed receipts only.

    There is no command dispatch, sleep, script evaluation or retry facility.
    Names of community procedures cannot create an implementation.
    """
    STEP_KINDS=frozenset(('observe','prerequisite','synthetic-action','verify'))
    def __init__(self):self.policy=SharedKnowledgePolicy()
    def plan(self,procedure,context,conditions,*,simulated=False):
        if simulated is not True or not isinstance(procedure,dict) or set(procedure)!={'id','applicability','prerequisites','steps','recovery','security'}:raise ValueError('Explicit synthetic service contract required')
        if not isinstance(conditions,dict) or conditions.get('park') is not True or conditions.get('stationary') is not True or conditions.get('fresh') is not True:raise ValueError('Fresh Park and stationary state required')
        context=_context(context)
        if context['manufacturer']!='Synthetic' or not self.policy.operation_allowed('synthetic-service',1):raise ValueError('No physical service executor registered')
        security=procedure['security']
        if security!={'classification':'service','operation':'synthetic-service'} or not self.policy.permitted('service',mutation=True,qualified=True):raise ValueError('Immutable security policy rejects service')
        short(procedure['id'],80)
        if _context(procedure['applicability'])!=context:raise ValueError('Exact service applicability evidence required')
        prerequisites=procedure['prerequisites']
        if not isinstance(prerequisites,dict) or len(prerequisites)>16 or any(k not in conditions or canonical(conditions[k])!=canonical(v) for k,v in prerequisites.items()):raise ValueError('Service prerequisites are not satisfied')
        if set(conditions)-{'park','stationary','fresh'}-set(prerequisites) or len(canonical(conditions))>2048:raise ValueError('Unexpected service operating-state fields')
        if not isinstance(procedure['steps'],list) or not 1<=len(procedure['steps'])<=32:raise ValueError('Bounded explicit service steps required')
        seen=set()
        for step in procedure['steps']:
            if not isinstance(step,dict) or set(step)!={'id','kind','operation','expected','timeout_ticks'} or step['kind'] not in self.STEP_KINDS:raise ValueError('Unsupported service step')
            identity=short(step['id'],80)
            if identity in seen:raise ValueError('Duplicate service step')
            seen.add(identity)
            if not isinstance(step['expected'],dict) or not step['expected'] or len(step['expected'])>16 or len(canonical(step['expected']))>2048:raise ValueError('Bounded explicit expected response required')
            if type(step['timeout_ticks']) is not int or not 1<=step['timeout_ticks']<=1000:raise ValueError('Bounded service deadline required')
            if step['operation'] not in ('fixture-indicator-observation','fixture-indicator-action','fixture-indicator-verification'):raise ValueError('Unregistered service operation')
        if procedure['steps'][-1]['kind']!='verify':raise ValueError('A service requires an explicit final verification step')
        if procedure['recovery'] not in ('not-reversible','fixture-readback-reconciliation'):raise ValueError('Explicit recovery behavior required')
        return _seal({'schema_version':1,'kind':'offline-service-plan','procedure':copy.deepcopy(procedure),'context':context,'initial_conditions':copy.deepcopy(conditions),'context_sha256':digest(context),'simulated':True,'physical_execution':False,'executable':False,'automatic_retry':False,'requires_safety_check_before_every_step':True})
    def verify_receipts(self,plan,receipts):
        body=_plan(plan)
        if body.get('kind')!='offline-service-plan' or not isinstance(receipts,list) or len(receipts)>32:raise ValueError('Bounded service receipts required')
        try:expected=self.plan(body['procedure'],body['context'],body['initial_conditions'],simulated=True)
        except (KeyError,TypeError) as error:raise ValueError('Incomplete service plan') from error
        if plan!=expected:raise ValueError('Service plan no longer matches its validated contract')
        steps=body['procedure']['steps'];errors=[];previous=-1
        for index,receipt in enumerate(receipts):
            if index>=len(steps) or not isinstance(receipt,dict) or set(receipt)!={'step','started_tick','finished_tick','response','conditions'}:raise ValueError('Unexpected or malformed service receipt')
            step=steps[index];conditions=receipt['conditions']
            if receipt['step']!=step['id'] or any(type(receipt[t]) is not int for t in ('started_tick','finished_tick')) or receipt['started_tick']<previous or not receipt['started_tick']<=receipt['finished_tick']<=receipt['started_tick']+step['timeout_ticks']:errors.append('step-order-or-timeout')
            if not isinstance(conditions,dict) or any(conditions.get(k) is not True for k in ('park','stationary','fresh')):errors.append('operating-state-changed')
            if canonical(receipt['response'])!=canonical(step['expected']):errors.append('response-mismatch')
            previous=receipt['finished_tick']
        if len(receipts)!=len(steps):errors.append('incomplete-procedure')
        return {'plan_id':plan['plan_id'],'verified':not errors,'errors':sorted(set(errors)),'completed_steps':len(receipts),'required_steps':len(steps),'automatic_retry':False,'physical_execution':False,'recovery_required':bool(errors)}
