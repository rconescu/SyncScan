"""APIM-only contract simulator. No external ECU model or downloaded code runs."""
from pathlib import Path
import copy
from .application import Application
from .assurance_simulation import AssuranceSimulation
from .knowledge import KnowledgeBase

SCENARIOS=('parked','driving','low-voltage','ignition-off','disconnect','timeout','malformed','interrupted-write','readback-mismatch','reverse','unknown-gear','stale-gear','contradictory-gear','factory-call')

class APIMSimulator:
    def __init__(self,storage=None,target_context=None,environment='stock'):
        if environment not in ('stock','homebrew'):raise ValueError('Unknown APIM environment')
        self.application=Application(apim_only=True,profile='apim-only',storage=Path(str(storage)+'.assurance') if storage else None)
        self.application.environment(environment=='homebrew');self.environment=environment
        self.assurance=AssuranceSimulation(self.application,storage,target_context)
        self.target_context=copy.deepcopy(target_context);self.profile_id='apim-only';self.trace=[];self.audio_presets={};self.knowledge=KnowledgeBase()
    def close(self):
        if getattr(self,'assurance',None):self.assurance.close()
        if getattr(self,'application',None):self.application.close()
    def __del__(self):self.close()
    def set_scenario(self,name):
        if name not in SCENARIOS:raise ValueError('Unknown synthetic power/operating scenario')
        self.application.scenario(SCENARIOS.index(name));return self.state()
    def step(self,count=1):
        self.application.step(count);return self.state()
    def reset_recording(self):
        self.application.reset_timeline();self.trace=[];return self.state()
    def state(self):
        s=self.application.snapshot()
        return {'schema_version':1,'mode':'SIMULATED APIM-ONLY','apim_only':True,'environment':self.environment,'hardware_validated':False,'live_execution':False,'target_context':copy.deepcopy(self.target_context),'profile':'APIM-only · documented contract model','profile_id':self.profile_id,'profiles':[{'id':'apim-only','name':'APIM-only · no external ECUs'}],'scenario':s['scenario'],'scenarios':SCENARIOS,'tick':s['tick'],'conditions':s['conditions'],'production_application':s,'sensors':s['sensors'],'modules':[],'dtcs':[],'config':{},'factory':{},'definitions':[],'revision':0,'backups':[],'journal':[],'services':[],'layouts':[],'editing_allowed':s['vehicle_state']['fresh_park'],'change_history':self.application.ledger.records,'audio_presets':self.audio_presets,'assurance':self.assurance.report(),'knowledge':{'statistics':self.knowledge.statistics(),'definitions':[],'on_demand':True},'fidelity':'Shared production-code application simulation; not QNX/factory/FMods execution'}
    @staticmethod
    def unavailable(*args,**kwargs):raise ValueError('External vehicle module operation is excluded from APIM-only mode')
    backup=prepare=commit=reconcile=save_layouts=replay=simulate_service=set_profile=undo=save_audio_preset=apply_audio_preset=unavailable
