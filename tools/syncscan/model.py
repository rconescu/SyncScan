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

KNOWLEDGE = read_json(ROOT / "data/knowledge.json")
if (KNOWLEDGE.get("schema_version") != 1 or KNOWLEDGE.get("kind") != "authored-simulation-knowledge"
        or KNOWLEDGE.get("hardware_validated") is not False):
    raise ValueError("Only authored simulation knowledge is accepted by this simulator")

SCENARIOS = ("parked", "driving", "low-voltage", "ignition-off", "disconnect",
             "timeout", "malformed", "interrupted-write", "readback-mismatch")
MODULES = KNOWLEDGE["modules"]
DEFAULT_CONFIG = KNOWLEDGE["configuration_defaults"]
DEFINITIONS = KNOWLEDGE["configuration_definitions"]
SERVICES = KNOWLEDGE["service_inventory"]


def digest(value):
    return hashlib.sha256(json.dumps(value, sort_keys=True, separators=(",", ":"), allow_nan=False).encode()).hexdigest()


class Simulator:
    def __init__(self, storage=None):
        self.native = Native()
        self.storage = Path(storage) if storage else None
        self.tick = 0
        self.scenario = "parked"
        self.profile = "2016 Ford F-150 · synthetic fixture"
        self.profile_id = "sim-f150-2016"
        self.config = copy.deepcopy(DEFAULT_CONFIG)
        self.revision = 0
        self.backups = []
        self.journal = []
        self.pending = {}
        self.trace = []
        self.layouts = [{"name": "Overview", "pids": ["rpm", "speed", "coolant", "voltage"]}]
        if self.storage and self.storage.exists():
            saved = read_json(self.storage)
            if saved.get("schema_version") != 1 or saved.get("kind") != "simulation-state":
                raise ValueError("Unsupported simulator state")
            self.config = self._validate_changes(saved["config"], complete=True)
            self.revision = saved["revision"]
            self.backups = saved["backups"]
            self.journal = saved["journal"]
            self.layouts = self._validate_layouts(saved["layouts"])
            self.profile_id = saved.get("profile_id", "sim-f150-2016")
            profile = next((p for p in KNOWLEDGE["profiles"] if p["id"] == self.profile_id), None)
            if profile is None:
                raise ValueError("Unknown saved simulation profile")
            self.profile = profile["name"] + " · synthetic fixture"
            for tx in self.journal:
                if tx["status"] == "sent":
                    tx["status"] = "unknown"
            self._persist()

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
                "journal": self.journal, "layouts": self.layouts, "profile_id": self.profile_id})

    def set_profile(self, profile_id):
        profile = next((p for p in KNOWLEDGE["profiles"] if p["id"] == profile_id), None)
        if profile is None:
            raise ValueError("Unknown simulation profile")
        if any(tx["status"] in ("unknown", "sent", "verification-failed") for tx in self.journal):
            raise ValueError("Reconcile the previous vehicle before changing profiles")
        if profile_id != self.profile_id:
            self.profile_id = profile_id
            self.profile = profile["name"] + " · synthetic fixture"
            self.config = copy.deepcopy(DEFAULT_CONFIG)
            self.revision += 1
            self.pending.clear()
            self.tick = 0
            self.scenario = "parked"
            self.trace = []
            self._persist()
        return self.state()

    def conditions(self):
        return {"connected": self.scenario != "disconnect", "voltage": 11.5 if self.scenario == "low-voltage" else 13.8,
                "stationary": self.scenario != "driving", "ignition": self.scenario != "ignition-off",
                "stable": self.scenario not in ("timeout", "malformed")}

    def _guard(self, backup=True):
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
        self.scenario = name
        self.pending.clear()
        return self.state()

    def _record(self, event):
        if len(self.trace) >= 4096:
            raise ValueError("Recording is full; export it and start a new recording")
        self.trace.append(event)

    def reset_recording(self):
        self.tick = 0
        self.scenario = "parked"
        self.trace = []
        self.pending.clear()
        return self.state()

    def step(self, count=1):
        if type(count) is not int or not 1 <= count <= 120:
            raise ValueError("Tick count must be 1 through 120")
        self._record({"event": "step", "count": count})
        self.tick += count
        self.pending = {key: p for key, p in self.pending.items() if self.tick <= p["expires_tick"]}
        return self.state()

    def sensors(self):
        if not self.conditions()["connected"] or not self.conditions()["ignition"]:
            return {"available": False, "reason": "Disconnected" if self.scenario == "disconnect" else "Ignition off"}
        if self.scenario in ("timeout", "malformed"):
            return {"available": False, "reason": "Response timeout" if self.scenario == "timeout" else "Malformed response rejected"}
        rpm = (780 + (self.tick % 10) * 12) if self.scenario != "driving" else (1600 + (self.tick % 20) * 50)
        encoded = rpm * 4
        return {"available": True, "rpm": self.native.decode([0x41, 0x0c, encoded >> 8, encoded & 255]),
                "speed": self.native.decode([0x41, 0x0d, 50 + self.tick % 15 if self.scenario == "driving" else 0]),
                "coolant": self.native.decode([0x41, 0x05, 128 + self.tick % 4]),
                "voltage": self.conditions()["voltage"], "tick": self.tick, "source": "synthetic OBD payloads / portable C decoder"}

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
        return item

    def prepare(self, changes):
        if len(self.journal) >= 256:
            raise ValueError("Simulation journal limit reached; export the report before archiving this simulation")
        changes = self._validate_changes(changes)
        current_backup = next((b for b in reversed(self.backups) if b["revision"] == self.revision
                               and b["profile"] == self.profile and b["sha256"] == digest(self.config)
                               and b["sha256"] == digest(b["values"])), None)
        self._guard(backup=current_backup is not None)
        token = secrets.token_urlsafe(24)
        preview = {"revision": self.revision, "profile": self.profile, "module": "SIM-BCM", "firmware": "SIM-1",
                   "changes": changes, "before": copy.deepcopy(self.config), "backup_id": current_backup["id"],
                   "expires_tick": self.tick + 30}
        self.pending.clear()
        self.pending[token] = preview
        return {"token": token, "preview": copy.deepcopy(preview), "simulated": True}

    def commit(self, token, authorized):
        if authorized is not True:
            raise ValueError("Explicit authorization of this preview is required")
        preview = self.pending.pop(token, None) if isinstance(token, str) else None
        if not preview or self.tick > preview["expires_tick"]:
            raise ValueError("Preview expired or already used; prepare a new operation")
        self._guard()
        if preview["revision"] != self.revision or preview["profile"] != self.profile or preview["before"] != self.config:
            raise ValueError("Vehicle, module or configuration changed after preview")
        tx = {"id": len(self.journal) + 1, **preview, "status": "sent", "simulated": True}
        self.journal.append(tx)
        self._persist()  # Durable intent before applying any simulated value.
        self.config.update(preview["changes"])
        self.revision += 1
        self.pending.clear()
        if self.scenario == "interrupted-write":
            tx["status"] = "unknown"
            self.scenario = "disconnect"
        elif self.scenario == "readback-mismatch":
            tx["status"] = "verification-failed"
        else:
            tx["status"] = "verified"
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
        self._persist()
        return copy.deepcopy(self.journal)

    @staticmethod
    def _validate_layouts(layouts):
        if not isinstance(layouts, list) or not 1 <= len(layouts) <= 8:
            raise ValueError("Save between 1 and 8 dashboard pages")
        for layout in layouts:
            if (not isinstance(layout, dict) or set(layout) != {"name", "pids"}
                    or not isinstance(layout["name"], str) or not 1 <= len(layout["name"]) <= 32
                    or any(ord(c) < 32 for c in layout["name"])
                    or not isinstance(layout["pids"], list) or not 1 <= len(layout["pids"]) <= 4
                    or any(pid not in ("rpm", "speed", "coolant", "voltage") for pid in layout["pids"])
                    or len(set(layout["pids"])) != len(layout["pids"])):
                raise ValueError("Invalid dashboard layout")
        return copy.deepcopy(layouts)

    def save_layouts(self, layouts):
        if not self.conditions()["stationary"]:
            raise ValueError("Park before editing a dashboard")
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
        for event in events:
            if not isinstance(event, dict):
                raise ValueError("Invalid replay event")
            if set(event) == {"event", "name"} and event["event"] == "scenario":
                isolated.set_scenario(event["name"])
            elif set(event) == {"event", "count"} and event["event"] == "step":
                isolated.step(event["count"])
            else:
                raise ValueError("Replay contains a forbidden action")
        self.tick, self.scenario, self.trace = isolated.tick, isolated.scenario, isolated.trace
        self.pending.clear()
        return self.state()

    def state(self):
        conditions = self.conditions()
        sensor = self.sensors()
        return {"schema_version": 1, "mode": "SIMULATED", "hardware_validated": False,
                "profile": self.profile, "identity": "SIMULATION ONLY · no real VIN", "transport": "Deterministic simulator",
                "profile_id": self.profile_id, "profiles": KNOWLEDGE["profiles"],
                "scenario": self.scenario, "scenarios": SCENARIOS, "tick": self.tick, "conditions": conditions,
                "sensors": sensor, "modules": [{**m, "available": sensor["available"], "validation": "synthetic fixture"} for m in MODULES],
                "dtcs": [{"code": "P0128", "module": "SIM-PCM", "status": "synthetic current",
                          "description": "Coolant thermostat temperature below regulating temperature", "cause": "Not determined"}],
                "definitions": DEFINITIONS, "config": copy.deepcopy(self.config), "factory": DEFAULT_CONFIG,
                "revision": self.revision, "backups": copy.deepcopy(self.backups), "journal": copy.deepcopy(self.journal),
                "services": [{**s, "available": False, "reason": "Documented procedure, applicability and hardware validation required"} for s in SERVICES],
                "layouts": copy.deepcopy(self.layouts), "editing_allowed": conditions["stationary"],
                "live_execution": False}
