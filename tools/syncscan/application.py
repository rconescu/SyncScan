"""Typed host bridge to the production C application; no alternate state engine."""
import ctypes as C
import json
import tempfile
import weakref
from pathlib import Path
from .assurance import Ledger, ACTIVITIES

from .native import Native
from .integrity import read_json
from .package import ROOT

DEFINITIONS = read_json(ROOT / "data/knowledge.json")["configuration_definitions"]


class Application:
    def __init__(self, profile=None, mode=1, storage=None, apim_only=False):
        profile = profile or ("apim-only" if apim_only else read_json(ROOT / "data/knowledge.json")["profiles"][0]["id"])
        self.handle = None
        self.temporary = tempfile.TemporaryDirectory(prefix='syncscan-journal-') if storage is None else None
        self.ledger = Ledger(Path(self.temporary.name) if self.temporary else storage)
        self.target = profile
        self.last_transaction = None
        self.next_related = None
        self.journal_error = None
        self.native = Native()
        self.lib = self.native.lib
        pointer, integer, unsigned = C.c_void_p, C.c_int, C.c_uint
        signatures = {
            "ss_app_create_apim": ([integer],pointer),
            "ss_app_environment": ([pointer,integer],integer),
            "ss_app_homebrew_check": ([pointer],integer),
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
            "ss_app_check_operation": ([pointer, integer], integer),
            "ss_app_storage_available": ([pointer,C.c_uint64], integer),
            "ss_app_storage_model": ([pointer,C.c_uint64,C.c_uint64], integer),
            "ss_app_warning": ([pointer,unsigned,unsigned,integer], integer),
            "ss_app_dismiss_warning": ([pointer,unsigned], integer),
            "ss_app_audio_hardware": ([pointer,integer], integer),
            "ss_app_audio_apply": ([pointer,integer,C.POINTER(C.c_double),C.POINTER(C.c_double),C.POINTER(C.c_double),C.c_size_t,C.c_double],integer),
            "ss_app_last_error": ([pointer], integer),
        }
        for name, (args, result) in signatures.items():
            function = getattr(self.lib, name); function.argtypes = args; function.restype = result
        self.handle = self.lib.ss_app_create_apim(mode) if apim_only else self.lib.ss_app_create(mode, profile.encode())
        if not self.handle:
            raise ValueError("Unknown application mode/profile or invalid definition catalog")
        callback = C.CFUNCTYPE(C.c_int,C.c_void_p,C.c_int,C.POINTER(C.c_int),C.POINTER(C.c_int),C.c_size_t,C.c_uint,C.c_uint)
        owner=weakref.ref(self)
        def journal(_context, stage, before, intended, count, mask, revision):
            self=owner()
            if self is None:return 0
            try:
                if stage in (0,10,20):
                    def decoded(values):
                        return {d['id']:bool(values[i]) if d['type']=='boolean' else d['values'][values[i]] if d['type']=='enum' else values[i] for i,d in enumerate(DEFINITIONS) if mask & (1<<i)}
                    row=self.ledger.create(target=self.target,module='SIM-BCM' if stage==0 else 'SIM-DSP' if stage==10 else 'SIM-ECU',firmware='SIM-1',operation='configuration' if stage==0 else 'audio-adjustment' if stage==10 else 'synthetic-service',before=decoded(before) if stage==0 else {'packed_controls':[before[i] for i in range(count)]},intended=decoded(intended) if stage==0 else {'packed_controls':[intended[i] for i in range(count)]},related=self.next_related,reversible='reversible' if stage==0 else 'conditionally-reversible' if stage==10 else 'unknown')
                    row['revision']=revision
                    row['definition_revision']=self.snapshot()['definition_revision']
                    self.next_related=None
                    self.ledger.begin(row,self.snapshot()['vehicle_state'])
                    self.last_transaction=row
                else:
                    self.ledger.finish(self.last_transaction,readback=stage in (2,12,22),communication=stage not in (3,13,23))
                return 1
            except (ValueError,OSError) as e:
                self.journal_error=str(e); return 0
        self.journal_callback=callback(journal)
        self.lib.ss_app_journal.argtypes=[pointer,callback,pointer]
        self.lib.ss_app_journal(self.handle,self.journal_callback,None)

    def close(self):
        if self.handle:
            self.lib.ss_app_destroy(self.handle); self.handle = None
        if getattr(self,"temporary",None):self.temporary.cleanup()

    def __del__(self):
        self.close()

    def check(self, result):
        if result != 1:
            code = self.lib.ss_app_last_error(self.handle)
            message=self.journal_error or (self.lib.ss_guard_message(code).decode() if code else "Shared application rejected the input")
            self.journal_error=None
            raise ValueError(message)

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

    def select_profile(self, profile):
        self.check(self.lib.ss_app_select_profile(self.handle, profile.encode())); self.target=profile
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
    def reconcile(self):
        self.require('passive-view' if self.snapshot().get('apim_only') else 'active-diagnostics')
        if not self.snapshot()['vehicle_state']['fresh_park']:raise ValueError('Fresh Park required for reconciliation')
        for row in self.ledger.records:
            if row['state'] in ('executing','verifying','indeterminate','recovering'):
                if row['operation']=='configuration':current={k:self.config()[k] for k in row['intended']}
                elif row['operation']=='audio-adjustment':
                    audio=self.snapshot()['audio'];packed=[]
                    for f,g,q in zip(audio['frequencies'],audio['gains'],audio['q']):packed.extend(round(v*100) for v in (f,g,q))
                    packed.append(round(audio['preamp']*100));current={'packed_controls':packed}
                elif row['operation']=='synthetic-service':
                    service=self.snapshot()['service'];current={'packed_controls':[service['phase'],service['result']]}
                elif row['operation'] in ('application-installation','application-recovery'):
                    raise ValueError('Installation recovery required: open Storage Manager and choose Test Independent Recovery. Configuration read-back cannot restore application files.')
                else:raise ValueError('Operation-specific readback adapter unavailable')
                self.ledger.reconcile(row,current); self.ledger.acknowledge_reconciled(row)
        self.check(self.lib.ss_app_reconcile(self.handle))
    def require(self,activity):self.check(self.lib.ss_app_check_operation(self.handle,ACTIVITIES.index(activity)))
    def storage_available(self,available):
        if type(available) is not int or not 0<=available<2**63:raise ValueError('Invalid storage fixture')
        self.check(self.lib.ss_app_storage_available(self.handle,available))

    def storage_model(self,total,available):
        if type(total) is not int or type(available) is not int or not 0<=available<=total<2**63 or total==0:raise ValueError('Invalid observed capacity')
        self.check(self.lib.ss_app_storage_model(self.handle,total,available))
    def warning(self,identifier,active=True):
        if type(identifier) is not int or not 1<=identifier<=64 or type(active) is not bool:raise ValueError('Invalid observed warning')
        return bool(self.lib.ss_app_warning(self.handle,identifier,1,active))
    def dismiss_warning(self,identifier):
        if type(identifier) is not int or not 1<=identifier<=64:raise ValueError('Invalid warning')
        return bool(self.lib.ss_app_dismiss_warning(self.handle,identifier))
    def audio_hardware(self,bands):
        if type(bands) is not int or bands not in (0,3,5):raise ValueError('Unknown audio fixture')
        self.check(self.lib.ss_app_audio_hardware(self.handle,bands))
    def audio_apply(self,frequencies,gains,q,preamp,source=4):
        self.require('audio')
        if type(preamp) not in (int,float) or type(source) is not int or source not in (1,2,4,8,16):raise ValueError('Invalid audio source or preamp')
        if not all(isinstance(v,list) and 1<=len(v)<=16 and all(type(x) in (int,float) for x in v) for v in (frequencies,gains,q)) or len({len(frequencies),len(gains),len(q)})!=1:raise ValueError('Invalid audio bands')
        values=[(C.c_double*len(v))(*v) for v in (frequencies,gains,q)]
        self.check(self.lib.ss_app_audio_apply(self.handle,source,*values,len(gains),preamp))
        return self.last_transaction

    def service(self, identifier, authorized):self.check(self.lib.ss_app_start_service(self.handle,identifier.encode(),authorized is True))
    def receive(self, network, source, payload, time_ms):
        raw=bytes(payload)
        self.check(self.lib.ss_app_receive(self.handle,network,source,(C.c_ubyte*len(raw)).from_buffer_copy(raw),len(raw),time_ms))

    def environment(self,homebrew=False):self.check(self.lib.ss_app_environment(self.handle,homebrew is True))
    def homebrew_permission(self):self.check(self.lib.ss_app_homebrew_check(self.handle))
