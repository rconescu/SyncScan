"""Inert, bounded reference-package extraction and ELF dependency inspection.

No installer, guest executable, archive hook, mount helper or downloaded command
is ever invoked. Structural ABI evidence is not a runtime or license grant.
"""
from contextlib import contextmanager
import bz2
import gzip
import hashlib
import json
import lzma
import os
from pathlib import Path, PurePosixPath
import re
import shutil
import stat
import struct
import tarfile
import tempfile
import time
import unicodedata
import zipfile

from .integrity import atomic_json, sync_directory
from .packages import digest_file

MAX_ELF=256*1024**2
MAX_ENTRIES=4096
MAX_EXPANDED=512*1024**2
PART=re.compile(r'([A-Z0-9]{4}-14G[0-9]{3}-[A-Z0-9]{2,4})(?:_[0-9]{6,20})?\.TAR\.GZ',re.I)
MACHINES={3:'x86',20:'PowerPC',21:'PowerPC64',40:'ARM',62:'x86_64',183:'AArch64',243:'RISC-V'}


def _regular(path,limit):
    path=Path(path)
    # Standard macOS /tmp and /var aliases are allowed; archive-created links are not.
    if any(p.is_symlink() and str(p) not in ('/tmp','/var') for p in path.parents):raise ValueError('Symlinked reference path')
    fd=os.open(path,os.O_RDONLY|os.O_NOFOLLOW|os.O_NONBLOCK)
    stream=os.fdopen(fd,'rb')
    info=os.fstat(stream.fileno())
    if not stat.S_ISREG(info.st_mode) or info.st_size>limit:
        stream.close();raise ValueError('Reference input must be a bounded regular file')
    return stream,info


def inspect_elf(path):
    """Parse ELF program headers and dynamic names without loading the binary."""
    stream,info=_regular(path,MAX_ELF)
    with stream:
        def read(offset,size):
            if type(offset) is not int or type(size) is not int or offset<0 or size<0 or offset+size>info.st_size:raise ValueError('ELF file range exceeded')
            stream.seek(offset);raw=stream.read(size)
            if len(raw)!=size:raise ValueError('ELF changed/truncated during inspection')
            return raw
        ident=read(0,16)
        if ident[:4]!=b'\x7fELF' or ident[4] not in (1,2) or ident[5] not in (1,2) or ident[6]!=1:raise ValueError('Unsupported ELF identity')
        bits=32 if ident[4]==1 else 64;endian='<' if ident[5]==1 else '>'
        fmt=endian+('HHIIIIIHHHHHH' if bits==32 else 'HHIQQQIHHHHHH')
        header=struct.unpack(fmt,read(16,struct.calcsize(fmt)))
        kind,machine,version,entry,phoff,shoff,flags,ehsize,phentsize,phnum,*_=header
        expected=52 if bits==32 else 64;phsize=32 if bits==32 else 56
        if version!=1 or ehsize!=expected or phnum>1024 or (phnum and phentsize!=phsize):raise ValueError('Unsupported ELF header/table bounds')
        if phnum and (phoff<expected or phoff+phnum*phentsize>info.st_size):raise ValueError('ELF program table outside file')
        loads=[];dynamics=[];interpreter=None
        for i in range(phnum):
            raw=read(phoff+i*phentsize,phentsize)
            if bits==32:p_type,offset,vaddr,paddr,filesz,memsz,p_flags,align=struct.unpack(endian+'IIIIIIII',raw)
            else:p_type,p_flags,offset,vaddr,paddr,filesz,memsz,align=struct.unpack(endian+'IIQQQQQQ',raw)
            if offset+filesz>info.st_size or (p_type==1 and filesz>memsz):raise ValueError('ELF segment outside file/memory')
            if p_type==1:loads.append((vaddr,offset,filesz))
            if p_type==2:dynamics.append((offset,filesz))
            if p_type==3:
                if interpreter is not None or not 2<=filesz<=4096:raise ValueError('Invalid ELF interpreter')
                value=read(offset,filesz)
                if not value.endswith(b'\0') or b'\0' in value[:-1]:raise ValueError('Invalid ELF interpreter string')
                interpreter=_text(value[:-1])
        if len(dynamics)>1:raise ValueError('Multiple ELF dynamic segments')
        tags={};needed_offsets=[];dynfmt=endian+('iI' if bits==32 else 'qQ');dynsize=struct.calcsize(dynfmt)
        if dynamics:
            offset,size=dynamics[0]
            if size>65536 or size%dynsize:raise ValueError('ELF dynamic table limit exceeded')
            terminated=False
            for at in range(offset,offset+size,dynsize):
                tag,value=struct.unpack(dynfmt,read(at,dynsize))
                if tag==0:terminated=True;break
                if tag==1:
                    needed_offsets.append(value)
                    if len(needed_offsets)>256:raise ValueError('Excessive ELF dependencies')
                elif tag in (5,10,14,15,29):
                    if tag in tags:raise ValueError('Duplicate ELF dynamic singleton')
                    tags[tag]=value
            if not terminated:raise ValueError('Unterminated ELF dynamic table')
        strings=b''
        if needed_offsets or any(t in tags for t in (14,15,29)):
            if 5 not in tags or 10 not in tags or not 0<tags[10]<=4*1024**2:raise ValueError('Missing/oversized ELF string table')
            matches=[off+tags[5]-va for va,off,size in loads if va<=tags[5] and tags[5]+tags[10]<=va+size]
            if len(matches)!=1:raise ValueError('Unmapped/ambiguous ELF string table')
            strings=read(matches[0],tags[10])
        def string(offset):
            if not 0<=offset<len(strings):raise ValueError('ELF string offset outside table')
            end=strings.find(b'\0',offset,min(len(strings),offset+4097))
            if end<0:raise ValueError('ELF string not terminated within bound')
            return _text(strings[offset:end])
        needed=[string(o) for o in needed_offsets]
        float_abi='not established'
        if machine==40:
            if flags&0x600==0x600:raise ValueError('Contradictory ARM float ABI flags')
            if flags&0x400:float_abi='hard-float flag'
            elif flags&0x200:float_abi='soft-float flag'
        after=os.fstat(stream.fileno())
        if (after.st_size,after.st_mtime_ns)!=(info.st_size,info.st_mtime_ns):raise ValueError('ELF changed during inspection')
    hint='unknown'
    if interpreter and 'ldqnx' in interpreter:hint='QNX loader-name candidate; runtime unverified'
    elif interpreter and ('ld-linux' in interpreter or 'ld-musl' in interpreter):hint='Linux loader-name candidate; runtime unverified'
    return {'schema_version':1,'format':'ELF','bits':bits,'endianness':'little' if endian=='<' else 'big','machine':machine,'architecture':MACHINES.get(machine,'unknown'),
            'osabi':ident[7],'osabi_name':{0:'System V / unspecified',3:'Linux',9:'FreeBSD'}.get(ident[7],'unclassified'),'abi_version':ident[8],
            'elf_type':kind,'flags':flags,'arm_eabi_version':((flags>>24)&255) if machine==40 else None,'float_abi':float_abi,
            'interpreter':interpreter,'needed':needed,'soname':string(tags[14]) if 14 in tags else None,
            'rpath':string(tags[15]) if 15 in tags else None,'runpath':string(tags[29]) if 29 in tags else None,
            'runtime_hint':hint,'qnx_qualified':False,'abi_execution_qualified':False,'executed':False,'bytes':info.st_size}


