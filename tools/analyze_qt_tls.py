#!/usr/bin/env python3
"""Bounded static evidence of __tls call sites in the retained Qt5Core object.
Never executes original instructions or emits proprietary byte sequences.
"""
import json, struct
from pathlib import Path
from syncscan.elf_dynamic import dynamic_view
from syncscan.packages import digest_file

SHA = '9f0befbf498524fd4e0963c6bfe5477da2841c7239e24986ee1ca7c05a64b791'

def analyze():
    root = Path.home()/'Library/Caches/SyncScanEngineering/ifs-tools'
    image = json.loads((root/'nested-analysis.json').read_text())['images']['fordhmi/fordhmi.ifs']
    entry = next(e for e in image['entries'] if e.get('sha256') == SHA)
    path = root/'build/images'/('objects-'+image['source_sha256'][:16])/entry['elf']
    if path.is_symlink() or digest_file(path)!=SHA:
        raise ValueError('Retained object identity changed')
    raw = path.read_bytes(); view = dynamic_view(raw); tags = view['tags']
    index = next(i for i,s in enumerate(view['symbols']) if s['name']=='__tls')
    segment = next(p for p in view['loads'] if p['address']<=tags[23] and tags[23]+tags[2]<=p['address']+p['filesz'])
    start = segment['offset']+tags[23]-segment['address']; targets=[]
    for at in range(start,start+tags[2],8):
        target, info = struct.unpack_from('<II',raw,at)
        if info>>8==index and info&255==22:
            targets.append(target)
    def immediate(word):
        value=word&255; rotate=((word>>8)&15)*2
        return ((value>>rotate)|(value<<(32-rotate)))&0xffffffff if rotate else value
    stubs=[]; calls=[]
    code=[s for s in view['loads'] if s['flags']&1]
    for s in code:
        for at in range(s['offset'],s['offset']+s['filesz']-12,4):
            a,b,c=struct.unpack_from('<III',raw,at); pc=s['address']+at-s['offset']
            if a&0xfffff000==0xe28fc000 and b&0xfffff000==0xe28cc000 and c&0xfffff000==0xe5bcf000 and pc+8+immediate(a)+immediate(b)+(c&4095) in targets:
                stubs.append(pc)
    for s in code:
        for at in range(s['offset'],s['offset']+s['filesz']-40,4):
            word=struct.unpack_from('<I',raw,at)[0];pc=s['address']+at-s['offset'];delta=(word&0xffffff)<<2
            if delta&(1<<25): delta-=1<<26
            if word&0x0f000000==0x0b000000 and pc+8+delta in stubs:
                accesses=[]
                # Direct word loads/stores from returned r0, or its MOV alias;
                # bounded basic-block evidence, not whole-program data flow.
                aliases={0}
                for offset in range(4,40,4):
                    w=struct.unpack_from('<I',raw,at+offset)[0]
                    if w&0x0fe00ff0==0x01a00000 and w&15 in aliases:
                        aliases.add((w>>12)&15)
                    if w&0x0e500000 in (0x04100000,0x04000000) and (w>>16)&15 in aliases:
                        accesses.append({'address':pc+offset,'offset':w&4095,'load':bool(w&(1<<20))})
                calls.append({'address':pc,'following_direct_accesses':accesses})
    if len(stubs)!=1 or not calls:
        raise ValueError('Expected actual TLS import/call evidence absent')
    return {'kind':'static-verified-QtCore-TLS-interface-observation','object_sha256':SHA,'object_bytes':len(raw),'PLT_stubs':stubs,'calls':calls,'executed':False,'complete_QNX_layout':False,'interpretation':'Observed offset48 is a cleanup-chain pointer by data flow; other prefix fields and cancellation semantics are not qualified.'}

if __name__=='__main__':
    print(json.dumps(analyze(),indent=2))
