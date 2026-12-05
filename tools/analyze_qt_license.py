#!/usr/bin/env python3
"""Static, hash-bound license-build accessor evidence. No Qt instructions run."""
import json,struct
from pathlib import Path
from syncscan.elf_dynamic import dynamic_view
from syncscan.packages import digest_file

SHA='9f0befbf498524fd4e0963c6bfe5477da2841c7239e24986ee1ca7c05a64b791'

def retained():
    root=Path.home()/'Library/Caches/SyncScanEngineering/ifs-tools'
    image=json.loads((root/'nested-analysis.json').read_text())['images']['fordhmi/fordhmi.ifs']
    entry=next(e for e in image['entries'] if e.get('sha256')==SHA)
    path=root/'build/images'/('objects-'+image['source_sha256'][:16])/entry['elf']
    if path.is_symlink() or digest_file(path)!=SHA:raise ValueError('Reviewed QtCore identity changed')
    return path

def analyze():
    raw=retained().read_bytes();view=dynamic_view(raw)
    def offset(address,size=4):
        rows=[p['offset']+address-p['address'] for p in view['loads'] if p['address']<=address and address+size<=p['address']+p['filesz']]
        if len(rows)!=1:raise ValueError('Missing/ambiguous static accessor memory')
        return rows[0]
    def word(address):return struct.unpack_from('<I',raw,offset(address))[0]
    def immediate(word):
        value=word&255;rotate=((word>>8)&15)*2
        return ((value>>rotate)|(value<<(32-rotate)))&0xffffffff if rotate else value
    accessors=[]
    for name,expected in [('_ZN12QLibraryInfo16licensedProductsEv','OpenSource'),('_ZN12QLibraryInfo8licenseeEv','Open Source')]:
        symbol=next(s for s in view['symbols'] if s['name']==name and s['index']);address=symbol['value']
        a,b,c,d,e=word(address),word(address+4),word(address+12),word(address+20),word(address+24)
        if a&0xfffff000!=0xe59f3000 or b&0xfffff000!=0xe59f2000 or c!=0xe08f3003 or d!=0xe0833002 or e&0xfffff000!=0xe2833000:raise ValueError('Actual accessor instruction pattern changed')
        result=(address+20+word(address+8+(a&4095))+word(address+12+(b&4095))+immediate(e))&0xffffffff
        at=offset(result);end=raw.find(b'\0',at,at+128)
        if end<0 or raw[at:end].decode('ascii')!=expected:raise ValueError('Compiled Qt license build value differs')
        accessors.append({'export':name,'address':address,'resolved_string_address':result,'value':expected})
    return {'kind':'static-original-QtCore-open-source-build-evidence','object_sha256':SHA,'object_bytes':len(raw),'accessors':accessors,'Qt_instructions_executed':False,'basis_scope':'Corroborates matching upstream open-source QtCore review; grants no Ford HMI, plugin, QNX runtime or unrelated execution authority.'}

if __name__=='__main__':print(json.dumps(analyze(),indent=2))
