"""Bounded summaries of emulator output; observations never execution authority."""
import re
MAX_BYTES=65536

def summarize(raw):
    if not isinstance(raw,bytes) or len(raw)>MAX_BYTES:raise ValueError('Boot trace byte limit')
    events={};stages=[];first=None;unsupported=None
    for line in raw.decode('utf-8',errors='replace').splitlines():
        if len(line)>4096:raise ValueError('Boot trace line limit')
        match=re.search(r'(SS_MMIO_UNSUPPORTED .+|Invalid (?:read|write) at addr .+|SS_COMPAT_REJECT:.+|SS_COMPAT_EXCEPTION .+|Taking exception \d+ \[(?:Undefined Instruction|Data Abort|Prefetch Abort)\].*|Initramfs unpacking failed:.+|Kernel panic - .+)',line)
        if match:
            key=match[1]
            if key not in events and len(events)>=128:raise ValueError('Boot trace distinct-event limit')
            events[key]=events.get(key,0)+1
            if key.startswith(("SS_MMIO_UNSUPPORTED","Invalid read","Invalid write")):
                if unsupported is None:unsupported=key
            elif first is None:first=key
        if line.startswith('SS_') and not line.startswith(('SS_COMPAT_REJECT','SS_COMPAT_EXCEPTION','SS_MMIO_UNSUPPORTED')):
            stage=line.split()[0]
            if stage not in stages:
                if len(stages)==64:raise ValueError('Boot trace stage limit')
                stages.append(stage)
    return {'trace_bytes':len(raw),'stages_observed':stages,'first_failure':first,'first_unsupported_access':unsupported,'deduplicated_events':[{'event':k,'count':v} for k,v in events.items()],'QNX_or_Ford_boot_proven':False}
