#!/usr/bin/env python3
"""Verify reused free target runtime trees against pinned source archives.
Does not acquire material, execute source, install files or modify extracted trees.
"""
import hashlib,json,tarfile
from pathlib import Path
from syncscan.package import ROOT
from syncscan.qnx_toolchain import Toolchain,recipe
from syncscan.packages import digest_file
from syncscan.integrity import atomic_json

def verify():
 t=Toolchain();newlib=json.loads((ROOT/'data/native-cxx-runtime.json').read_text())['sources'][0];gcc=next(s for s in recipe()['sources'] if s['id']=='gcc-qnx-11.2.0');results=[]
 for spec,prefixes in [(gcc,('libstdc++-v3/','libgcc/','gcc/ginclude/','config/','COPYING3','COPYING.RUNTIME','config.guess','config.sub','install-sh','missing','mkinstalldirs','ltmain.sh')),(newlib,('newlib/','config/','COPYING.NEWLIB','configure','config.guess','config.sub','install-sh','missing','mkinstalldirs','ltmain.sh'))]:
  archive=t.root/spec['archive'];source=t.root/'sources'/spec['prefix'];hashes={};bytes_=0
  if archive.is_symlink() or archive.stat().st_size!=spec['bytes'] or digest_file(archive)!=spec['sha256']:raise ValueError('Pinned free source archive changed')
  with tarfile.open(archive,'r|gz') as tar:
   for member in tar:
    relative=member.name.removeprefix(spec['prefix']+'/')
    if not member.isfile() or not any(relative.startswith(p) if p.endswith('/') else relative==p for p in prefixes):continue
    local=source/relative
    if local.is_symlink() or not local.is_file():raise ValueError('Missing/redirected free runtime source: '+relative)
    content=tar.extractfile(member).read()
    if local.read_bytes()!=content:raise ValueError('Free runtime source changed: '+relative)
    hashes[relative]=hashlib.sha256(content).hexdigest();bytes_+=len(content)
  if not hashes:raise ValueError('No free runtime sources verified')
  results.append({'source':spec['id'],'archive_sha256':spec['sha256'],'verified_regular_files':len(hashes),'verified_bytes':bytes_,'selected_paths_and_hashes_sha256':hashlib.sha256(json.dumps(hashes,sort_keys=True,separators=(',',':')).encode()).hexdigest(),'selected_components':prefixes,'generated_private_configuration_excluded':True})
 report={'kind':'pinned-free-target-runtime-source-recheck','sources':results,'QNX_SDK':False,'proprietary_source':False};atomic_json(t.root/'free-runtime-source-recheck.json',report);return report
if __name__=='__main__':print(json.dumps(verify(),indent=2))