def _text(raw):
    try:value=raw.decode('utf-8')
    except UnicodeDecodeError:raise ValueError('Unsupported ELF text encoding') from None
    if not value or any(ord(c)<32 or ord(c)==127 for c in value):raise ValueError('Unsafe ELF metadata text')
    return value


class _XZReader:
    """LZMAFile has no memory limit; bound its decoder before parsing headers."""
    def __init__(self,source):self.source=source;self.decoder=lzma.LZMADecompressor(format=lzma.FORMAT_XZ,memlimit=64*1024**2)
    def read(self,size):
        out=bytearray()
        while len(out)<size and not self.decoder.eof:
            raw=self.source.read(65536) if self.decoder.needs_input else b''
            if self.decoder.needs_input and not raw:raise ValueError('Truncated XZ input')
            try:out.extend(self.decoder.decompress(raw,max_length=size-len(out)))
            except lzma.LZMAError:raise ValueError('XZ decoding/memory limit rejected') from None
        return bytes(out)
    def close(self):pass


class _BudgetReader:
    def __init__(self,source,limit,max_seconds=30):self.source=source;self.remaining=limit;self.started=time.monotonic();self.max_seconds=max_seconds
    def read(self,size=-1):
        if size<0 or size>self.remaining or time.monotonic()-self.started>self.max_seconds:raise ValueError('Archive decompression/time budget exceeded')
        result=self.source.read(size);self.remaining-=len(result);return result


@contextmanager
def _archive(path,max_expanded,max_entries=MAX_ENTRIES,max_seconds=30):
    """Yield (members, read_member); no extraction API receives member paths."""
    raw,info=_regular(path,8*1024**3)
    with raw:
        if zipfile.is_zipfile(raw):
            raw.seek(max(0,info.st_size-65557));tail=raw.read(65557);at=tail.rfind(b'PK\x05\x06')
            if at<0 or len(tail)-at<22:raise ValueError('ZIP directory record missing')
            end=struct.unpack('<4s4H2LH',tail[at:at+22])
            if end[1] or end[2] or end[3]!=end[4] or end[4]>max_entries or end[5]>4*1024**2 or end[4]==65535:raise ValueError('Unsupported ZIP directory bounds')
            raw.seek(0)
            with zipfile.ZipFile(raw) as archive:
                yield (({'name':m.filename,'size':m.file_size,'directory':m.is_dir(),'unsafe':m.orig_filename!=m.filename or bool(m.flag_bits&1) or ((m.external_attr>>16)&0o170000) not in (0,stat.S_IFREG,stat.S_IFDIR),'member':m} for m in archive.infolist()),lambda m:archive.open(m,'r'))
        else:
            raw.seek(0);magic=raw.read(6);raw.seek(0)
            if magic.startswith(b'\x1f\x8b'):source=gzip.GzipFile(fileobj=raw)
            elif magic.startswith(b'BZh'):source=bz2.BZ2File(raw)
            elif magic.startswith(b'\xfd7zXZ\x00'):source=_XZReader(raw)
            else:source=raw
            try:
                with tarfile.open(fileobj=_BudgetReader(source,max_expanded+max(4*1024**2,min(64*1024**2,max_entries*1024)),max_seconds),mode='r|') as archive:
                    yield (({'name':m.name,'size':m.size,'directory':m.isdir(),'unsafe':not(m.isfile() or m.isdir()) or bool(m.sparse),'member':m} for m in archive),lambda m:archive.extractfile(m))
                    # tarfile stops at the logical end before gzip CRC/ISIZE is
                    # necessarily read. Drain bounded padding through the decoder.
                    while True:
                        tail=archive.fileobj.read(65536)
                        if not tail:break
                        if any(tail):raise ValueError('Unexpected data after TAR end marker')
            finally:
                if source is not raw:source.close()


def _limits(max_expanded,max_files):
    if type(max_expanded) is not int or not 0<=max_expanded<=8*1024**3 or type(max_files) is not int or not 1<=max_files<=MAX_ENTRIES:raise ValueError('Invalid reference package budget')


def _name(member,seen):
    name=member['name'];clean=name.rstrip('/')
    root_marker=member['directory'] and name in ('.','./')
    while clean.startswith('./'):clean=clean[2:]
    if root_marker:clean='.'
    parts=clean.split('/')
    if not isinstance(name,str) or len(name)>240 or (not root_marker and any(p in ('','.','..') for p in parts)) or any(ord(c)<32 or ord(c)==127 for c in name) or '\\' in name or ':' in name or member['unsafe'] or type(member['size']) is not int or member['size']<0:raise ValueError('Unsafe reference archive member')
    normalized=unicodedata.normalize('NFC',clean).casefold()
    if normalized=='syncscan-reference-manifest.json':raise ValueError('Reserved extraction manifest path')
    if normalized in seen or any(seen.get('/'.join(normalized.split('/')[:n])) is False for n in range(1,len(parts))):raise ValueError('Archive name/type collision')
    if not member['directory'] and any(s.startswith(normalized+'/') for s in seen):raise ValueError('Archive file/directory collision')
    if member['directory'] and member['size']:raise ValueError('Directory contains unexpected payload')
    seen[normalized]=member['directory'];return clean


