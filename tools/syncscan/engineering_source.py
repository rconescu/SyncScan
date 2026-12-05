"""Small pinned free-source acquisition for internal guest engineering.
No build scripts execute. Source inventories are bound to a separately reviewed
tree hash, so editing a file and its local receipt cannot authorize new code.
"""
import hashlib,io,json,tarfile,tempfile,urllib.request
from pathlib import Path,PurePosixPath
from .packages import digest_file
from .integrity import atomic_json

def verified_source(root,*,repository,commit,archive_sha256,tree_sha256,select):
 root=Path(root).absolute()
 if root.is_symlink():raise ValueError('Symlinked engineering source')
 # macOS /var aliases /private/var. Resolve the caller's intended root once;
 # symlinks introduced inside that root are still rejected below.
 root=root.resolve()
 def verify(folder):
  if folder.is_symlink():raise ValueError('Symlinked engineering source')
  index=folder/'provenance.json'
  if index.is_symlink() or index.stat().st_size>1024**2:raise ValueError('Unsafe source inventory')
  receipt=json.loads(index.read_text());files=receipt['files']
  manifest=hashlib.sha256(json.dumps(files,sort_keys=True,separators=(',',':')).encode()).hexdigest()
  if receipt['commit']!=commit or receipt['archive_sha256']!=archive_sha256 or manifest!=tree_sha256:raise ValueError('Unreviewed engineering source inventory')
  for name,sha in files.items():
   rel=PurePosixPath(name);p=folder/rel
   if rel.is_absolute() or '..' in rel.parts or p.resolve()!=p.absolute() or digest_file(p)!=sha:raise ValueError('Engineering source changed')
  for p in folder.rglob('*'):
   if p.is_symlink() or (p.is_file() and str(p.relative_to(folder)) not in {*files,'provenance.json'}):raise ValueError('Unexpected engineering source content')
  return folder
 if root.exists():return verify(root)
 root.parent.mkdir(mode=0o700,parents=True,exist_ok=True)
 url='https://codeload.github.com/'+repository+'/tar.gz/'+commit
 with urllib.request.urlopen(url,timeout=30) as response:blob=response.read(16*1024**2+1)
 if len(blob)>16*1024**2 or hashlib.sha256(blob).hexdigest()!=archive_sha256:raise ValueError('Pinned source archive integrity failed')
 with tempfile.TemporaryDirectory(prefix='.engineering-source-',dir=root.parent) as temporary:
  folder=Path(temporary)/'source';folder.mkdir(mode=0o700);files={};total=0
  with tarfile.open(fileobj=io.BytesIO(blob),mode='r:gz') as archive:
   members=archive.getmembers()
   if len(members)>20000:raise ValueError('Source member limit')
   for member in members:
    parts=PurePosixPath(member.name).parts
    if len(parts)<2:continue
    rel=PurePosixPath(*parts[1:])
    if not select(rel):continue
    if rel.is_absolute() or '..' in rel.parts or not (member.isfile() or member.isdir()) or member.size>1024**2:raise ValueError('Unsafe selected source entry')
    if member.isdir():continue
    if str(rel) in files:raise ValueError('Duplicate source entry')
    data=archive.extractfile(member).read();total+=len(data)
    if total>16*1024**2:raise ValueError('Source expansion limit')
    out=folder/rel;out.parent.mkdir(mode=0o700,parents=True,exist_ok=True);out.write_bytes(data);out.chmod(0o600)
    files[str(rel)]=hashlib.sha256(data).hexdigest()
  atomic_json(folder/'provenance.json',{'url':url,'commit':commit,'archive_sha256':archive_sha256,'source_bytes':total,'files':files})
  verify(folder);folder.rename(root)
 return verify(root)
