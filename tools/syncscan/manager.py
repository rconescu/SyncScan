"""Integrated companion lifecycle. All imported information remains data only."""
import hashlib
import json
import os
from pathlib import Path
import re
import shutil
import tempfile
import time
import uuid

from . import discovery
from .integrity import bundle_entries, atomic_json, read_json, sync_directory, metadata_sidecar
from .manager_disks import DiskError, MacDisks, compatible_volumes, fingerprint, guard, prepare
from .manager_package import payload
from .manager_store import Store, now
from .package import ROOT

PREREQUISITE_INSTRUCTIONS = (
    "Separate homebrew entry test 0.5.3 only; it does not install or repair anything. "
    "An operational FMods Installer is required to start it. Screen display remains unverified; a generic FMods Done message is not SyncScan completion proof. "
    "Park outdoors, apply the parking brake, leave the engine running and let SYNC start. Leave the diagnostic adapter disconnected for this test. "
    "Insert USB. If no feedback appears within one minute, stop the attempt; that limit is not proof of completion. "
    "Leave USB connected, shut the parked vehicle down normally, open the driver door and confirm SYNC is fully off before retrieving USB. "
    "Return USB with Manager open. Review the entry report before any further homebrew test."
)


def valid_id(value):
    if not isinstance(value, str) or str(uuid.UUID(value)) != value:
        raise ValueError("Invalid identifier")
    return value


