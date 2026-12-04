"""Deterministic vehicle simulation and simulation-only configuration transactions.

All module names, features and values are authored fixtures. They are not Ford
vehicle definitions, diagnostic addresses, executable procedures or write recipes.
"""
import copy
import hashlib
import json
from pathlib import Path
import secrets

from .integrity import atomic_json, read_json
from .native import Native
from .package import ROOT
from .dashboard import validate_layouts
from .application import Application
from .knowledge import KnowledgeBase
from .assurance_simulation import AssuranceSimulation

KNOWLEDGE = read_json(ROOT / "data/knowledge.json")
if (KNOWLEDGE.get("schema_version") != 1 or KNOWLEDGE.get("kind") != "authored-simulation-knowledge"
        or KNOWLEDGE.get("hardware_validated") is not False):
    raise ValueError("Only authored simulation knowledge is accepted by this simulator")

SCENARIOS = ("parked", "driving", "low-voltage", "ignition-off", "disconnect",
             "timeout", "malformed", "interrupted-write", "readback-mismatch", "reverse", "unknown-gear", "stale-gear", "contradictory-gear", "factory-call")
MODULES = KNOWLEDGE["modules"]
DEFAULT_CONFIG = KNOWLEDGE["configuration_defaults"]
DEFINITIONS = KNOWLEDGE["configuration_definitions"]
SERVICES = KNOWLEDGE["service_inventory"]


def digest(value):
    return hashlib.sha256(json.dumps(value, sort_keys=True, separators=(",", ":"), allow_nan=False).encode()).hexdigest()