def _manifest(path,entries,total,digest):
    match=PART.fullmatch(Path(path).name)
    return {'schema_version':1,'sha256':digest,'archive_name':Path(path).name[:240],'package_part_number':match.group(1).upper() if match else None,
            'package_version':None,'payload_integrity':'all regular member bytes streamed; container CRC/trailer checked','entries':entries,'expanded_bytes':total,'executed':False,'issuer_authenticated':False,
            'license_verified':False,'qnx_qualified':False,'bootable_qualified':False,
            'limitations':['Filename is not verified package identity/version.','Opaque QNX images require a licensed compatible parser/runtime.','Archive parsing grants no execution, redistribution or vehicle installation authority.']}


def inspect_reference_package(path,*,authorization=None,max_expanded=MAX_EXPANDED,max_files=MAX_ENTRIES):
    """Inventory a real archive without retaining file payloads or running hooks."""
    _limits(max_expanded,max_files);digest=digest_file(path);entries=[];seen={};total=0
    with _archive(path,max_expanded) as (members,read_member):
        for member in members:
            if len(entries)>=max_files:raise ValueError('Reference package entry bound exceeded')
            name=_name(member,seen);total+=member['size']
            if total>max_expanded:raise ValueError('Expanded reference package budget exceeded')
            entry={'path':name,'bytes':member['size'],'directory':member['directory']}
            if not member['directory']:
                h=hashlib.sha256();remaining=member['size']
                with read_member(member['member']) as source:
                    while remaining:
                        raw=source.read(min(65536,remaining))
                        if not raw:raise ValueError('Truncated archive member')
                        h.update(raw);remaining-=len(raw)
                    if source.read(1):raise ValueError('Archive member exceeds declared size')
                entry['sha256']=h.hexdigest()
            entries.append(entry)
    if digest_file(path)!=digest:raise ValueError('Package changed during inspection')
    result=_manifest(path,entries,total,digest)
    result['authorization']='provided separately; not inferred from file or download URL' if authorization else 'not established'
    return result


def extract_reference_package(path,destination,*,authorized=False,expected_sha256=None,max_expanded=MAX_EXPANDED,max_files=MAX_ENTRIES):
    """Extract authorized inert bytes into a fresh private directory atomically.

    Owner selection authorizes this local operation only; no payload licensing,
    trusted-provider status, installation, or code execution is inferred.
    """
    if authorized is not True:raise ValueError('Explicit local extraction authorization required')
    _limits(max_expanded,max_files);path=Path(path);digest=digest_file(path)
    if expected_sha256 is not None and (not isinstance(expected_sha256,str) or not re.fullmatch('[a-f0-9]{64}',expected_sha256) or digest!=expected_sha256):raise ValueError('Reference package SHA-256 mismatch')
    destination=Path(destination).absolute()
    if destination.exists() or destination.is_symlink():raise ValueError('Extraction destination must be new')
    if any(p.is_symlink() and str(p) not in ('/tmp','/var') for p in destination.parents) or not destination.parent.is_dir():raise ValueError('Unsafe extraction parent')
    # Inventory first prevents an archive layout error from leaving a partial destination.
    inventory=inspect_reference_package(path,max_expanded=max_expanded,max_files=max_files)
    if shutil.disk_usage(destination.parent).free<inventory['expanded_bytes']+64*1024**2:raise ValueError('Insufficient extraction/recovery capacity')
    entries=[];seen={};total=0
    with tempfile.TemporaryDirectory(prefix='.syncscan-reference-',dir=destination.parent) as temp:
        stage=Path(temp)/'payload';stage.mkdir(mode=0o700)
        with _archive(path,max_expanded) as (members,read_member):
            for member in members:
                if len(seen)>=max_files:raise ValueError('Reference package entry bound exceeded')
                name=_name(member,seen);total+=member['size']
                if total>max_expanded:raise ValueError('Expanded reference package budget exceeded')
                target=stage.joinpath(*PurePosixPath(name).parts)
                target.parent.mkdir(parents=True,exist_ok=True,mode=0o700)
                if member['directory']:target.mkdir(exist_ok=True,mode=0o700)
                else:
                    fd=os.open(target,os.O_WRONLY|os.O_CREAT|os.O_EXCL|os.O_NOFOLLOW,0o600)
                    h=hashlib.sha256();remaining=member['size']
                    with os.fdopen(fd,'wb') as output,read_member(member['member']) as source:
                        while remaining:
                            raw=source.read(min(65536,remaining))
                            if not raw:raise ValueError('Truncated archive member')
                            if shutil.disk_usage(stage).free<len(raw)+64*1024**2:raise OSError('Extraction storage reserve exhausted')
                            output.write(raw);h.update(raw);remaining-=len(raw)
                        if source.read(1):raise ValueError('Archive member exceeds declared size')
                        output.flush();os.fsync(output.fileno())
                    # All extracted bytes remain non-executable and privately readable.
                    entries.append({'path':name,'bytes':member['size'],'sha256':h.hexdigest()})
        if digest_file(path)!=digest:raise ValueError('Package changed during extraction')
        result=_manifest(path,entries,total,digest);result['extracted']=True
        atomic_json(stage/'syncscan-reference-manifest.json',result)
        if destination.exists() or destination.is_symlink():raise ValueError('Extraction destination appeared during operation')
        os.rename(stage,destination);sync_directory(destination.parent)
    return result


