"""Typed host bridge to the production C application; no alternate state engine."""
import ctypes as C
import json

from .native import Native
from .integrity import read_json
from .package import ROOT

DEFINITIONS = read_json(ROOT / "data/knowledge.json")["configuration_definitions"]


class Application:
    def __init__(self, profile=None, mode=1):
        profile = profile or read_json(ROOT / "data/knowledge.json")["profiles"][0]["id"]
        self.handle = None
        self.native = Native()
        self.lib = self.native.lib
        pointer, integer, unsigned = C.c_void_p, C.c_int, C.c_uint
        signatures = {
            "ss_app_create": ([integer, C.c_char_p], pointer),
            "ss_app_destroy": ([pointer], None),
            "ss_app_snapshot": ([pointer, C.c_char_p, C.c_size_t], C.c_size_t),
            "ss_app_select_profile": ([pointer, C.c_char_p], integer),
            "ss_app_scenario": ([pointer, integer], integer),
            "ss_app_step": ([pointer, unsigned], integer),
            "ss_app_reset_timeline": ([pointer], integer),
            "ss_app_navigate": ([pointer, integer], integer),
            "ss_app_restore": ([pointer, C.POINTER(integer), C.c_size_t, unsigned, integer], integer),
            "ss_app_backup": ([pointer], integer),
            "ss_app_prepare": ([pointer, unsigned, C.POINTER(integer), C.c_size_t, integer], C.c_uint64),
            "ss_app_commit": ([pointer, C.c_uint64, integer], integer),
            "ss_app_reconcile": ([pointer], integer),
            "ss_app_start_service": ([pointer, C.c_char_p, integer], integer),
            "ss_app_receive": ([pointer, integer, unsigned, C.POINTER(C.c_ubyte), C.c_size_t, C.c_uint64], integer),
            "ss_app_last_error": ([pointer], integer),
        }
        for name, (args, result) in signatures.items():
            function = getattr(self.lib, name); function.argtypes = args; function.restype = result
        self.handle = self.lib.ss_app_create(mode, profile.encode())
        if not self.handle:
            raise ValueError("Unknown application mode/profile or invalid definition catalog")

    def close(self):
        if self.handle:
            self.lib.ss_app_destroy(self.handle); self.handle = None

    def __del__(self):
        self.close()

    def check(self, result):
        if result != 1:
            code = self.lib.ss_app_last_error(self.handle)
            raise ValueError(self.lib.ss_guard_message(code).decode() if code else "Shared application rejected the input")

    def snapshot(self):
        buffer = C.create_string_buffer(16384)
        if not self.lib.ss_app_snapshot(self.handle, buffer, len(buffer)):
            raise ValueError("Shared application snapshot exceeded its bound")
        return json.loads(buffer.value)

    @staticmethod
    def encode(values):
        output = []
        if set(values) != {d["id"] for d in DEFINITIONS}:
            raise ValueError("Incomplete configuration")
        for d in DEFINITIONS:
            value = values[d["id"]]
            if d["type"] == "boolean":
                if type(value) is not bool: raise ValueError("Boolean configuration expected")
                value = int(value)
            elif d["type"] == "enum":
                if value not in d["values"]: raise ValueError("Unknown enum configuration")
                value = d["values"].index(value)
            elif type(value) is not int or not d["min"] <= value <= d["max"]:
                raise ValueError("Configuration range rejected")
            output.append(value)
        return (C.c_int * len(output))(*output)

    def config(self):
        values = self.snapshot()["config_values"]
        return {d["id"]: bool(value) if d["type"] == "boolean" else d["values"][value] if d["type"] == "enum" else value for d, value in zip(DEFINITIONS, values)}

    def restore(self, values, revision, blocked):
        if type(revision) is not int or not 0 <= revision <= 0xffffffff or type(blocked) is not bool:
            raise ValueError("Invalid application persistence state")
        encoded = self.encode(values)
        self.check(self.lib.ss_app_restore(self.handle, encoded, len(encoded), revision, blocked))

    def select_profile(self, profile): self.check(self.lib.ss_app_select_profile(self.handle, profile.encode()))
    def scenario(self, scenario): self.check(self.lib.ss_app_scenario(self.handle, scenario))
    def step(self, count):
        if type(count) is not int or not 1 <= count <= 120: raise ValueError("Tick count must be 1 through 120")
        self.check(self.lib.ss_app_step(self.handle, count))
    def navigate(self, menu): self.check(self.lib.ss_app_navigate(self.handle, menu))
    def reset_timeline(self): self.check(self.lib.ss_app_reset_timeline(self.handle))
    def backup(self): self.check(self.lib.ss_app_backup(self.handle))
    def prepare(self, changes, archived_backup):
        values = self.config(); values.update(changes)
        encoded = self.encode(values)
        mask = sum(1 << i for i, d in enumerate(DEFINITIONS) if d["id"] in changes)
        token = self.lib.ss_app_prepare(self.handle, mask, encoded, len(encoded), archived_backup is True)
        if not token: self.check(-1)
        return token
    def commit(self, token, authorized): self.check(self.lib.ss_app_commit(self.handle, token, authorized is True))
    def reconcile(self): self.check(self.lib.ss_app_reconcile(self.handle))
    def service(self, identifier, authorized): self.check(self.lib.ss_app_start_service(self.handle, identifier.encode(), authorized is True))
    def receive(self, network, source, payload, time_ms):
        raw = bytes(payload)
        self.check(self.lib.ss_app_receive(self.handle, network, source, (C.c_ubyte * len(raw)).from_buffer_copy(raw), len(raw), time_ms))
