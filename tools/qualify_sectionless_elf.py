#!/usr/bin/env python3
"""Actual owned ELF tests for legitimate absent vs malformed section tables."""
import json,struct
from pathlib import Path
from qualify_runtime_services import RuntimeExperiment
from syncscan.integrity import atomic_json
from syncscan.package import ROOT
from syncscan.packages import digest_file

def qualify():
    ex=RuntimeExperiment();p=ex.program(ex.folder/'screen_probe.c','sectionless-source');raw=p.read_bytes();runtime=ex.runtime(True);records={}
    def run(name,data,status,marker):
        target=ex.folder/('sectionless-'+name+'.elf');target.write_bytes(data);ex.owned[target]=digest_file(target);out=ex.execute(target,runtime,status,'sectionless-'+name)
        if marker not in out:raise ValueError('Absent/malformed section boundary failed: '+name)
        records[name]={'program_sha256':digest_file(target),'output':out,'exit_status':status}
    absent=bytearray(raw);struct.pack_into('<I',absent,32,0);struct.pack_into('<HHH',absent,46,0,0,0)
    run('valid-absent',absent,0,'SS_SCREEN_CONTEXT_LIFETIME_PASS')
    legacy=bytearray(absent);struct.pack_into('<H',legacy,46,40);run('valid-absent-width40',legacy,0,'SS_SCREEN_CONTEXT_LIFETIME_PASS')
    for name,offset,form,value in [('bad-width',46,'H',12),('missing-offset-with-count',48,'H',1),('orphan-name-index',50,'H',1),('out-of-file-offset',32,'I',len(raw)+4),('extended-count-unsupported',32,'I',52)]:
        bad=bytearray(absent);struct.pack_into('<'+form,bad,offset,value);run(name,bad,80,'SS_COMPAT_REJECT:section bounds')
    report={'kind':'actual-ARM-absent-ELF-section-header-boundaries','records':records,'original_program_sha256':digest_file(p),'runtime_sha256':digest_file(runtime),'dynamic_hash_still_required':True,'QNX':False,'source_sha256':{str(p.relative_to(ROOT)):digest_file(p) for p in [ROOT/'emulation/compat/runtime.c',Path(__file__)]}};atomic_json(ex.t.root/'sectionless-qualification.json',report);return report

if __name__=='__main__':print(json.dumps(qualify(),indent=2))