class Manager:
    def __init__(self, home, repository=None, disks=None, progress=lambda *_: None):
        self.store = Store(home)
        self.home = self.store.root
        self.repository = Path(repository).expanduser().resolve() if repository else None
        self.disks = disks or MacDisks()
        self.progress = progress
        self.recovery_issue = None
        self.recover_handoff()

    def recover_handoff(self):
        rows = self.store.rows("imports", 1)
        if not rows:
            return
        try:
            summary = json.loads(rows[0]["report"])
            local = self.home / "development-handoff.json"
            existing = read_json(local) if local.is_file() else {}
            missing_repository = self.repository and (self.repository / ".git").exists() and not (self.repository / "var/manager/development-handoff.json").is_file()
            if existing.get("import", {}).get("id") != summary["id"] or missing_repository or existing.get('post_discovery',{}).get('schema_version') != 1:
                report_file = self.home / summary["report_path"]
                report = read_json(report_file)
                discovery.validate_run(report_file.parent / report["source_archive"])
                self.handoff(summary, report)
        except (OSError, ValueError, KeyError, TypeError) as error:
            self.recovery_issue = "Archived discovery requires review: " + str(error)

    def twins(self):
        from .digital_twin import DigitalTwins
        return DigitalTwins(self.home)

    def vehicle_onboarding(self,profile,vin=None,authorized=False):
        self.profile(profile)
        from .vehicle_onboarding import onboard,status,historical_reference
        if vin is None:
            result=status(self.home,profile)
            result['historical']=historical_reference(self.home,profile)
            return result
        result=onboard(self.home,profile,vin,authorized=authorized)
        result['historical']=historical_reference(self.home,profile)
        self.store.event('Vehicle manufacturer information updated','Official read-only metadata; factory and current configuration remain separate; no physical writes')
        return result

    def digital_twin_report(self):
        twins=self.twins()
        try:
            value=twins.report();value["reference_packages"]=self.store.setting("provider-package-reports",[])
            value['active_reference']=self.store.setting('active-sync-reference',{})
            from .assurance import bounded_read
            for entry in value['profiles']:
                profile=valid_id(entry['vehicle_profile'])
                current=self.home/'vehicles'/profile/'current-environment.json'
                if current.exists():
                    continuation=bounded_read(current)
                    if continuation.get('source_import')==entry.get('source_id'):
                        entry['discovery_continuation']=continuation
            from .vehicle_onboarding import historical_reference
            value['historical_references']=[{'profile':p['id'],'reference':history,'comparison':'Historical reference only; saved current radio scan available' if any(r['profile']==p['id'] for r in self.store.setting('ford-scans',[])) else 'current discovery pending; no equivalence inferred'} for p in self.store.rows('profiles') if (history:=historical_reference(self.home,p['id']))]
            return value
        finally:twins.cache.close()

    def digital_twin_build(self,profile,environment='stock',acquire=False):
        vehicle=self.profile(profile);inputs={};source=None
        imported=next((row for row in self.store.rows('imports') if row['profile']==profile),None)
        ford=next((row for row in self.store.setting('ford-scans',[]) if row['profile']==profile),None)
        if ford and (not imported or ford['created']>=imported['created']):
            inputs=self.ford_inputs(ford);source=ford['id']
        elif imported:
            summary=json.loads(imported['report']);path=self.home/summary['report_path']
            report=read_json(path);discovery.validate_run(path.parent/report['source_archive'])
            inputs=report.get('replication_inputs',{});source=summary['id']
        twins=self.twins()
        try:
            manifest=twins.load(profile,environment) if acquire else None
            if manifest is None:manifest=twins.build(profile,vehicle['model'],inputs,environment=environment,source_id=source,progress=self.progress)
            result=twins.acquire(manifest,progress=self.progress) if acquire else manifest
            self.store.event('APIM Digital Twin evidence updated',environment+'; logical environment only; no downloaded program executed')
            return result
        finally:twins.cache.close()

    def ford_inputs(self,summary):
        from .ford_results import read_result
        raw=read_result(self.home/summary['source_archive'])
        if hashlib.sha256(raw).hexdigest()!=summary['id']:raise ValueError('Saved vehicle scan failed verification')
        inputs=discovery.parse_interrogator(raw)
        report=read_json(self.home/summary['report_path'])
        if report.get('source_sha256')!=summary['id']:raise ValueError('Saved vehicle report needs recovery')
        inputs['configuration']=report.get('configuration',inputs['configuration'])
        return inputs

    def write_ford_assessment(self,summary):
        from .ford_assessment import assess
        from .ford_results import read_result
        inputs=self.ford_inputs(summary);archive=(self.home/summary['report_path']).parent
        root,_=discovery.interrogator_document(read_result(self.home/summary['source_archive']))
        identifiers={}
        for node in root.iter():
            number=node.get('didValue','').upper()
            if number not in ('F141','F18C','F1D0','F1D1'):continue
            responses=[c for c in node if c.tag.rsplit('}',1)[-1]=='Response']
            if len(responses)!=1:continue
            value=(responses[0].text or '').strip()
            if (number in ('F141','F18C') and re.fullmatch('[A-Za-z0-9-]{4,32}',value)) or (number in ('F1D0','F1D1') and re.fullmatch(r'(?:[0-9A-Fa-f]{2}:){5}[0-9A-Fa-f]{2}',value)):
                identifiers[number]=value
        atomic_json(archive/'private-identifiers.json',{'source_sha256':summary['id'],'reported_fields':identifiers,
                    'field_meanings':{'F141':'Private subnode serial; not necessarily main ECU serial','F18C':'ECU serial','F1D0':'ECU MAC1','F1D1':'ECU MAC2'},
                    'export_to_repository':False})
        availability=read_json(archive/'software-availability.json')['packages']
        analysis=assess(inputs,availability)
        atomic_json(archive/'assessment.json',analysis)
        atomic_json(self.home/'vehicles'/summary['profile']/'current-radio.json',{
            'source_import':summary['id'],'source':'saved Ford scan; original verified',
            'facts':inputs,'assessment':analysis,'physical_deployment_allowed':False})
        return analysis

    def refresh_ford_assessments(self):
        from .ford_assessment import REVISION
        seen=set()
        for summary in self.store.setting('ford-scans',[]):
            if summary['profile'] in seen:continue
            seen.add(summary['profile']);archive=(self.home/summary['report_path']).parent
            try:
                path=archive/'assessment.json'
                if not path.exists() or read_json(path).get('schema_version')!=REVISION:
                    analysis=self.write_ford_assessment(summary)
                    self.digital_twin_build(summary['profile'])
                    handoff=self.home/'ford-scan-handoff.json'
                    if handoff.exists():
                        checkpoint=read_json(handoff)
                        if checkpoint.get('source_sha256')==summary['id']:
                            checkpoint['assessment']=analysis;atomic_json(handoff,checkpoint)
                            if self.repository and (self.repository/'.git').exists():atomic_json(self.repository/'var/manager/ford-scan-handoff.json',checkpoint)
            except (OSError,ValueError,KeyError,TypeError):
                self.recovery_issue='Saved radio information needs review. Your original scan is preserved.'

    def interrogator_import(self,path,profile,environment='stock'):
        self.profile(profile)
        from . import ford_results
        raw=ford_results.read_result(path)
        digest,inbox=ford_results.archive(self.home,raw)
        try:
            document=discovery.interrogator_document(raw)
            inputs=discovery.parse_interrogator(raw,document=document)
        except ValueError as error:
            ford_results.review(self.home,raw,error)
            raise
        # Owner-authorized radio logs remain private, outside the repository.
        # The normalized twin deliberately omits personal identifiers.
        from .vehicle_onboarding import _folder
        root=document[0]
        vins={v.strip().upper() for n in root.iter() for k,v in n.attrib.items() if k.lower()=='vin'}
        vins.update((n.text or '').strip().upper() for n in root.iter() if n.tag.rsplit('}',1)[-1].lower()=='vin')
        vins.discard('')
        private=_folder(self.home,profile)
        identity_path=private/'identity.json'
        identity=read_json(identity_path) if identity_path.exists() else {}
        if len(vins)>1 or (identity.get('vin') and vins!={identity['vin']}):
            ford_results.review(self.home,raw,'Vehicle association did not match the saved identity')
            raise ValueError('These results do not match the selected vehicle. Choose the correct vehicle in Import results. The original scan is saved.')
        association={'source_sha256':digest,'profile':profile,'environment':environment,
                    'basis':'prepared vehicle or explicit local selection; saved VIN checked where present'}
        if not (inbox/'association.json').exists() or read_json(inbox/'association.json')!=association:
            atomic_json(inbox/'association.json',association)
        from .assurance import private_root
        archive=private_root(private/'ford-scans'/digest)
        source=archive/'original.xml'
        ford_results.preserve(archive,raw)
        previous=next((r for r in self.store.setting('ford-scans',[]) if r['id']==digest),None)
        if previous:
            if previous['profile']!=profile:raise ValueError('This scan is already associated with another vehicle')
            if (inbox/'completed.json').is_file():
                complete=read_json(inbox/'completed.json')
                if complete.get('source_sha256')!=digest or complete.get('profile')!=profile:raise ValueError('Saved import record needs review')
                return {'import':previous,'duplicate':True}
        inputs['privacy']['raw_log_archived']=True
        inputs['privacy']['archive_scope']='private Manager storage only; identifiers omitted from normalized twin'
        configuration={}
        for node in root.iter():
            number=node.get('didValue','').upper()
            if number not in ('DE00','DE01','DE02','DE03','DE04','DE05','DE06'):continue
            responses=[c for c in node if c.tag.rsplit('}',1)[-1]=='Response']
            if len(responses)!=1 or list(responses[0]):raise ValueError('Ambiguous current settings response')
            value=''.join((responses[0].text or '').split()).upper()
            if number in inputs['collection_quality']['unavailable_fields'] or not value:continue
            if number in configuration or not re.fullmatch(r'(?:[0-9A-F]{2}){1,256}',value):raise ValueError('Invalid current settings data')
            configuration[number]=value
        if configuration:
            atomic_json(archive/'current-settings.json',{'source':'Ford Interrogator current APIM configuration, not factory settings',
                         'fields':configuration,'checksums_included':False,'restoration_qualified':False,'mutation_authority':False})
            inputs['configuration']['status']='Current APIM settings archived privately; not factory settings. Checksums not provided; restoration unavailable.'
        elif any(n in inputs['collection_quality']['unavailable_fields'] for n in ('DE00','DE01','DE02','DE03','DE04','DE05','DE06')):
            inputs['configuration']['status']='The radio did not return current settings. Original unavailable responses are archived; no settings or checksums were invented.'
        atomic_json(archive/'radio-information.json',inputs)
        matches=[]
        for observed in inputs['packages']:
            available=[]
            for entry in self.store.setting('provider-package-reports',[]):
                report_path=self.home/'reports/packages'/(entry['sha256']+'.json')
                if not report_path.is_file():continue
                analysis=read_json(report_path,32*1024*1024).get('analysis',{})
                if analysis.get('part_number')==observed['part_number']:
                    available.append({'sha256':entry['sha256'],'reference_version':analysis.get('version'),
                                      'status':'matching identifier in local software library; installed bytes not verified'})
            matches.append({'part_number':observed['part_number'],'available_references':available})
        atomic_json(archive/'software-availability.json',{'packages':matches,'automatic_substitution':False})
        twins=self.twins()
        try:
            result=twins.build(profile,self.profile(profile)['model'],inputs,environment=environment,source_id=digest,progress=self.progress)
            records=self.store.setting('ford-scans',[])
            summary={'id':digest,'profile':profile,'vehicle':self.profile(profile)['model'],'state':'imported',
                     'created':previous['created'] if previous else now(),'summary':'Radio information imported and archived. Factory settings and current settings remain separate.',
                     'report_path':str((archive/'radio-information.json').relative_to(self.home)),
                     'source_archive':str(source.relative_to(self.home)), 'system':inputs['system'],'kind':'ford-interrogator','hardware_validated':False}
            summary['radio_part_number']=inputs['apim'].get('part_number')
            summary['reported_packages']=len(inputs['packages'])
            summary['reported_storage']=inputs['partitions']
            summary['collection_quality']=inputs['collection_quality']
            if inputs['collection_quality']['status']=='partial':
                summary['summary']='Available radio information saved. Some details were not reported.'
            duplicate=any(r['id']==digest for r in records)
            records=[r for r in records if r['id']!=digest];records.append(summary);records.sort(key=lambda r:r['created'],reverse=True)
            self.store.set_setting('ford-scans',records[:256])
            assessment=self.write_ford_assessment(summary)
            checkpoint={'schema_version':1,'source':'ford-interrogator','profile':profile,'source_sha256':digest,'replication_inputs':inputs,
                        'next_action':'Review actual hardware, package inventory and storage; custom homebrew execution is still unverified.',
                        'assessment':assessment,'physical_execution_authorized':False}
            atomic_json(self.home/'ford-scan-handoff.json',checkpoint)
            if self.repository and (self.repository/'.git').exists():atomic_json(self.repository/'var/manager/ford-scan-handoff.json',checkpoint)
            self.store.event('Vehicle scan imported','Private original archived and verified; current radio information updated')
            atomic_json(inbox/'completed.json',{'source_sha256':digest,'profile':profile,'report_path':summary['report_path']})
            result={**result,'import':summary,'duplicate':duplicate}
            return result
        finally:twins.cache.close()

    def ford_logs(self,mount):
        from .ford_results import discover
        return discover(mount)

    def import_ford_media(self,mount):
        marker=Path(mount)/'SyncScan-scan.json'
        logs=self.ford_logs(mount)
        if not logs:return []
        from . import ford_results
        preserved=[];results=[]
        for path in logs:
            try:
                ford_results.archive(self.home,ford_results.read_result(path));preserved.append(path)
            except OSError:results.append({'state':'waiting','retryable':True,'duplicate':True,'original_protected':True})
            except ValueError as error:results.append(self.ford_review(mount,error,source=path))
        logs=preserved
        if marker.is_symlink() or not marker.is_file():
            return [self.ford_review(mount,'Select a vehicle to import this scan',source=p) for p in logs]
        data=read_json(marker,32768)
        row=self.store.db.execute('SELECT * FROM preparations WHERE id=?',(data.get('collection_id'),)).fetchone()
        if not row or row['package']!=data.get('package_id') or row['profile']!=data.get('profile_id'):
            return [self.ford_review(mount,'Select the vehicle for these saved scan results',source=p) for p in logs]
        for path in logs:
            try:
                imported=self.interrogator_import(path,row['profile'])
                results.append({**imported['import'],'duplicate':imported['duplicate']})
                self.resolve_ford_review(imported['import']['id'],mount)
            except OSError:
                results.append({'state':'waiting','retryable':True,'duplicate':True,'original_protected':True})
            except (ValueError,KeyError,TypeError) as error:
                results.append(self.ford_review(mount,error,source=path))
        return results

    def ford_review(self,mount,error,source=None):
        technical=str(error)[:1200]
        reason=('Choose the correct vehicle, then import the saved scan.' if 'vehicle' in technical.lower()
                else 'Some scan information could not be read. Your original files are saved; another vehicle scan is not needed yet.')
        digest=None
        if source is not None:
            from . import ford_results
            try:digest,_=ford_results.review(self.home,ford_results.read_result(source),technical)
            except (OSError,ValueError):pass
        if source is not None and digest is None:
            reason='This scan could not be saved. Keep the USB connected and try Import results again.'
        identity=digest or hashlib.sha256((str(mount)+'\n'+technical).encode()).hexdigest()
        previous=self.store.db.execute('SELECT id FROM reviews WHERE id=?',(identity,)).fetchone()
        if not previous:
            path=self.home/'reviews'/(identity+'.json')
            atomic_json(path,{'kind':'ford-scan-review','reason':reason,'technical_reason':technical,'source_archived':bool(digest),'source_sha256':digest,
                             'original_usb_unchanged':True,'next_action':'Keep this USB connected for review. Do not erase it or repeat the vehicle scan yet.',
                             'vehicle_mutation_authorized':False})
            with self.store.db:self.store.db.execute('INSERT INTO reviews VALUES(?,?,?,?)',(identity,now(),reason,str(path.relative_to(self.home))))
        return {'id':identity,'state':'needs-review','reason':reason,'source_archived':bool(digest),'original_protected':True,'duplicate':bool(previous)}

    def resolve_ford_review(self,digest,mount=None):
        ids=[digest]
        if mount is not None:ids.append(hashlib.sha256((str(mount)+'\nMalformed interrogator XML').encode()).hexdigest())
        for identity in ids:
            row=self.store.db.execute('SELECT path FROM reviews WHERE id=?',(identity,)).fetchone()
            if not row:continue
            path=self.home/row['path'];record=read_json(path);record.update(resolved=True,resolved_import=digest)
            atomic_json(path,record)
            with self.store.db:self.store.db.execute('DELETE FROM reviews WHERE id=?',(identity,))

    def import_saved_ford_scan(self,identity,profile):
        if not re.fullmatch('[a-f0-9]{64}',identity):raise ValueError('Invalid saved scan')
        result=self.interrogator_import(self.home/'ford-inbox'/identity/'original.xml',profile)
        self.resolve_ford_review(identity)
        return result

    def entry_test_import(self,mount,archive_allowed=True):
        folder=Path(mount)/'SyncMyMod/SyncScan-entry-test'
        if not folder.exists():return []
        if folder.is_symlink():raise ValueError('Linked test results are protected')
        known=self.known_package(mount)
        if not known:raise ValueError('Homebrew test results have no known vehicle association')
        allowed={'STARTED.txt','FAILED.txt','RESULT.txt','report.txt','notification.txt'}
        blobs={}
        for index,p in enumerate(folder.iterdir()):
            if index>=16:raise ValueError('Too many homebrew test result files')
            if p.name.startswith('._') and p.name[2:] in allowed and metadata_sidecar(p):continue
            if p.name not in allowed or p.is_symlink() or not p.is_file() or p.stat().st_size>8192:
                raise ValueError('Unexpected homebrew test results are protected')
            blobs[p.name]=p.read_bytes()
        if sum(map(len,blobs.values()))>32768 or 'STARTED.txt' not in blobs:raise ValueError('Homebrew test results are incomplete')
        digest=hashlib.sha256(json.dumps({n:hashlib.sha256(v).hexdigest() for n,v in blobs.items()},sort_keys=True).encode()).hexdigest()
        records=self.store.setting('entry-tests',[])
        if old:=next((r for r in records if r['id']==digest),None):
            archive=self.home/'entry-tests'/digest
            if archive.is_symlink():raise DiskError('The archived entry test needs review. USB results are protected.')
            for name,raw in blobs.items():
                p=archive/name
                if p.is_symlink() or not p.is_file() or p.stat().st_size!=len(raw) or p.read_bytes()!=raw:
                    raise DiskError('The archived entry test needs review. USB results are protected.')
            return [{**old,'duplicate':True}]
        if not archive_allowed:raise DiskError('Import homebrew test results before preparing this USB again')
        from .assurance import private_root
        archive=private_root(self.home/'entry-tests'/digest)
        for name,raw in blobs.items():
            p=archive/name
            if p.is_symlink():raise ValueError('Unsafe entry-test archive')
            if p.exists() and p.read_bytes()!=raw:raise ValueError('Entry-test archive changed')
            if not p.exists():
                with p.open('xb') as out:os.chmod(p,0o600);out.write(raw);out.flush();os.fsync(out.fileno())
            if p.read_bytes()!=raw:raise ValueError('Entry-test archival verification failed')
        summary={'id':digest,'profile':known['profile'],'vehicle':self.profile(known['profile'])['model'],
                 'kind':'homebrew-entry-test','state':'needs-review','created':now(),'hardware_validated':False,
                 'summary':'Homebrew script execution and USB writing recorded. Review the test before comprehensive scanning. Screen display and safe removal are not established.',
                 'report_path':str((archive/'analysis.json').relative_to(self.home))}
        atomic_json(archive/'analysis.json',{'summary':summary,'files':{n:v.decode(errors='replace') for n,v in blobs.items()},'physical_execution_authorized':False})
        self.store.set_setting('entry-tests',[summary]+records)
        return [summary]

    def package_import(self,path,inventory=None):
        from .packages import PackageCache
        from .reference_packages import inspect_reference_package,analyze_sync_package
        import tarfile
        cache=PackageCache(self.home/'package-cache')
        try:
            source=Path(path)
            # Validate a complete stream before publishing provider downloads.
            if inventory is None:
                try:inventory=inspect_reference_package(source,authorization='Owner-authorized local inert inspection',max_expanded=4*1024**3)
                except (ValueError,OSError,tarfile.TarError) as error:inventory={'status':'unsupported-or-incomplete','reason':str(error),'executed':False}
            entry=cache.import_local(source,authorized=True)
            if inventory.get('sha256') and inventory['sha256']!=entry['sha256']:raise ValueError('Package changed between inspection and archival')
            cache.reference('owner-local-package-index',entry['sha256'],'build')
            analysis={'outer':inventory,'status':'archive-inspected' if inventory.get('sha256') else 'indexed-only','executed':False}
            if re.fullmatch(r'[A-Z0-9]{4}-14G381-[A-Z0-9]{2,4}',inventory.get('package_part_number') or ''):
                try:
                    expected=3*1024**3
                    destination=cache.root/'inspection'/('ford-reference-'+entry['sha256'][:12])
                    # Reserve expansion as well as the compressed object. Existing
                    # analyses are revalidated without duplicating their image.
                    required=64*1048576 if (destination/'analysis.json').is_file() else expected
                    if not cache.forecast([{'sha256':'0'*64,'bytes':required}])['allowed']:raise ValueError('Reference analysis expansion quota refused; source retained')
                    # Idempotent analyzer reuses its verified immutable source/flat artifacts.
                    available=4*1024**3 if (destination/'analysis.json').is_file() else min(4*1024**3,cache.quota-cache.usage()-64*1048576)
                    analysis=analyze_sync_package(cache.path(entry['sha256']),destination,authorized=True,expected_sha256=entry['sha256'],storage_budget=available)
                    analysis['status']='inert-factory-reference-analyzed'
                except (ValueError,OSError,tarfile.TarError) as error:
                    analysis={'status':'analysis-blocked','reason':str(error)[:500],'outer':inventory,'executed':False}
            value={**entry,'filename':source.name,'status':'indexed-untrusted','analysis':analysis,'analysis_status':analysis['status'],'physical_execution':False}
            atomic_json(self.home/'reports/packages'/(entry['sha256']+'.json'),value)
            reports=self.store.setting('provider-package-reports',[])
            summary={k:value[k] for k in ('sha256','filename','status','analysis_status','bytes')}
            reports=[summary]+[r for r in reports if r.get('sha256')!=summary['sha256']]
            self.store.set_setting('provider-package-reports',reports[:128])
            self.store.event('Software package indexed locally',source.name+'; inert inspection only, no execution or deployment qualification')
            return value
        finally:cache.close()

    def import_provider_downloads(self):
        from .reference_packages import inspect_reference_package
        from .assurance import private_root
        import stat,tarfile
        root=private_root(self.home/'provider-inbox');found=[];count=0
        def scan(folder,depth=0):
            nonlocal count
            if depth>4:raise ValueError('Provider inbox nesting limit exceeded')
            with os.scandir(folder) as entries:
                for entry in entries:
                    count+=1
                    if count>512:raise ValueError('Provider inbox file count exceeded')
                    if entry.is_symlink():continue
                    if entry.is_dir(follow_symlinks=False):scan(Path(entry.path),depth+1)
                    elif entry.is_file(follow_symlinks=False) and re.fullmatch(r'[A-Z0-9]{4}-14G[0-9]{3}-[A-Z0-9]{2,4}_[0-9]{6,20}[.]TAR[.]GZ',entry.name):found.append(Path(entry.path))
        scan(root);results=[]
        for path in found:
            before=path.stat();fingerprint_value=[before.st_size,before.st_mtime_ns,before.st_ctime_ns]
            key='provider-import:'+hashlib.sha256(str(path.relative_to(root)).encode()).hexdigest()
            previous=self.store.setting(key,{})
            if previous.get('file')==fingerprint_value:continue
            try:
                inventory=inspect_reference_package(path,authorization='Official provider inbox; local inert review only',max_expanded=4*1024**3)
                value=self.package_import(path,inventory)
                after=path.stat()
                if [after.st_size,after.st_mtime_ns,after.st_ctime_ns]!=fingerprint_value:continue
                self.store.set_setting(key,{'file':fingerprint_value,'sha256':value['sha256']})
                results.append({k:value[k] for k in ('filename','sha256','status','analysis_status')})
            except (OSError,ValueError,tarfile.TarError):
                # Active/incomplete downloads remain in place and are retried on a
                # subsequent native filesystem event. They are never executed.
                continue
        return results

    def knowledge_report(self,**filters):
        from .knowledge import KnowledgeBase
        value=KnowledgeBase().report(**filters)
        value['statistics']['unique_definitions']=value['statistics']['unique_normalized_definitions']
        return value

    def knowledge_build(self,profile,deployment=False):
        from .knowledge import KnowledgeBase
        if type(deployment) is not bool:raise ValueError('Invalid database build mode')
        vehicle=self.profile(profile)
        context={'profile_id':profile,'vehicle':vehicle['model']}
        # Exact module hardware/firmware evidence is required by the compact filter;
        # a human vehicle name cannot establish applicability.
        twins=self.twins()
        try:
            manifest=twins.load(profile,'stock')
            if manifest:context['apim']=manifest['apim']
        finally:twins.cache.close()
        path=self.home/'knowledge'/(profile+('.deployment' if deployment else '.research')+'.sqlite3')
        result=KnowledgeBase().build_database(path,context,deployment=deployment)
        self.store.event('Knowledge database generated','Qualified-only compact bundle' if deployment else 'Offline research index; no vehicle execution')
        return result

    def knowledge_import(self,path,source):
        from .knowledge import KnowledgeBase
        suffix=Path(path).suffix.lower()
        formats={'.json':'json','.csv':'csv','.xlsx':'xlsx','.xml':'xml','.abt':'abt'}
        if suffix not in formats:raise ValueError('Unsupported knowledge import format')
        value=KnowledgeBase().ingest(path,formats[suffix],source,authorized=True)
        identity=hashlib.sha256(json.dumps(value,sort_keys=True).encode()).hexdigest()
        atomic_json(self.home/'knowledge/review'/(identity+'.json'),value)
        self.store.event('Knowledge candidates quarantined','Review required; cannot register or promote physical operations')
        return value

    def profiles(self):
        return self.store.rows("profiles")

    def profile(self, identifier):
        valid_id(identifier)
        row = self.store.db.execute("SELECT * FROM profiles WHERE id=?", (identifier,)).fetchone()
        if row is None:
            raise ValueError("Select a known vehicle profile")
        return dict(row)

    def save_profile(self, name, model, identifier=None):
        if not all(isinstance(x, str) and 1 <= len(x.strip()) <= 80 and not any(ord(c) < 32 for c in x) for x in (name, model)):
            raise ValueError("Enter a short vehicle name and model")
        identifier = valid_id(identifier) if identifier else str(uuid.uuid4())
        with self.store.db:
            self.store.db.execute("INSERT OR REPLACE INTO profiles VALUES(?,?,?)", (identifier, name.strip(), model.strip()))
        self.store.event("Vehicle profile saved", model)
        return self.profiles()

    def known_package(self, mount):
        package = Path(mount) / "SyncMyMod/SyncScan-package.json"
        if not package.exists():package=Path(mount)/'SyncScan-scan.json'
        if not package.is_file() or package.is_symlink():
            return None
        try:
            data = read_json(package, 32768)
            collection = valid_id(data.get("collection_id"))
            row = self.store.db.execute("SELECT * FROM preparations WHERE id=?", (collection,)).fetchone()
            if row and row["package"] == data.get("package_id") and row["profile"] == data.get("profile_id"):
                return dict(row)
        except (OSError, ValueError, AttributeError):
            pass
        return None

    @staticmethod
    def package_roots(mount):
        mount=Path(mount);roots=[mount/'SyncMyMod'];history=mount/'.SyncScan-history'
        if roots[0].is_symlink():raise DiskError('Symlinked package is protected')
        if history.is_symlink():raise DiskError('Symlinked package history is protected')
        if history.exists():
            with os.scandir(history) as entries:
                for count,entry in enumerate(entries):
                    if count>=128:raise DiskError('Too many package history entries')
                    if metadata_sidecar(Path(entry.path)):continue
                    if entry.is_symlink() or not entry.is_dir(follow_symlinks=False):raise DiskError('Unknown package history entry is protected')
                    roots.append(Path(entry.path))
        return roots

    def runs(self, mount):
        result=[]
        for package in self.package_roots(mount):
            folder=package/'SyncScan-results'
            if folder.is_symlink():raise DiskError('Symlinked discovery results are protected')
            if folder.exists():
                with os.scandir(folder) as entries:
                    for count,entry in enumerate(entries):
                        if count>=256:raise DiskError('Too many collection or metadata entries; preserve this drive')
                        if len(result)>=128:raise DiskError('Too many collection folders; preserve this drive')
                        if metadata_sidecar(Path(entry.path)):continue
                        if not entry.name.startswith('run-'):raise DiskError('Unknown discovery result is protected')
                        result.append(Path(entry.path))
        return result

    def protect_results(self, disk):
        for volume in disk["volumes"]:
            if volume["filesystem"] != "unformatted" and not volume["mount"]:
                raise DiskError("A volume is locked or not mounted. macOS must unlock it before its contents can be protected.")
            if not volume["mount"]:
                continue
            entry=Path(volume['mount'])/'SyncMyMod/SyncScan-entry-test'
            if entry.exists():
                # Archive and verify bounded own results before moving an old
                # package into USB history. No imported text is executable.
                self.entry_test_import(volume['mount'],archive_allowed=False)
            for path in self.ford_logs(volume['mount']):
                if path.is_symlink() or path.stat().st_size>1048576:raise DiskError('Unrecognized Ford scan results are protected')
                digest=hashlib.sha256(path.read_bytes()).hexdigest()
                records=[r for r in self.store.setting('ford-scans',[]) if r['id']==digest]
                if not records:raise DiskError('Import this USB’s vehicle information before preparing it again')
                archived=self.home/records[0]['source_archive']
                if archived.is_symlink() or hashlib.sha256(archived.read_bytes()).hexdigest()!=digest:raise DiskError('The archived scan needs review. USB results are protected.')
            for rescue in self.rescue_runs(volume['mount']):
                self.protect_rescue(rescue)
            for run in self.runs(volume["mount"]):
                try:
                    _, manifest, hashes, _ = discovery.validate_run(run)
                    identity = self.import_id(manifest, hashes)
                    imported = self.store.db.execute("SELECT report FROM imports WHERE id=? AND state IN ('imported','partial','failed')", (identity,)).fetchone()
                    if not imported:
                        raise DiskError("This drive contains unimported discovery results. Manager must archive and verify them before preparation or formatting.")
                    report = json.loads(imported["report"])
                    archive = self.home / report["report_path"]
                    stored = read_json(archive)
                    _, _, archived_hashes, _ = discovery.validate_run(archive.parent / stored["source_archive"])
                    if hashes != archived_hashes:
                        raise DiskError("The local discovery archive no longer matches. The USB copy is protected.")
                except (ValueError, OSError, KeyError) as error:
                    if isinstance(error, DiskError):
                        raise
                    raise DiskError("Incomplete, corrupted or unsupported discovery data is protected. It will not be erased or overwritten.") from error

    def inspect_drives(self):
        disks = self.disks.list()
        for disk in disks:
            disk["name"] = next((v["name"] for v in disk.get("volumes", []) if v.get("mount")), disk.get("media_name", disk["device"]))
            disk["results"] = []
            disk["existing_package"] = False
            for volume in disk.get("volumes", []):
                if volume.get("mount"):
                    disk["existing_package"] |= (Path(volume["mount"]) / "SyncMyMod").exists() or (Path(volume['mount'])/'SyncScan-scan.json').exists()
                    disk["results"] += [str(p) for p in self.runs(volume["mount"]) + self.rescue_runs(volume["mount"])]
                    disk['results'] += [str(p) for p in self.ford_logs(volume['mount'])]
            fat = compatible_volumes(disk,'ExFAT')
            known = any(self.known_package(v['mount']) is not None for v in disk.get('volumes',[]) if v.get('mount'))
            occupied = len(fat) == 1 and (Path(fat[0]["mount"]) / "SyncMyMod").exists()
            disk["needs_format"] = not fat or (occupied and not known)
            disk["recommendation"] = "Import vehicle information" if disk["results"] else "Ready to prepare a vehicle scan" if not disk["needs_format"] else "Ford scan requires exFAT. Review this drive before erasing."
            if known and not disk["results"]:
                disk["recommendation"] = "Earlier scan package found. Its files will be preserved when preparing a new scan."+(' Ford scan requires exFAT; erasure needs your confirmation.' if disk['needs_format'] else '')
            disk["compatibility"] = "Compatible USB storage" if not disk["needs_format"] else "Storage preparation required"
        return disks

    def plan(self, device, profile, housekeeping_authorized=False, kind="discovery"):
        if housekeeping_authorized is not True or kind not in ("discovery","rescue-audit","ford-interrogator","ford-interrogator-identification"):
            raise DiskError("Explicit bounded housekeeping authorization is required")
        self.profile(profile)
        disk = self.disks.snapshot(device)
        identity = guard(disk)
        self.protect_results(disk)
        if kind=='ford-interrogator-identification':
            last=next((r for r in self.store.setting('ford-scans',[]) if r['profile']==profile),None)
            if not last or 'F113' not in self.ford_inputs(last).get('collection_quality',{}).get('unavailable_fields',[]):
                raise ValueError('This vehicle does not have a saved scan with missing radio identification.')
        if kind.startswith('ford-interrogator'):
            # Verify the utility before offering destructive authorization.
            # A network/package failure must never leave an already-erased USB.
            from .ford_scan import acquire
            acquire(self.home,'AC' if kind.endswith('-identification') else 'AD')
            guard(self.disks.snapshot(device),identity)
        filesystem='ExFAT' if kind.startswith('ford-interrogator') else 'FAT32'
        fat = compatible_volumes(disk,filesystem)
        existing = len(fat) == 1 and (Path(fat[0]["mount"]) / "SyncMyMod").exists()
        needs_format = not fat or (existing and self.known_package(fat[0]["mount"]) is None)
        if len(fat) > 1:
            raise DiskError("This disk has multiple FAT32 volumes; Manager will not choose an ambiguous target")
        plan = {"id": str(uuid.uuid4()), "device": device, "fingerprint": identity, "profile": profile,
                "kind": kind, "filesystem":filesystem, "housekeeping_authorized": True, "needs_format": needs_format, "disk": disk, "expires": time.time() + 300}
        with self.store.db:
            self.store.db.execute("INSERT INTO plans VALUES(?,?,?)", (plan["id"], time.time(), json.dumps(plan)))
        return plan

    def retire(self, mount):
        known = self.known_package(mount)
        if not known:
            raise DiskError("An unrelated package appeared. Preparation stopped.")
        root = Path(mount) / ".SyncScan-history"
        if root.is_symlink():
            raise DiskError("Unexpected history symlink")
        root.mkdir(exist_ok=True)
        target = root / known["id"]
        if target.exists():
            raise DiskError("Earlier USB history already occupies this collection identifier")
        if (Path(mount)/'SyncMyMod').exists():
            (Path(mount) / "SyncMyMod").rename(target)
        else:
            target.mkdir()
            for name in ('SyncMyRide','autoinstall.lst','SyncScan-scan.json'):
                path=Path(mount)/name
                if path.is_symlink():raise DiskError('Linked scan files are protected')
                if path.exists():path.rename(target/name)

    def prepare(self, plan_id, erase_authorized=False, already_formatted=False, housekeeping_authorized=False):
        if housekeeping_authorized is not True:
            raise DiskError("Bounded housekeeping was not authorized")
        if type(erase_authorized) is not bool or type(already_formatted) is not bool:
            raise DiskError("Formatting authorization must be explicit")
        valid_id(plan_id)
        with self.store.transaction() as db:
            row = db.execute("SELECT body FROM plans WHERE id=?", (plan_id,)).fetchone()
            if row is None:
                raise DiskError("Preparation authorization is missing or already used")
            plan = json.loads(row["body"])
            if plan.get("housekeeping_authorized") is not True:
                raise DiskError("Bounded housekeeping approval is missing")
            if time.time() > plan["expires"]:
                raise DiskError("The device confirmation expired. Select the USB drive again.")
            if plan["needs_format"] and erase_authorized is not True:
                raise DiskError("Explicit formatting authorization is required")
            db.execute("DELETE FROM plans WHERE id=?", (plan_id,))
        self.profile(plan["profile"])
        if plan.get('kind','').startswith('ford-interrogator'):
            from .ford_scan import payload as ford_payload
            files, package = ford_payload(self.home, plan['profile'],'AC' if plan['kind'].endswith('-identification') else 'AD')
        elif plan.get('kind')=='rescue-audit':
            from .recovery import rescue_payload
            files, package=rescue_payload(plan['profile'])
        else:files, package = payload(plan["profile"],entry_only=True)
        collection = package["collection_id"]
        with self.store.db:
            self.store.db.execute("INSERT INTO preparations VALUES(?,?,?,?,?,?,?,?)", (collection, plan["profile"], package["package_id"], plan["device"], plan["fingerprint"], "preparing", now(), json.dumps(package)))
        try:
            result = prepare(self.disks, plan["device"], plan["fingerprint"], files, self.protect_results,
                             erase_authorized=erase_authorized and not already_formatted, force_format=plan["needs_format"] and not already_formatted,
                             progress=self.progress, retire_existing=self.retire,filesystem=plan.get('filesystem','FAT32'))
            with self.store.db:
                self.store.db.execute("UPDATE preparations SET state='ready' WHERE id=?", (collection,))
            self.store.event("Discovery USB ready", f"{self.profile(plan['profile'])['model']} · {result['volume']} · safely ejected")
            return {**result, "collection_id": collection, "profile": self.profile(plan["profile"]),
                    "package_kind": plan.get("kind","discovery"),
                    "instructions": (("Additional radio identification scan. The alternate Ford utility may retrieve fields missing from the first scan; it does not update firmware or repair homebrew. " if plan.get('kind')=='ford-interrogator-identification' else "")+__import__('syncscan.ford_scan', fromlist=['INSTRUCTIONS']).INSTRUCTIONS) if plan.get('kind','').startswith('ford-interrogator') else "Rescue audit media only: no physical restoration executor is qualified. It exports a refusal receipt if supported FMods can run. It cannot recover an unbootable APIM." if plan.get("kind")=="rescue-audit" else PREREQUISITE_INSTRUCTIONS}
        except BaseException as error:
            with self.store.db:
                self.store.db.execute("UPDATE preparations SET state='interrupted' WHERE id=?", (collection,))
            self.store.event("USB preparation stopped", str(error))
            raise

    @staticmethod
    def import_id(manifest, hashes):
        return hashlib.sha256(json.dumps({"collection": manifest.get("collection_id"), "hashes": hashes}, sort_keys=True).encode()).hexdigest()

    def import_run(self, run):
        _, manifest, hashes, _ = discovery.validate_run(run)
        identity = self.import_id(manifest, hashes)
        old = self.store.db.execute("SELECT * FROM imports WHERE id=?", (identity,)).fetchone()
        if old:
            # Validate archival storage again; a database row alone is not proof.
            summary = json.loads(old["report"])
            stored = read_json(self.home / summary["report_path"])
            discovery.validate_run((self.home / summary["report_path"]).parent / stored["source_archive"])
            self.handoff(summary, stored)
            return {**summary, "duplicate": True}
        profile = manifest.get("profile_id")
        collection = manifest.get("collection_id")
        prepared = self.store.db.execute("SELECT * FROM preparations WHERE id=?", (collection,)).fetchone() if collection else None
        association = bool(prepared and prepared["profile"] == profile and prepared["package"] == manifest.get("package_id"))
        if not association:
            profile = None  # Never guess vehicle identity from a returned filename.
        output = self.home / "imports" / identity / "analysis.json"
        report = discovery.ingest(run, output)
        archived = output.parent / report["source_archive"]
        _, _, archive_hashes, _ = discovery.validate_run(archived)
        if archive_hashes != hashes:
            raise ValueError("Archive verification failed; original USB data remains protected")
        state = {"complete": "imported", "partial": "partial", "failed": "failed"}[manifest["completion"]]
        summary = {"id": identity, "collection": collection or "legacy", "profile": profile,
                   "vehicle": self.profile(profile)["model"] if profile else "Unassigned collection — vehicle identity unknown",
                   "state": state, "created": now(), "report_path": str(output.relative_to(self.home)),
                   "inventory_package": manifest["package_version"], "system": report["system"], "failed_probes": len(report["failed_probes"]), "hardware_validated": False,
                   "summary": "System metadata archived and verified. Live transports remain unqualified.",
                   "next_milestone": "Inspect the measured QNX/ABI and named native/Bluetooth interfaces; prepare a source-bound qualification procedure before any new active pass."}
        if manifest.get("feedback") == "unavailable":
            summary["summary"] = "Discovery failed its graphical prerequisite check. Available metadata is archived; FMods notification utilities were unavailable. No vehicle requests were made."
        elif state == "failed":
            summary["summary"] = "Discovery failed a required system or graphical check. Available metadata is archived; inspect probe failures and screen behavior before another pass. No vehicle requests were made."
        with self.store.transaction() as db:
            db.execute("INSERT OR IGNORE INTO imports VALUES(?,?,?,?,?,?)", (identity, summary["collection"], profile, state, summary["created"], json.dumps(summary)))
            if prepared:
                db.execute("UPDATE preparations SET state='returned' WHERE id=?", (collection,))
        self.handoff(summary, report)
        if profile:
            try:self.digital_twin_build(profile)
            except (ValueError,OSError,KeyError) as error:
                self.store.event('APIM reconstruction requires review',str(error))
        self.store.event("Discovery imported" if state == "imported" else "Discovery imported with " + ("limitations" if state == "partial" else "failure report"), summary["vehicle"])
        return summary

    def handoff(self, summary, report):
        from .compatibility import assess
        from .post_discovery import analyze
        latest_profile = self.store.db.execute('SELECT id FROM imports WHERE profile=? ORDER BY rowid DESC LIMIT 1', (summary.get('profile'),)).fetchone()
        continuation = analyze(self.home, summary, report, self.store.setting('provider-package-reports', []),
                               publish_current=bool(latest_profile and latest_profile['id'] == summary['id']))
        summary['next_milestone'] = continuation['next_milestone']
        with self.store.db:
            self.store.db.execute('UPDATE imports SET report=? WHERE id=?', (json.dumps(summary), summary['id']))
        value = {"schema_version": 1, "kind": "syncscan-development-handoff", "import": summary,
                 "compatibility": assess(report),
                 "replication_inputs": report.get("replication_inputs", {}), "digital_twin_action": "APIM Digital Twin in Manager", "inventory": report, "source_archive": str((self.home / summary["report_path"]).parent / report["source_archive"]),
                 "emulator_requirements": report["system"], "bluetooth_investigation": report["bluetooth_capability_report"],
                 "transport_qualification": report["transport_qualification"], "live_transmit_enabled": False,
                 "next_milestone": continuation["next_milestone"], "post_discovery": continuation, "additional_pass": "Requires review of the measured interfaces; an active Bluetooth/diagnostic pass is not yet qualified",
                 "codex_integration": "Durable handoff; active-session injection is not assumed"}
        # Reinserted old media must not replace a newer vehicle or development
        # checkpoint. Its archive/report still remains available in history.
        latest = self.store.rows('imports', 1)
        if latest and latest[0]['id'] != summary['id']:
            return value
        atomic_json(self.home / "development-handoff.json", value)
        if self.repository and (self.repository / ".git").exists():
            atomic_json(self.repository / "var/manager/development-handoff.json", value)
            atomic_json(self.repository / "var/manager/target-facts.json", {"schema_version": 1, "system": report["system"], "live_transmit_enabled": False})
            atomic_json(self.repository / "var/manager/development-status.json", {"status": "discovery imported", "next_milestone": continuation["next_milestone"], "handoff": "var/manager/development-handoff.json"})
        return value

    def next_passes(self):
        result = []
        for profile in self.profiles():
            imported = next((json.loads(row["report"]) for row in self.store.rows("imports") if row["profile"] == profile["id"]), None)
            collected = imported is not None and imported["state"] in ("imported", "partial")
            inventory_needed=collected and imported.get('inventory_package') not in ('0.5.0','0.5.1')
            result.append({"profile":profile['id'],"pass":'replication-inventory' if inventory_needed else 'interface-qualification' if collected else 'system-metadata',
                           "available":not collected or inventory_needed,
                           "reason":'Prepare the bounded metadata follow-up to identify installed packages and ELF header; keep the original MX disconnected. No active requests.' if inventory_needed else 'System metadata already archived. Native/Bluetooth active qualification remains unavailable pending a separately validated procedure.' if collected else 'Initial metadata pass: leave the original MX unplugged. No vehicle or adapter commands are sent.',
                           "original_mx":'Original OBDLink MX Bluetooth Classic; MX+ is not substituted',
                           "physical_action":'Insert the prepared USB into the parked vehicle' if not collected or inventory_needed else 'None until Manager offers a qualified adapter pass'})
        return result

    def simulation_context(self, profile=None):
        if profile:
            self.profile(profile)
        ford=next((r for r in self.store.setting('ford-scans',[]) if r['profile']==profile),None)
        if ford:
            inputs=self.ford_inputs(ford)
            return {'kind':'saved-Ford-radio-observations','vehicle':self.profile(profile)['model'],
                    'collection':ford['id'],'system':inputs['system'],'apim':inputs['apim'],
                    'packages':inputs['packages'],'partitions':inputs['partitions'],
                    'partition_observations':inputs.get('partition_observations',[]),
                    'collection_quality':inputs.get('collection_quality',{}),
                    'live_execution':False,'scope':'Radio capacities and package identifiers come from the saved scan. Operating signals, reserve policies and test operations remain simulated; no vehicle is connected.'}
        row = next((r for r in self.store.rows("imports") if r["profile"] == profile), None) if profile else None
        if not row:
            return None
        summary = json.loads(row["report"])
        path = self.home / summary["report_path"]
        report = read_json(path)
        discovery.validate_run(path.parent / report["source_archive"])
        return {"kind": "imported-system-metadata", "vehicle": self.profile(profile)["model"],
                "collection": summary["collection"], "system": report["system"],
                "interfaces": report.get("interface_inventory", {}), "live_execution": False,
                "scope": "Measured system context only. Sensor, module and configuration behavior remain synthetic."}

    def quarantine(self, run, reason):
        """Archive incomplete/error data without interpreting it or marking valid."""
        run = Path(run)
        if run.is_symlink() or any(p.is_symlink() for p in run.parents):
            raise ValueError("Symlinked incomplete collection")
        paths = bundle_entries(run)
        if len(paths) > 64:
            raise ValueError("Too many incomplete collection files")
        blobs = {}
        for path in paths:
            name = path.relative_to(run).as_posix()
            if path.is_symlink() or not re.fullmatch(r"[A-Za-z0-9_./-]{1,100}", name):
                raise ValueError("Unsafe incomplete collection entry")
            if path.is_dir():
                if name != "probes":
                    raise ValueError("Unexpected collection directory")
                continue
            if not path.is_file() or path.stat().st_size > 262144:
                raise ValueError("Unsafe incomplete collection file")
            fd = os.open(path, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK)
            with os.fdopen(fd, "rb") as stream:
                raw = stream.read(262145)
            if len(raw) > 262144:
                raise ValueError("Incomplete collection file exceeds limit")
            blobs[name] = raw
        refusal=None
        if "prerequisite.json" in blobs:
            try:
                candidate=json.loads(blobs["prerequisite.json"])
                if (isinstance(candidate,dict) and candidate.get('kind')=='syncscan-prerequisite-refusal' and candidate.get('result')=='refused'
                    and candidate.get('persistent_changes') is False and candidate.get('vehicle_requests')==0
                    and candidate.get('comprehensive_collection_started') is False):
                    refusal=candidate
                    reason="Discovery prerequisites unverified; comprehensive collection was refused. Archived observations require review, not another automatic vehicle attempt."
            except (ValueError,TypeError):pass
        identity = hashlib.sha256(json.dumps({n: hashlib.sha256(v).hexdigest() for n, v in blobs.items()}, sort_keys=True).encode()).hexdigest()
        destination = self.home / "quarantine" / identity
        duplicate = destination.exists()
        metadata = {"state": "unverified", "reason": reason, "sha256": {n: hashlib.sha256(v).hexdigest() for n, v in blobs.items()}}
        if not destination.exists():
            destination.parent.mkdir(parents=True, exist_ok=True)
            staging = Path(tempfile.mkdtemp(prefix=".archiving-", dir=destination.parent))
            try:
                for name, raw in blobs.items():
                    path = staging / "payload" / name
                    path.parent.mkdir(parents=True, exist_ok=True)
                    with path.open("wb") as stream:
                        stream.write(raw)
                        stream.flush()
                        os.fsync(stream.fileno())
                    if path.read_bytes() != raw:
                        raise OSError("Incomplete collection archival failed verification")
                atomic_json(staging / "manager-review.json", metadata)
                for folder in sorted((p for p in staging.rglob("*") if p.is_dir()), reverse=True):
                    sync_directory(folder)
                sync_directory(staging)
                staging.rename(destination)
                sync_directory(destination.parent)
            finally:
                if staging.exists(): shutil.rmtree(staging)
        stored = read_json(destination / "manager-review.json")
        if stored["sha256"] != metadata["sha256"] or any((destination / "payload" / name).is_symlink() or hashlib.sha256((destination / "payload" / name).read_bytes()).hexdigest() != digest for name, digest in metadata["sha256"].items()):
            raise ValueError("Quarantined data failed archive verification; USB is protected")
        with self.store.db:
            self.store.db.execute("INSERT OR IGNORE INTO reviews VALUES(?,?,?,?)", (identity, now(), reason, str((destination / "manager-review.json").relative_to(self.home))))
        if not self.store.setting("review-notified-" + identity, False):
            self.store.event("Collection needs attention", reason)
            self.store.set_setting("review-notified-" + identity, True)
        if refusal is not None:
            # A separate review handoff cannot replace a successful discovery or
            # assert a vehicle association based on untrusted receipt fields.
            review={"schema_version":1,"kind":"syncscan-prerequisite-review","archive":str(destination),"reason":reason,"hardware_validated":False,"live_transmit_enabled":False,"next_action":"Review Installer operational/version evidence and qualify its execution contract before another comprehensive collection. No homebrew installation or repair authorized."}
            atomic_json(self.home/"prerequisite-review.json",review)
            if self.repository and (self.repository/".git").exists():atomic_json(self.repository/"var/manager/prerequisite-review.json",review)
        return {"state": "needs-review", "reason": reason, "archive": str(destination), "original_protected": True, "duplicate": duplicate}

    def recover_twin_plans(self):
        # Called by the serialized refresh/startup path, even without the USB.
        # A completed archive survives a crash before environment construction.
        seen=set()
        for row in self.store.rows('imports'):
            profile=row['profile']
            if not profile or profile in seen:continue
            seen.add(profile)
            summary=json.loads(row['report'])
            try:
                twins=self.twins()
                try:manifest=twins.load(profile,'stock')
                finally:twins.cache.close()
                if manifest is None or manifest.get('source_id')!=summary['id']:
                    self.digital_twin_build(profile)
            except (OSError,ValueError,KeyError) as error:
                self.recovery_issue='APIM replication requires review: '+str(error)

    def auto_import(self):
        self.recover_twin_plans()
        self.refresh_ford_assessments()
        result = self.recover_ford_imports()
        for disk in self.disks.list():
            for volume in disk.get("volumes", []):
                if not volume.get("mount"):
                    continue
                try:result.extend(self.import_ford_media(volume['mount']))
                except OSError:result.append({'state':'waiting','retryable':True,'duplicate':True,'original_protected':True})
                except ValueError as error:result.append(self.ford_review(volume['mount'],error))
                try:result.extend(self.entry_test_import(volume['mount']))
                except (OSError,ValueError) as error:result.append({'state':'needs-review','reason':str(error),'original_protected':True})
                for rescue in self.rescue_runs(volume['mount']):
                    try:result.append(self.import_rescue(rescue))
                    except (OSError,ValueError) as error:result.append({'state':'needs-review','reason':str(error),'original_protected':True})
                for run in self.runs(volume["mount"]):
                    try:
                        result.append(self.import_run(run))
                    except (OSError, ValueError, KeyError, TypeError) as error:
                        try:
                            result.append(self.quarantine(run, "Collection did not finalize or required files are missing. The original USB data is preserved; review the startup and shutdown circumstances before another attempt." if isinstance(error,FileNotFoundError) else str(error)))
                        except (OSError, ValueError) as nested:
                            result.append({"state": "needs-review", "reason": str(nested), "original_protected": True})
        return result

    def recover_ford_imports(self):
        from .ford_results import read_result
        pending=self.home/'ford-inbox'
        if not pending.exists():return []
        results=[]
        for index,folder in enumerate(sorted(pending.iterdir())):
            if index>=256:break
            if folder.is_symlink() or not re.fullmatch('[a-f0-9]{64}',folder.name):continue
            association=folder/'association.json'
            if not association.is_file() or (folder/'completed.json').exists():continue
            try:
                request=read_json(association,32768)
                if request['source_sha256']!=folder.name:raise ValueError('Saved scan identity changed')
                raw=read_result(folder/'original.xml')
                if hashlib.sha256(raw).hexdigest()!=folder.name:raise ValueError('Saved scan failed verification')
                value=self.interrogator_import(folder/'original.xml',request['profile'],request.get('environment','stock'))
                results.append({**value['import'],'duplicate':value['duplicate']})
                self.resolve_ford_review(folder.name)
            except (OSError,ValueError,KeyError,TypeError) as error:
                results.append(self.ford_review(pending,error,source=folder/'original.xml'))
        return results

    def state(self):
        imports = self.store.setting('entry-tests',[])+self.store.setting('ford-scans',[])+[json.loads(r["report"]) for r in self.store.rows("imports")]
        software={}
        for p in self.profiles():
            path=self.home/'vehicles'/p['id']/'current-about.json'
            if path.is_file() and not path.is_symlink():
                record=read_json(path,32768)
                software[p['id']]={k:record[k] for k in ('sync_version','sync_build','maps','gracenote_version','source') if k in record}
        reviews=self.store.rows('reviews')
        for row in reviews:
            try:
                detail=read_json(self.home/row['path'])
                row['can_assign_saved_scan']=detail.get('kind')=='ford-scan-review' and detail.get('source_sha256')==row['id'] and 'vehicle' in detail.get('technical_reason','').lower()
            except (OSError,ValueError):row['can_assign_saved_scan']=False
        return {"version": "0.7.3", "vehicle_software":software, "profiles": self.profiles(), "drives": self.inspect_drives(),
                "imports": imports, "reviews": reviews, "recovery_issue": self.recovery_issue, "next_passes": self.next_passes(),
                "preparations": self.store.rows("preparations"), "activity": self.store.rows("activity"),
                "handoff": str(self.handoff_path()) if self.handoff_path() else None,
                "storage": str(self.home), "repository": str(self.repository) if self.repository else None,
                "capabilities": {"app_simulator": "ready", "qnx_runtime": "Matching licensed image and target ABI required", "apim_emulation": "No APIM board model is implemented", "vehicle_installation": "Awaiting target discovery and native runtime qualification", "original_mx": "Bluetooth Classic/SPP and read-only diagnostics remain unqualified", "screen_feedback": "Documented FMods mechanism; physical validation pending"},
                "catalog": [{"kind": kind, "available": kind == "Discovery", "reason": "Ready for first system/interface discovery" if kind == "Discovery" else "Requires discovered target compatibility, package evidence and a separately qualified operation"}
                            for kind in ("Discovery", "Capability probes", "Initial installation", "Application update", "Vehicle definitions", "Diagnostic definitions", "Service definitions", "Backup export", "Recovery", "Uninstall", "Rollback")]}

    def handoff_path(self):
        candidates=[self.home/name for name in ('development-handoff.json','ford-scan-handoff.json')]
        valid=[p for p in candidates if p.is_file() and not p.is_symlink()]
        return max(valid,key=lambda p:p.stat().st_mtime_ns) if valid else None

    def rescue_runs(self,mount):
        found=[]
        for root in self.package_roots(mount):
            result=root/'Rescue-results'
            if result.exists() or result.is_symlink():
                if len(found)>=128:raise DiskError('Too many rescue results; preserve this drive')
                found.append(result)
        return found

    def import_rescue(self,folder):
        from .recovery import rescue_result
        blobs=rescue_result(folder)
        identity=hashlib.sha256(b''.join(blobs[k] for k in sorted(blobs))).hexdigest()
        package_path=Path(folder).parent/'SyncScan-package.json'
        from .assurance import bounded_read
        manifest=bounded_read(package_path,32768)
        if manifest.get('kind')!='syncscan-rescue-audit-package' or manifest.get('physical_restore_enabled') is not False:raise ValueError('Unsupported rescue package')
        prepared=self.store.db.execute('SELECT * FROM preparations WHERE id=?',(manifest.get('collection_id'),)).fetchone()
        if prepared is None or prepared['package']!=manifest.get('package_id') or prepared['profile']!=manifest.get('profile_id'):raise ValueError('Unknown recovery media association')
        identity=hashlib.sha256((identity+manifest['collection_id']).encode()).hexdigest()
        archive=self.home/'recovery-archives'/identity
        archive.mkdir(parents=True,exist_ok=True)
        for name,raw in blobs.items():
            path=archive/name
            if path.is_symlink():raise ValueError('Unsafe rescue archive')
            if not path.exists():
                with path.open('xb') as f:f.write(raw);f.flush();os.fsync(f.fileno())
            if path.read_bytes()!=raw:raise ValueError('Rescue archive integrity failure')
        summary={'id':identity,'state':'restoration-unavailable','profile':prepared['profile'],'description':'Rescue audit returned; no physical restoration executed','hardware_validated':False,'sha256':{n:hashlib.sha256(v).hexdigest() for n,v in blobs.items()}}
        atomic_json(archive/'report.json',summary)
        sync_directory(archive.parent)
        with self.store.db:self.store.db.execute("INSERT OR IGNORE INTO reviews VALUES(?,?,?,?)",(identity,now(),summary['description'],str((archive/'report.json').relative_to(self.home))))
        return summary

    def protect_rescue(self,folder):
        from .recovery import rescue_result
        from .assurance import bounded_read
        try:
            blobs=rescue_result(folder)
            manifest=bounded_read(Path(folder).parent/'SyncScan-package.json',32768)
            identity=hashlib.sha256(b''.join(blobs[k] for k in sorted(blobs))).hexdigest()
            identity=hashlib.sha256((identity+valid_id(manifest.get('collection_id'))).encode()).hexdigest()
            row=self.store.db.execute('SELECT path FROM reviews WHERE id=?',(identity,)).fetchone()
            if row is None:raise DiskError('Unarchived rescue results are protected')
            path=self.home/row['path'];data=bounded_read(path)
            if data.get('sha256')!={n:hashlib.sha256(v).hexdigest() for n,v in blobs.items()} or any((path.parent/n).is_symlink() or (path.parent/n).read_bytes()!=v for n,v in blobs.items()):raise DiskError('Recovery archive failed verification')
        except (ValueError,OSError,TypeError) as e:raise DiskError('Incomplete, corrupt or unarchived rescue results are protected') from e

    def assurance_report(self):
        catalog=read_json(ROOT/'data/storage.json')
        partitions=[]
        for item in self.store.rows('imports'):
            report=read_json(self.home/json.loads(item['report'])['report_path'])
            for partition in report.get('storage_inventory',{}).get('partitions',[]):
                partitions.append({'profile':item['profile'],**partition,**(partition.get('after') or {})})
        history=[]
        ledger=self.home/'simulator/state.json.assurance'
        if (ledger/'transactions.json').exists():
            from .assurance import Ledger
            history=Ledger(ledger).records
        for scan in self.store.setting('ford-scans',[]):
            for partition in self.ford_inputs(scan)['partitions']:
                partitions.append({'profile':scan['profile'],**partition,'physical_policy_qualified':False})
        return {'release':'0.7.3','storage':{'partitions':partitions,'status':'measured imported metadata only; filesystem policies unqualified'},'policy':catalog['policy'],'budgets':catalog['budgets'],'optimization':catalog['optimization'],'history':history,'recovery':{'status':'Host isolated version-pointer recovery tested; physical executor unavailable','media':'SyncScan Rescue audit media only; no APIM restoration','authentication':'Host-authenticated manifests do not establish target authorization','independent_path':'QNX and FMods USB execution must remain available'},'audio':{'status':'No qualified hardware control interface','sources':'AM/FM, Bluetooth, USB, CarPlay and Android Auto separately unqualified','factory_controls':'Tone/occupancy profiles do not establish programmable equalization'}}

    def rescue_plan(self,profile):
        self.profile(profile)
        from .recovery import rescue_payload
        files,manifest=rescue_payload(profile)
        folder=self.home/'rescue-plans'/profile
        if (folder/'plan.json').is_file():return read_json(folder/'plan.json')
        folder.mkdir(parents=True,exist_ok=True)
        for name,raw in files.items():
            path=folder/name;path.parent.mkdir(parents=True,exist_ok=True);path.write_bytes(raw)
        result={'product':'SyncScan Rescue','profile':profile,'state':'audit-media-prepared','physical_restore_enabled':False,'reason':'Exact target, baseline, known-good backups and independent restore executor remain unqualified','files':manifest['files'],'package':str(folder),'next_action':'Use Prepare Rescue Audit USB to deploy this bounded non-mutating package; restoration is unavailable'}
        atomic_json(folder/'plan.json',result);self.store.event('SyncScan Rescue audit plan prepared',result['reason']);return result