def dependency_plan(root,*,max_files=MAX_ENTRIES):
    """Find ELF dependencies inside an isolated extracted tree, never the host.

    Candidate matching is structural. It does not implement a guest loader's
    search order, symbol versions, TLS, relocations or operating-system services.
    """
    _limits(MAX_EXPANDED,max_files);root=Path(root)
    if root.is_symlink() or not root.is_dir() or any(p.is_symlink() and str(p) not in ('/tmp','/var') for p in root.parents):raise ValueError('Unsafe dependency root')
    binaries=[];files=0
    def walk(folder,depth=0):
        nonlocal files
        if depth>16:raise ValueError('Dependency directory depth exceeded')
        import itertools
        children=list(itertools.islice(folder.iterdir(),max_files+1))
        if len(children)>max_files:raise ValueError('Dependency inventory bound exceeded')
        for child in sorted(children):
            files+=1
            if files>max_files:raise ValueError('Dependency inventory bound exceeded')
            info=child.lstat()
            if stat.S_ISLNK(info.st_mode) or (stat.S_ISREG(info.st_mode) and info.st_nlink!=1) or not(stat.S_ISDIR(info.st_mode) or stat.S_ISREG(info.st_mode)):raise ValueError('Dependency tree contains links/special files')
            if stat.S_ISDIR(info.st_mode):walk(child,depth+1);continue
            source,_=_regular(child,8*1024**3)
            with source:magic=source.read(4)
            if magic==b'\x7fELF':binaries.append({'path':child.relative_to(root).as_posix(),'sha256':digest_file(child),**inspect_elf(child)})
    walk(root);index={}
    for binary in binaries:
        for name in {PurePosixPath(binary['path']).name,binary['soname']} - {None}:
            index.setdefault(name,[]).append(binary)
    resolutions=[]
    for binary in binaries:
        requests=[('interpreter',binary['interpreter'])] if binary['interpreter'] else []
        requests.extend(('needed',name) for name in binary['needed'])
        for kind,name in requests:
            if '/' in name:candidates=[b for b in binaries if name.startswith('/') and b['path']==name.lstrip('/')]
            else:candidates=index.get(name,[])
            compatible=[b for b in candidates if (b['machine'],b['bits'],b['endianness'])==(binary['machine'],binary['bits'],binary['endianness']) and not ({b['float_abi'],binary['float_abi']}=={'hard-float flag','soft-float flag'})]
            status='candidate-present' if len(compatible)==1 else 'ambiguous' if compatible else 'abi-mismatch' if candidates else 'missing'
            resolutions.append({'binary':binary['path'],'kind':kind,'name':name,'status':status,'candidates':[b['path'] for b in compatible]})
    return {'schema_version':1,'binaries':binaries,'dependencies':resolutions,'missing_dependencies':[r for r in resolutions if r['status']!='candidate-present'],
            'loader_search_qualified':False,'qnx_qualified':False,'execution_qualified':False,'executed':False,'host_dependency_fallback':False}