class Simulator:
    def __init__(self, storage=None, target_context=None):
        self.knowledge = KnowledgeBase()
        self.native = Native()
        self.application = Application(storage=Path(str(storage)+".assurance") if storage else None)
        self.native_tokens = {}
        self.target_context = copy.deepcopy(target_context)
        self.storage = Path(storage) if storage else None
        self.tick = 0
        self.scenario = "parked"
        self.profile = KNOWLEDGE["profiles"][0]["name"] + " · synthetic fixture"
        self.profile_id = KNOWLEDGE["profiles"][0]["id"]
        self.config = copy.deepcopy(DEFAULT_CONFIG)
        self.revision = 0
        self.backups = []
        self.journal = []
        self.audio_presets = {}
        self.pending = {}
        self.trace = []
        self.layouts = validate_layouts([{"name": "Overview", "pids": ["rpm", "speed", "coolant", "voltage"]}])
        if self.storage and self.storage.exists():
            saved = read_json(self.storage)
            if saved.get("schema_version") != 1 or saved.get("kind") != "simulation-state":
                raise ValueError("Unsupported simulator state")
            self.config = self._validate_changes(saved["config"], complete=True)
            self.revision = saved["revision"]
            self.backups = saved["backups"]
            self.journal = saved["journal"]
            self.layouts = self._validate_layouts(saved["layouts"])
            presets=saved.get("audio_presets",{})
            if not isinstance(presets,dict) or len(presets)>8:raise ValueError("Preset capacity exceeded")
            self.audio_presets=presets
            self.profile_id = saved.get("profile_id", KNOWLEDGE["profiles"][0]["id"])
            profile = next((p for p in KNOWLEDGE["profiles"] if p["id"] == self.profile_id), None)
            if profile is None:
                raise ValueError("Unknown saved simulation profile")
            self.profile = profile["name"] + " · synthetic fixture"
            for tx in self.journal:
                if tx["status"] == "sent":
                    tx["status"] = "unknown"
            self.application.select_profile(self.profile_id)
            self.application.restore(self.config, self.revision, any(tx["status"] in ("unknown", "sent", "verification-failed") for tx in self.journal))
            self._persist()
        self._sync_application()
        self.assurance = AssuranceSimulation(self.application,storage,self.target_context)

    def close(self):
        if getattr(self,"assurance",None):self.assurance.close()
        if getattr(self,"application",None):self.application.close()

    def __del__(self):self.close()

    def _sync_application(self):
        snapshot = self.application.snapshot()
        self.tick, self.scenario, self.revision = snapshot["tick"], snapshot["scenario"], snapshot["revision"]
        self.config = self.application.config()

    @staticmethod
    def _validate_changes(changes, complete=False):
        if not isinstance(changes, dict) or not changes or set(changes) - set(DEFAULT_CONFIG):
            raise ValueError("Unknown or empty simulation feature selection")
        if complete and set(changes) != set(DEFAULT_CONFIG):
            raise ValueError("Incomplete configuration")
        definitions = {d["id"]: d for d in DEFINITIONS}
        for key, value in changes.items():
            definition = definitions[key]
            kind = definition["type"]
            if kind == "boolean" and type(value) is not bool:
                raise ValueError(f"{definition['title']} requires a boolean")
            if kind == "enum" and value not in definition["values"]:
                raise ValueError(f"Unknown {definition['title']} setting")
            if kind == "number" and (type(value) is not int or not definition["min"] <= value <= definition["max"]):
                raise ValueError(f"{definition['title']} is outside its integer range")
            if kind not in ("boolean", "enum", "number"):
                raise ValueError("Unsupported definition type")
        return copy.deepcopy(changes)

    def _persist(self):
        if self.storage:
            atomic_json(self.storage, {"schema_version": 1, "kind": "simulation-state",
                "config": self.config, "revision": self.revision, "backups": self.backups,
                "journal": self.journal, "audio_presets":self.audio_presets, "layouts": self.layouts, "profile_id": self.profile_id})

    def set_profile(self, profile_id):
        profile = next((p for p in KNOWLEDGE["profiles"] if p["id"] == profile_id), None)
        if profile is None:
            raise ValueError("Unknown simulation profile")
        if any(tx["status"] in ("unknown", "sent", "verification-failed") for tx in self.journal):
            raise ValueError("Reconcile the previous vehicle before changing profiles")
        if profile_id != self.profile_id:
            self.application.select_profile(profile_id)
            self.profile_id = profile_id
            self.profile = profile["name"] + " · synthetic fixture"
            self.pending.clear()
            self.native_tokens.clear()
            self._sync_application()
            self.trace = []
            self._persist()
        return self.state()

    def conditions(self):
        return self.application.snapshot()["conditions"]

    def _guard(self, backup=True):
        if any(tx['status'] in ('sent','unknown','verification-failed') for tx in self.journal):
            raise ValueError('An earlier transaction needs read-back reconciliation; it will not be retried')
        self.application.require('configuration')
        conditions = self.conditions()
        code, message = self.native.guard(**conditions, authorized=True, backup=backup)
        if code:
            raise ValueError(message)
        if any(tx["status"] in ("sent", "unknown", "verification-failed") for tx in self.journal):
            raise ValueError("An earlier transaction needs read-back reconciliation; it will not be retried")

    def set_scenario(self, name):
        if name not in SCENARIOS:
            raise ValueError("Unknown scenario")
        self._record({"event": "scenario", "name": name})
        self.application.scenario(SCENARIOS.index(name))
        self._sync_application()
        self.pending.clear()
        self.native_tokens.clear()
        return self.state()

    def _record(self, event):
        if len(self.trace) >= 4096:
            raise ValueError("Recording is full; export it and start a new recording")
        self.trace.append(event)

    def reset_recording(self):
        if any(r['state'] in ('executing','verifying','indeterminate','recovering') for r in self.application.ledger.records):raise ValueError('Reconcile or recover unresolved transactions before resetting a timeline')
        self.application.reset_timeline()
        self._sync_application()
        self.trace = []
        self.pending.clear()
        self.native_tokens.clear()
        return self.state()

    def step(self, count=1):
        if type(count) is not int or not 1 <= count <= 120:
            raise ValueError("Tick count must be 1 through 120")
        self._record({"event": "step", "count": count})
        self.application.step(count)
        self._sync_application()
        self.pending = {key: p for key, p in self.pending.items() if self.tick <= p["expires_tick"]}
        return self.state()

    def sensors(self):
        return {**self.application.snapshot()["sensors"], "tick": self.tick,
                "source": "virtual ECU / ISO-TP / shared production C transport and application"}

    def backup(self):
        if len(self.backups) >= 256:
            raise ValueError("Simulation backup limit reached; export the report before archiving this simulation")
        if not self.conditions()["connected"] or not self.conditions()["stable"]:
            raise ValueError("A stable simulated connection is required for a backup")
        item = {"id": len(self.backups) + 1, "revision": self.revision, "profile": self.profile,
                "module": "SIM-BCM", "firmware": "SIM-1", "values": copy.deepcopy(self.config),
                "sha256": digest(self.config)}
        self.backups.append(item)
        self._persist()
        self.application.backup()
        return item

    def prepare(self, changes):
        if len(self.journal) >= 256:
            raise ValueError("Simulation journal limit reached; export the report before archiving this simulation")
        changes = self._validate_changes(changes)
        current_backup = next((b for b in reversed(self.backups) if b["revision"] == self.revision
                               and b["profile"] == self.profile and b["sha256"] == digest(self.config)
                               and b["sha256"] == digest(b["values"])), None)
        self._guard(backup=current_backup is not None)
        # A recovered, validated archive may re-establish the in-memory snapshot.
        if current_backup is not None:
            self.application.backup()
        native_token = self.application.prepare(changes, current_backup is not None)
        token = secrets.token_urlsafe(24)
        preview = {"revision": self.revision, "profile": self.profile, "module": "SIM-BCM", "firmware": "SIM-1",
                   "changes": changes, "before": copy.deepcopy(self.config), "backup_id": current_backup["id"],
                   "expires_tick": self.tick + 30}
        self.pending.clear()
        self.native_tokens.clear()
        self.pending[token] = preview
        self.native_tokens[token] = native_token
        return {"token": token, "preview": copy.deepcopy(preview), "simulated": True}

    def commit(self, token, authorized):
        if authorized is not True:
            raise ValueError("Explicit authorization of this preview is required")
        preview = self.pending.pop(token, None) if isinstance(token, str) else None
        native_token = self.native_tokens.pop(token, None) if isinstance(token, str) else None
        if not preview or self.tick > preview["expires_tick"]:
            raise ValueError("Preview expired or already used; prepare a new operation")
        self._guard()
        if preview["revision"] != self.revision or preview["profile"] != self.profile or preview["before"] != self.config:
            raise ValueError("Vehicle, module or configuration changed after preview")
        tx = {"id": len(self.journal) + 1, **preview, "status": "sent", "simulated": True}
        self.journal.append(tx)
        self._persist()  # Durable intent before applying any simulated value.
        self.application.commit(native_token or 0, authorized)
        self._sync_application()
        self.pending.clear()
        self.native_tokens.clear()
        tx["status"] = {2: "verified", 3: "unknown", 4: "verification-failed"}[self.application.snapshot()["transaction_state"]]
        if tx["status"] == "verified":
            tx["readback_sha256"] = digest(self.config)
        self._persist()
        return copy.deepcopy(tx)

    def reconcile(self):
        if self.scenario != "parked":
            raise ValueError("Reconnect in the parked scenario before read-back reconciliation")
        for tx in self.journal:
            if tx["status"] in ("unknown", "sent", "verification-failed"):
                tx["status"] = "reconciled-applied" if all(self.config[k] == v for k, v in tx["changes"].items()) else "reconciled-different"
                tx["readback_sha256"] = digest(self.config)
        self.application.reconcile()
        self._persist()
        return copy.deepcopy(self.journal)

    @staticmethod
    def _validate_layouts(layouts):
        return validate_layouts(layouts)

    def save_layouts(self, layouts):
        self.application.require('layout')
        self.layouts = self._validate_layouts(layouts)
        self._persist()
        return self.layouts

    def replay(self, recording):
        if not isinstance(recording, dict) or set(recording) not in ({"schema_version", "kind", "events"}, {"schema_version", "kind", "events", "profile_id"}):
            raise ValueError("Invalid replay envelope")
        if recording["schema_version"] != 1 or recording["kind"] != "sanitized-simulation-events":
            raise ValueError("Replay accepts simulation events only")
        events = recording["events"]
        if recording.get("profile_id", self.profile_id) != self.profile_id:
            raise ValueError("Select the recording's reference fixture before replay")
        if not isinstance(events, list) or len(events) > 4096:
            raise ValueError("Replay event limit exceeded")
        # Validate on an isolated instance before touching this simulator.
        isolated = Simulator()
        isolated.set_profile(self.profile_id)
        isolated.application.restore(self.config,self.revision,any(tx["status"] in ("unknown", "sent", "verification-failed") for tx in self.journal))
        for event in events:
            if not isinstance(event, dict):
                raise ValueError("Invalid replay event")
            if set(event) == {"event", "name"} and event["event"] == "scenario":
                isolated.set_scenario(event["name"])
            elif set(event) == {"event", "count"} and event["event"] == "step":
                isolated.step(event["count"])
            else:
                raise ValueError("Replay contains a forbidden action")
        if any(r['state'] in ('executing','verifying','indeterminate','recovering') for r in self.application.ledger.records):raise ValueError('Reconcile or recover before replay; history cannot be replaced')
        self.application.reset_timeline();self.trace=[]
        for event in events:
            if event['event']=='scenario':self.set_scenario(event['name'])
            else:self.step(event['count'])
        self.pending.clear();self.native_tokens.clear()
        return self.state()

    def state(self):
        production = self.application.snapshot()
        conditions = self.conditions()
        sensor = self.sensors()
        history=copy.deepcopy(self.application.ledger.records)
        for row in history:
            current=self.config if row['operation']=='configuration' else {'packed_controls':self.packed_audio()}
            row['undo_available']=row['operation'] in ('configuration','audio-adjustment') and self.application.ledger.eligible(row,current,target=self.profile_id,firmware='SIM-1',dependencies={},conditional=row['operation']=='audio-adjustment')
            row['undo_reason']='Restore scoped previous values after verified Park authorization' if row['undo_available'] else 'Intervening changes, target mismatch, uncertain state or unavailable recovery adapter'
        return {"schema_version": 1, "mode": "SIMULATED", "hardware_validated": False,
                "target_context": copy.deepcopy(self.target_context),
                "profile": self.profile, "identity": "SIMULATION ONLY · no real VIN", "transport": "Deterministic simulator",
                "profile_id": self.profile_id, "profiles": KNOWLEDGE["profiles"],
                "scenario": self.scenario, "scenarios": SCENARIOS, "tick": self.tick, "conditions": conditions,
                "production_application": production,
                "sensors": sensor, "modules": production["modules"], "dtcs": production["dtcs"],
                "definitions": [d for i, d in enumerate(DEFINITIONS) if production["configuration_mask"] & (1 << i)], "config": copy.deepcopy(self.config), "factory": DEFAULT_CONFIG,
                "revision": self.revision, "backups": copy.deepcopy(self.backups), "journal": copy.deepcopy(self.journal),
                "services": [{**s, "available": False, "reason": "Documented procedure, applicability and hardware validation required"} for s in SERVICES],
                "layouts": copy.deepcopy(self.layouts), "editing_allowed": production['vehicle_state']['fresh_park'],
                "knowledge": {'statistics':self.knowledge.statistics(),'definitions':[],'on_demand':True},
                "change_history": history, "audio_presets": copy.deepcopy(self.audio_presets),
                "assurance": self.assurance.report(),
                "live_execution": False}

    def simulate_service(self, identifier, authorized):
        if authorized is not True:
            raise ValueError("Authorize this synthetic procedure")
        self.application.service(identifier, authorized)
        return self.state()

    def packed_audio(self):
        audio=self.application.snapshot()['audio'];result=[]
        for values in zip(audio['frequencies'],audio['gains'],audio['q']):result.extend(round(v*100) for v in values)
        result.append(round(audio['preamp']*100));return result

    def undo(self,identifier):
        self.application.require('undo')
        row=next((r for r in self.application.ledger.records if r['id']==identifier),None)
        audio=bool(row and row['operation']=='audio-adjustment')
        current={'packed_controls':self.packed_audio()} if audio else self.config
        if row is None or row['operation'] not in ('configuration','audio-adjustment') or not self.application.ledger.eligible(row,current,target=self.profile_id,firmware='SIM-1',dependencies={},conditional=audio):raise ValueError('Undo conflicts with identity, firmware, current values or intervening changes')
        if audio:
            previous=row['before']['packed_controls'];bands=self.application.snapshot()['audio']['bands']
            if len(previous)!=bands*3+1:raise ValueError('Audio hardware changed; recovery adapter cannot restore this record')
            self.application.next_related=identifier
            return self.application.audio_apply([v/100 for v in previous[:-1:3]],[v/100 for v in previous[1:-1:3]],[v/100 for v in previous[2:-1:3]],previous[-1]/100)
        self.backup(); preview=self.prepare(row['before']);self.application.next_related=identifier
        return self.commit(preview['token'],True)

    def save_audio_preset(self,name):
        self.application.require('audio')
        if not isinstance(name,str) or not name.strip() or len(name)>32 or any(ord(c)<32 for c in name):raise ValueError('Enter a short preset name')
        audio=self.application.snapshot()['audio']
        if not audio['qualified_fixture'] or (name not in self.audio_presets and len(self.audio_presets)>=8):raise ValueError('Qualified fixture and available preset capacity required')
        self.audio_presets[name]={'profile':self.profile_id,'settings':audio};self._persist();return self.state()

    def apply_audio_preset(self,name):
        preset=self.audio_presets.get(name)
        if preset is None or preset['profile']!=self.profile_id:raise ValueError('Preset vehicle mismatch')
        settings=preset['settings']
        if settings['bands']!=self.application.snapshot()['audio']['bands']:raise ValueError('Audio hardware capability mismatch')
        self.application.audio_apply(settings['frequencies'],settings['gains'],settings['q'],settings['preamp']);return self.state()