def inspect_version_der(path,*,payload_root=None):
    """Read bounded CMS/ASN.1 metadata; embedded certificates grant no trust."""
    stream,info=_regular(path,1024**2)
    with stream:raw=stream.read()
    oids=[];texts=[];payloads=[];nodes=0
    def walk(start,end,depth):
        nonlocal nodes
        if depth>16:raise ValueError('DER nesting limit exceeded')
        at=start
        while at<end:
            nodes+=1
            if nodes>4096 or at+2>end:raise ValueError('DER node/header limit exceeded')
            tag=raw[at];length=raw[at+1];head=2
            if tag&31==31:raise ValueError('Unsupported DER high tag')
            if length&128:
                count=length&127
                if not 1<=count<=4 or at+2+count>end or raw[at+2]==0:raise ValueError('Invalid DER length')
                length=int.from_bytes(raw[at+2:at+2+count],'big');head+=count
                if length<128:raise ValueError('Noncanonical DER length')
            begin=at+head;stop=begin+length
            if stop>end:raise ValueError('DER value outside file')
            value=raw[begin:stop]
            if tag&32:walk(begin,stop,depth+1)
            elif tag==6:
                if not value or len(value)>128:raise ValueError('Invalid DER OID')
                components=[min(value[0]//40,2),value[0]-(min(value[0]//40,2)*40)];n=0
                for byte in value[1:]:
                    n=(n<<7)|(byte&127)
                    if n>2**63:raise ValueError('DER OID bound exceeded')
                    if not byte&128:components.append(n);n=0
                if value[-1]&128:raise ValueError('Unterminated DER OID')
                oids.append('.'.join(map(str,components)))
            elif tag in (12,19,22,23,24) and len(value)<=512:
                text=value.decode('utf-8',errors='replace')
                if all(ord(c)>=32 for c in text):texts.append(text)
            elif tag==4 and value.startswith(b'Ford Part Number = ') and len(value)<=16384:payloads.append(value)
            at=stop
        if at!=end:raise ValueError('DER boundary mismatch')
    walk(0,len(raw),0)
    if len(payloads)>1:raise ValueError('Ambiguous version payload')
    fields={}
    if payloads:
        try:text=payloads[0].decode('ascii')
        except UnicodeDecodeError:raise ValueError('Unsupported version payload encoding') from None
        for line in text.splitlines():
            if not line:continue
            if ' = ' not in line:raise ValueError('Malformed version payload')
            key,value=line.split(' = ',1)
            if key in fields or len(key)>64 or len(value)>512 or any(ord(c)<32 for c in key+value):raise ValueError('Invalid/duplicate version field')
            fields[key]=value
    checked=[]
    if payload_root is not None:
        root=Path(payload_root)
        for n in range(1,33):
            key='File'+str(n)
            if key not in fields:continue
            name=fields[key];expected=fields.get(key+' Hash Value','');size=fields.get(key+' Size','')
            if '/' in name or '\\' in name or name in ('.','..') or not re.fullmatch('[a-f0-9]{64}',expected) or not size.isdecimal():raise ValueError('Unsafe embedded payload descriptor')
            target=root/name;actual=digest_file(target)
            if target.stat().st_size!=int(size) or actual!=expected:raise ValueError('Embedded version payload hash/size mismatch')
            checked.append({'name':name,'bytes':int(size),'sha256':actual,'matches':True})
    return {'schema_version':1,'format':'CMS/PKCS7 SignedData' if '1.2.840.113549.1.7.2' in oids else 'DER/ASN.1','sha256':hashlib.sha256(raw).hexdigest(),
            'part_number':fields.get('Ford Part Number'),'version':fields.get('Version Number'),'package_type':fields.get('Type'),'save_location':fields.get('Save Location'),
            'oids':sorted(set(oids)),'certificate_and_signing_text':list(dict.fromkeys(texts))[:64],'embedded_payloads':checked,
            'embedded_payload_integrity_verified':bool(checked),'cms_signature_verified':False,'issuer_trusted':False,'executed':False}


def inspect_boot_metadata(path):
    """Bounded printable board/build markers only; never executes a boot image."""
    stream,info=_regular(path,8*1024**2)
    with stream:raw=stream.read()
    markers=[]
    for value in re.findall(rb'[\x20-\x7e]{5,180}',raw):
        if any(term in value for term in (b'TI-OMAP',b'OMAP54',b'Cortex A',b'startup-pasa-',b'6.5.0',b'6.6.0')):
            text=value.decode('ascii')
            if text not in markers:markers.append(text)
            if len(markers)>=64:break
    return {'name':Path(path).name,'bytes':info.st_size,'sha256':hashlib.sha256(raw).hexdigest(),'prefix_hex':raw[:32].hex(),'observed_markers':markers,
            'hardware_profile_evidence':'package-level strings only; not physical APIM identification','executed':False,'qnx_runtime_executed':False}


def _qnx_crc(raw):
    crc=0
    for byte in raw:
        crc^=byte<<24
        for _ in range(8):crc=((crc<<1)^(0x04c11db7 if crc&0x80000000 else 0))&0xffffffff
    return crc


class QNX6Image:
    """Independent read-only parser of documented QNX6/power-safe disk fields.

    Format facts are cross-checked against Linux fs/qnx6 and qnx6_fs.h, not
    copied kernel code. No block device, mount operation or guest is involved.
    """
    def __init__(self,path,*,max_seconds=180):
        from functools import lru_cache
        if type(max_seconds) not in (int,float) or not 0<max_seconds<=600:raise ValueError('Invalid image time bound')
        self.stream,self.info=_regular(path,4*1024**3);self.started=time.monotonic();self.max_seconds=max_seconds
        self.read_bytes=0;self.read_limit=4*1024**3
        try:
            candidates=[]
            for boot in (8192,0):
                raw=self._read(boot,512)
                if raw[:4] not in (b'\x22\x11\x19\x68',b'\x68\x19\x11\x22'):continue
                endian='<' if raw[:4]==b'\x22\x11\x19\x68' else '>'
                values=struct.unpack_from(endian+'IIIIII',raw,48);bs,inodes,free_i,blocks,free_b,group=values
                if bs<512 or bs>65536 or bs&(bs-1) or not 1<=inodes<=1048576 or free_i>inodes or not blocks or free_b>blocks:raise ValueError('Invalid QNX6 capacity fields')
                base=boot+4096;secondary=base+blocks*bs
                if secondary+512>self.info.st_size:raise ValueError('QNX6 block layout exceeds image')
                for offset in (boot,secondary):
                    data=self._read(offset,512)
                    if struct.unpack_from(endian+'I',data)[0]!=0x68191122 or struct.unpack_from(endian+'I',data,4)[0]!=_qnx_crc(data[8:512]):raise ValueError('QNX6 superblock checksum/magic mismatch')
                    current=struct.unpack_from(endian+'IIIIII',data,48)
                    if current[0]!=bs or current[1]!=inodes or current[3]!=blocks or current[2]>inodes or current[4]>blocks:raise ValueError('Inconsistent QNX6 superblocks')
                    candidates.append((struct.unpack_from(endian+'Q',data,8)[0],data,offset,boot,endian,bs,inodes,blocks,base))
                break
            if not candidates:raise ValueError('Unsupported QNX6 image signature')
            serial,data,offset,boot,self.endian,self.blocksize,self.inodes,self.blocks,self.base=max(candidates,key=lambda c:c[0])
            self.superblock={'format':'QNX6/power-safe','endian':'little' if self.endian=='<' else 'big','block_size':self.blocksize,'data_blocks':self.blocks,'inode_capacity':self.inodes,'selected_serial':serial,'selected_superblock_offset':offset,'boot_area_bytes':boot,'both_superblock_checksums_valid':True}
            self.inode_table=self._root(data,72);self.longnames=self._root(data,232)
            if self.inode_table['size']<self.inodes*128:raise ValueError('Truncated QNX6 inode table')
            self._block=lru_cache(maxsize=256)(self._raw_block)
            self.inode=lru_cache(maxsize=1024)(self._inode)
        except BaseException:self.stream.close();raise
    def __enter__(self):return self
    def __exit__(self,*_):self.stream.close()
    def _read(self,offset,size):
        if size<0 or size>32*1024**2 or offset<0 or offset+size>self.info.st_size or self.read_bytes+size>self.read_limit or time.monotonic()-self.started>self.max_seconds:raise ValueError('QNX6 image I/O/time bound exceeded')
        self.stream.seek(offset);raw=self.stream.read(size);self.read_bytes+=len(raw)
        if len(raw)!=size:raise ValueError('QNX6 image changed/truncated')
        return raw
    def _root(self,raw,offset):
        size=struct.unpack_from(self.endian+'Q',raw,offset)[0];ptr=struct.unpack_from(self.endian+'16I',raw,offset+8);level=raw[offset+72]
        if size>self.info.st_size or level>5:raise ValueError('Invalid QNX6 node size/depth')
        return {'size':size,'pointers':ptr,'levels':level}
    def _raw_block(self,number):
        if not 0<=number<self.blocks:raise ValueError('QNX6 block pointer outside image')
        return self._read(self.base+number*self.blocksize,self.blocksize)
    def data(self,node,offset,size):
        if offset<0 or size<0 or offset+size>node['size'] or size>16*1024**2:raise ValueError('QNX6 inode read bound exceeded')
        out=bytearray();fanout=self.blocksize//4;level=node['levels']
        while size:
            no=offset//self.blocksize;index=no//(fanout**level)
            if index>=16:raise ValueError('QNX6 pointer fanout exceeded')
            block=node['pointers'][index]
            for remaining in range(level-1,-1,-1):block=struct.unpack_from(self.endian+'I',self._block(block),(no//(fanout**remaining)%fanout)*4)[0]
            raw=self._block(block);begin=offset%self.blocksize;n=min(size,self.blocksize-begin);out.extend(raw[begin:begin+n]);offset+=n;size-=n
        return bytes(out)
    def _inode(self,number):
        if not 1<=number<=self.inodes:raise ValueError('QNX6 inode identifier outside table')
        raw=self.data(self.inode_table,(number-1)*128,128);size=struct.unpack_from(self.endian+'Q',raw)[0];level=raw[100]
        if size>self.info.st_size or level>5:raise ValueError('Invalid QNX6 inode size/depth')
        return {'inode':number,'size':size,'mode':struct.unpack_from(self.endian+'H',raw,32)[0],'pointers':struct.unpack_from(self.endian+'16I',raw,36),'levels':level,'status':raw[101]}
    def directory(self,node):
        if not stat.S_ISDIR(node['mode']) or node['size']%32 or node['size']>16*1024**2:raise ValueError('Invalid QNX6 directory')
        names=set()
        for at in range(0,node['size'],self.blocksize):
            raw=self.data(node,at,min(self.blocksize,node['size']-at))
            for pos in range(0,len(raw),32):
                entry=raw[pos:pos+32];ino=struct.unpack_from(self.endian+'I',entry)[0];length=entry[4]
                if not ino or not length:continue
                if length==255:
                    offset=struct.unpack_from(self.endian+'I',entry,8)[0]*self.blocksize
                    length=struct.unpack(self.endian+'H',self.data(self.longnames,offset,2))[0]
                    if not 0<length<=510:raise ValueError('QNX6 long-name bound exceeded')
                    name=self.data(self.longnames,offset+2,length)
                    checksum=0
                    for byte in name:checksum=((checksum>>1)+byte)^(0x80000000 if checksum&1 else 0)
                    if checksum!=struct.unpack_from(self.endian+'I',entry,12)[0]:raise ValueError('QNX6 long-name checksum mismatch')
                elif length<=27:name=entry[5:5+length]
                else:raise ValueError('Invalid QNX6 directory-name length')
                text=_text(name)
                if text in ('.','..'):continue
                if '/' in text or '\\' in text or text in names:raise ValueError('Unsafe/duplicate QNX6 directory name')
                names.add(text);yield text,self.inode(ino)


def analyze_qnx6_image(path,destination,*,authorized=False,max_entries=131072,max_retained=512*1024**2,max_seconds=180):
    """Inventory virtual paths and extract bounded ELF copies into flat hashes.

    Symlinks stay metadata strings. No host symlink, executable mode, image mount,
    QNX boot, target execution or physical device operation is performed.
    """
    if authorized is not True:raise ValueError('Explicit inert image analysis authorization required')
    if type(max_entries) is not int or not 1<=max_entries<=131072 or type(max_retained) is not int or not 0<=max_retained<=1024**3:raise ValueError('Invalid QNX6 analysis bound')
    destination=Path(destination).absolute()
    if destination.exists() or destination.is_symlink() or not destination.parent.is_dir() or any(p.is_symlink() and str(p) not in ('/tmp','/var') for p in destination.parents):raise ValueError('Image analysis destination must be new/private')
    if shutil.disk_usage(destination.parent).free<max_retained+128*1024**2:raise ValueError('Image analysis capacity refused')
    digest=digest_file(path);entries=[];elfs=[];limitations=[];retained=0;inode_elf={};version={}
    with tempfile.TemporaryDirectory(prefix='.syncscan-image-',dir=destination.parent) as temp:
        stage=Path(temp)/'report';stage.mkdir(mode=0o700);objects=stage/'elf';objects.mkdir(mode=0o700)
        with QNX6Image(path,max_seconds=max_seconds) as image:
            def walk(node,prefix='',ancestors=()):
                nonlocal retained
                if node['inode'] in ancestors or len(ancestors)>32:raise ValueError('QNX6 directory cycle/depth bound exceeded')
                for name,child in image.directory(node):
                    if len(entries)>=max_entries:raise ValueError('QNX6 inventory entry bound exceeded')
                    virtual=prefix+'/'+name;mode=child['mode'];entry={'path':virtual,'inode':child['inode'],'bytes':child['size'],'mode':mode}
                    if stat.S_ISDIR(mode):entry['kind']='directory';entries.append(entry);walk(child,virtual,ancestors+(node['inode'],));continue
                    elif stat.S_ISLNK(mode):
                        entry['kind']='symlink';entry['target']=_text(image.data(child,0,child['size'])) if 0<child['size']<=4096 else 'unavailable: target bound exceeded';entry['followed']=False
                    elif stat.S_ISREG(mode):
                        entry['kind']='regular'
                        if virtual in ('/Version.inf','/Manifest.txt') and child['size']<=65536:
                            text=image.data(child,0,child['size']).decode('utf-8',errors='replace')
                            version[virtual]=[line[:240] for line in text.splitlines()[:256] if any(k in line.lower() for k in ('version','build','syncgen','part','qnx'))]
                        if child['size']>=4 and image.data(child,0,4)==b'\x7fELF':
                            entry['format']='ELF'
                            if child['inode'] in inode_elf:record=dict(inode_elf[child['inode']]);record['path']=virtual;elfs.append(record)
                            elif child['size']>MAX_ELF or retained+child['size']>max_retained:
                                entry['analysis']='retention budget exceeded';limitations.append(virtual+': ELF retention bound exceeded')
                            else:
                                target=objects/'partial';h=hashlib.sha256()
                                with target.open('xb') as output:
                                    for offset in range(0,child['size'],65536):
                                        chunk=image.data(child,offset,min(65536,child['size']-offset));h.update(chunk);output.write(chunk)
                                    output.flush();os.fsync(output.fileno())
                                content=h.hexdigest();final=objects/(content+'.elf')
                                if final.exists():target.unlink()
                                else:os.rename(target,final);retained+=child['size']
                                try:record={'path':virtual,'sha256':content,'retained_path':'elf/'+final.name,**inspect_elf(final)}
                                except ValueError as exc:record={'path':virtual,'sha256':content,'retained_path':'elf/'+final.name,'parse_error':str(exc)[:200],'executed':False}
                                inode_elf[child['inode']]=record;elfs.append(record);entry['sha256']=content
                    else:entry['kind']='special';entry['opened']=False
                    entries.append(entry)
            walk(image.inode(1));superblock=dict(image.superblock);io_bytes=image.read_bytes
        index={}
        for binary in elfs:
            if 'parse_error' in binary:continue
            for name in {PurePosixPath(binary['path']).name,binary.get('soname')} - {None}:index.setdefault(name,[]).append(binary)
        dependencies={}
        for binary in elfs:
            for name in binary.get('needed',[]):
                item=dependencies.setdefault(name,{'name':name,'required_by':0,'candidates':[]});item['required_by']+=1
                item['candidates']=sorted(set(b['path'] for b in index.get(name,[]) if (b['machine'],b['bits'],b['endianness'])==(binary['machine'],binary['bits'],binary['endianness'])))[:32]
        for record in dependencies.values():record['status']='candidate-present' if record['candidates'] else 'missing-from-application-image'
        arch={};loaders={}
        for binary in elfs:
            key=binary.get('architecture','parse-failed')+'/'+str(binary.get('bits','?'))+'/'+binary.get('endianness','?');arch[key]=arch.get(key,0)+1
            if binary.get('interpreter'):loaders[binary['interpreter']]=loaders.get(binary['interpreter'],0)+1
        inventory={'schema_version':1,'image_sha256':digest,'superblock':superblock,'entries':entries,'symlinks_followed':False,'host_links_created':False,'executed':False}
        interfaces=[e['path'] for e in entries if any(k in e['path'].lower() for k in ('bluetooth','bluego','libscreen','libegl','libgles','libqt','can','cip','vip','wifi','audio'))][:512]
        summary={'schema_version':1,'image_sha256':digest,'format':'QNX6/power-safe filesystem image','superblock':superblock,'entry_count':len(entries),'regular_files':sum(e['kind']=='regular' for e in entries),'symlinks':sum(e['kind']=='symlink' for e in entries),
                 'elf_count':sum(e.get('format')=='ELF' for e in entries),'elfs_parsed':sum('parse_error' not in e for e in elfs),'elfs_retained_bytes':retained,'elf_architectures':arch,'interpreters':loaders,
                 'dependency_name_count':len(dependencies),'missing_dependency_names':[n for n,r in dependencies.items() if not r['candidates']],
                 'version_metadata':version,'interface_path_candidates':interfaces,'limitations':limitations[:128]+['Application image does not necessarily contain boot IFS libraries/services.','Dependency names do not prove loader binding, symbols or peripheral execution.'],
                 'report_path':str(destination/'summary.json'),'inventory_path':str(destination/'inventory.json'),'elf_report_path':str(destination/'elf-analysis.json'),'io_bytes_read':io_bytes,'qnx_executed':False,'factory_sync_executed':False,'physical_hardware_qualified':False}
        atomic_json(stage/'inventory.json',inventory);atomic_json(stage/'elf-analysis.json',{'schema_version':1,'elfs':elfs,'dependencies':list(dependencies.values()),'execution_qualified':False});atomic_json(stage/'summary.json',summary)
        if digest_file(path)!=digest:raise ValueError('QNX6 image changed during analysis')
        os.rename(stage,destination);sync_directory(destination.parent)
    return summary


def _read_report(path,limit=32*1024**2):
    stream,_=_regular(path,limit)
    with stream:return json.load(stream)


def refresh_qnx6_analysis(destination,*,expected_image_sha256):
    """Reparse retained inert ELF objects, checking their content identities."""
    destination=Path(destination);inventory=_read_report(destination/'inventory.json');summary=_read_report(destination/'summary.json')
    if inventory.get('image_sha256')!=expected_image_sha256 or summary.get('image_sha256')!=expected_image_sha256:raise ValueError('Analysis source identity changed')
    old=_read_report(destination/'elf-analysis.json');elfs=[]
    for previous in old['elfs']:
        content=previous.get('sha256');relative=previous.get('retained_path')
        if not isinstance(content,str) or not re.fullmatch('[a-f0-9]{64}',content) or relative!='elf/'+content+'.elf':raise ValueError('Unsafe retained ELF reference')
        source=destination/relative
        if digest_file(source)!=content:raise ValueError('Retained ELF integrity mismatch')
        record={'path':previous['path'],'sha256':content,'retained_path':relative}
        try:record.update(inspect_elf(source))
        except ValueError as exc:record.update(parse_error=str(exc)[:200],executed=False)
        elfs.append(record)
    index={}
    for binary in elfs:
        if 'parse_error' in binary:continue
        for name in {PurePosixPath(binary['path']).name,binary.get('soname')} - {None}:index.setdefault(name,[]).append(binary)
    dependencies={};arch={};loaders={};flags={}
    for binary in elfs:
        key=binary.get('architecture','parse-failed')+'/'+str(binary.get('bits','?'))+'/'+binary.get('endianness','?');arch[key]=arch.get(key,0)+1
        if binary.get('interpreter'):loaders[binary['interpreter']]=loaders.get(binary['interpreter'],0)+1
        if 'flags' in binary:flags[hex(binary['flags'])]=flags.get(hex(binary['flags']),0)+1
        for name in binary.get('needed',[]):
            item=dependencies.setdefault(name,{'name':name,'required_by':0,'candidates':[]});item['required_by']+=1
            item['candidates']=sorted(set(b['path'] for b in index.get(name,[]) if (b['machine'],b['bits'],b['endianness'])==(binary['machine'],binary['bits'],binary['endianness'])))[:32]
    for item in dependencies.values():item['status']='candidate-present' if item['candidates'] else 'missing-from-application-image'
    summary.update(qnx_executed=False,factory_sync_executed=False,physical_hardware_qualified=False,elfs_parsed=sum('parse_error' not in e for e in elfs),elf_architectures=arch,interpreters=loaders,elf_flags=flags,
                   dependency_name_count=len(dependencies),missing_dependency_names=sorted(n for n,r in dependencies.items() if not r['candidates']))
    summary['interface_path_candidates']=[e['path'] for e in inventory['entries'] if (e.get('format')=='ELF' or (e['kind']=='symlink' and PurePosixPath(e['path']).name.startswith('lib'))) and any(k in PurePosixPath(e['path']).name.lower() for k in ('bluetooth','bluego','btaudio','canshadow','libscreen','libegl','libgles','libqt','libcip','libvip','wifi','audio'))][:512]
    atomic_json(destination/'elf-analysis.json',{'schema_version':1,'elfs':elfs,'dependencies':list(dependencies.values()),'execution_qualified':False});atomic_json(destination/'summary.json',summary)
    return summary


def analyze_sync_package(path,outputdir,*,authorized=False,expected_sha256=None,storage_budget=4*1024**3):
    """Build an inert, versioned factory-reference report from an APPS package.

    Authorization is local inspection only. Matching names, embedded certificates,
    checksums and existing reports cannot authorize factory code execution.
    """
    if authorized is not True:raise ValueError('Explicit inert package inspection authorization required')
    if type(storage_budget) is not int or not 64*1024**2<=storage_budget<=4*1024**3:raise ValueError('Invalid inspection storage budget')
    path=Path(path);outputdir=Path(outputdir).absolute();source_sha=digest_file(path)
    if expected_sha256 is not None and source_sha!=expected_sha256:raise ValueError('Reference source SHA-256 mismatch')
    match=PART.fullmatch(path.name)
    if outputdir.is_symlink() or any(p.is_symlink() and str(p) not in ('/tmp','/var') for p in outputdir.parents):raise ValueError('Unsafe reference report directory')
    outputdir.mkdir(parents=True,exist_ok=True,mode=0o700);outputdir.chmod(0o700)
    # Content-addressed cache filenames carry no part number. Establish identity
    # from the freshly checked archive/CMS payload, never from its path alone.
    fresh=inspect_reference_package(path,max_expanded=2*1024**3)
    if fresh['expanded_bytes']+64*1024**2>storage_budget:raise ValueError('Outer extraction exceeds inspection storage budget')
    expected_names={'Version.der','apps.tar.gz','QNX-IFS','MLO'}
    if {r['path'] for r in fresh['entries']}!=expected_names:raise ValueError('Unsupported reference outer layout')
    outer=outputdir/'outer'
    if not outer.exists():
        candidates=[]
        for count,entry in enumerate(outputdir.parent.iterdir(),1):
            if count>16384:raise ValueError('Excessive inspection entries')
            if re.fullmatch(r'ford-[A-Z0-9-]+-outer',entry.name) and entry.is_dir() and not entry.is_symlink():
                if len(candidates)>=64:raise ValueError('Excessive adoption candidates')
                record=_read_report(entry/'syncscan-reference-manifest.json')
                if record.get('sha256')==source_sha:candidates.append(entry)
        if len(candidates)>1:raise ValueError('Ambiguous prior extraction')
        if candidates:outer=candidates[0]
    if not outer.exists():extract_reference_package(path,outer,authorized=True,expected_sha256=source_sha,max_expanded=2*1024**3)
    outer_record=_read_report(outer/'syncscan-reference-manifest.json')
    if outer_record.get('sha256')!=source_sha:raise ValueError('Existing outer extraction belongs to another source')
    for member in fresh['entries']:
        source=outer/member['path']
        if member.get('directory') or source.stat().st_size!=member['bytes'] or digest_file(source)!=member['sha256']:raise ValueError('Prior extraction payload changed')
    version=inspect_version_der(outer/'Version.der',payload_root=outer);pn=version.get('part_number')
    if not isinstance(pn,str) or not re.fullmatch(r'[A-Z0-9]{4}-14G381-[A-Z0-9]{2,4}',pn) or version['package_type']!='Application' or not version['embedded_payload_integrity_verified']:raise ValueError('Unqualified embedded APPS identity')
    if match and match.group(1).upper()!=pn:raise ValueError('Filename/CMS package identity conflict')
    legacy='ford-'+pn
    def location(name,suffix):
        existing=outputdir.parent/(legacy+suffix)
        return existing if existing.is_dir() and not existing.is_symlink() else outputdir/name
    image_dir=location('image','-image')
    nested_sha=next(row['sha256'] for row in version['embedded_payloads'] if row['name']=='apps.tar.gz')
    if not image_dir.exists():
        nested_inventory=inspect_reference_package(outer/'apps.tar.gz',max_expanded=2*1024**3)
        if fresh['expanded_bytes']+nested_inventory['expanded_bytes']+64*1024**2>storage_budget:raise ValueError('Nested extraction exceeds inspection storage budget')
        extract_reference_package(outer/'apps.tar.gz',image_dir,authorized=True,expected_sha256=nested_sha,max_expanded=2*1024**3)
    image_record=_read_report(image_dir/'syncscan-reference-manifest.json')
    if image_record.get('sha256')!=nested_sha or [r['path'] for r in image_record['entries']]!=['apps.img']:raise ValueError('Unsupported nested APPS layout')
    image_path=image_dir/'apps.img';image_sha=digest_file(image_path)
    if image_record['entries'][0]['sha256']!=image_sha:raise ValueError('Application image hash mismatch')
    analysis=location('analysis','-analysis')
    base_bytes=sum((outer/name).stat().st_size for name in expected_names)+image_path.stat().st_size
    remaining=storage_budget-base_bytes-64*1024**2
    if remaining<0:raise ValueError('Reference extraction peak exceeds 4GiB inspection budget')
    if not analysis.exists():analyze_qnx6_image(image_path,analysis,authorized=True,max_retained=min(512*1024**2,remaining))
    image_report=refresh_qnx6_analysis(analysis,expected_image_sha256=image_sha)
    boot=[inspect_boot_metadata(outer/name) for name in ('MLO','QNX-IFS')]
    markers=[m for report in boot for m in report['observed_markers']]
    report={'schema_version':1,'kind':'qnx-runtime-factory-candidate','source_sha256':source_sha,'source_bytes':path.stat().st_size,'part_number':pn,'version':version['version'],'cms':version,'boot_metadata':boot,
            'cpu_candidate':'TI OMAP5432 / Cortex-A15' if any('TI-OMAP5432' in m for m in markers) else 'unestablished',
            'qnx_version_candidate':'6.5.0 family; exactpatch/build ABI still requiresqualification' if any('6.5.0' in m for m in markers) else 'unestablished',
            'image':image_report,'paths':{'outer':str(outer),'image':str(image_path),'analysis':str(analysis),'report':str(outputdir/'analysis.json')},
            'inspection_storage_budget_bytes':storage_budget,'executed':False,'qnx_runtime_executed':False,'factory_sync_executed':False,'physical_hardware_qualified':False,
            'remaining_blockers':['Off-device factory execution rights not established by download-only consent.','Compatible licensed QNX SDK/runtime and OMAP5432 peripheral environment required.','Missing dependencies may be supplied by boot IFS; loader/symbol/service compatibility remains unqualified.']}
    owned_paths=(outer,image_dir,analysis,outputdir);seen=set();used=0
    for directory in owned_paths:
        for folder,dirs,files in os.walk(directory,followlinks=False):
            if len(Path(folder).relative_to(directory).parts)>4:raise ValueError('Reference analysis directory-depth bound exceeded')
            for name in dirs+files:
                entry=Path(folder)/name
                if entry.is_symlink():raise ValueError('Reference report tree contains a host symlink')
            for name in files:
                info=(Path(folder)/name).stat();identity=(info.st_dev,info.st_ino)
                if identity not in seen:used+=info.st_size;seen.add(identity)
                if used>storage_budget or len(seen)>16384:raise ValueError('Reference analysis storage budget exceeded')
    report['inspection_used_bytes']=used;atomic_json(outputdir/'analysis.json',report)
    return report
