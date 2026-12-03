"""Synthetic ELF/archive qualification; never executes a package or installer."""
import gzip
import hashlib
import io
import json
import lzma
import zlib
import os
from pathlib import Path
import shutil
import stat
import struct
import sys
import tarfile
import tempfile
import unittest
from unittest.mock import patch
import zipfile

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'tools'))
from syncscan.reference_packages import inspect_elf, inspect_reference_package, extract_reference_package, dependency_plan, QNX6Image, analyze_qnx6_image, inspect_version_der, inspect_boot_metadata, analyze_sync_package


def elf(*,bits=32,endian='<',machine=40,flags=0x5000400,needed=('libc.so.1',),soname=None,interpreter='/usr/lib/ldqnx.so.2',runpath=None,osabi=0):
    """Independently authored structural fixture, never an actual QNX executable."""
    strings=bytearray(b'\0');offsets={}
    for name in (*needed,soname,runpath):
        if name is not None and name not in offsets:offsets[name]=len(strings);strings.extend(name.encode()+b'\0')
    ehsize,phsize=(52,32) if bits==32 else (64,56);phnum=2+bool(interpreter);size=2048;data=bytearray(size)
    data[:16]=b'\x7fELF'+bytes((1 if bits==32 else 2,1 if endian=='<' else 2,1,osabi,0))+bytes(7)
    fmt=endian+('HHIIIIIHHHHHH' if bits==32 else 'HHIQQQIHHHHHH')
    struct.pack_into(fmt,data,16,3,machine,1,0x10000,ehsize,0,flags,ehsize,phsize,phnum,0,0,0)
    tags=[(5,0x10000+512),(10,len(strings))]+[(1,offsets[n]) for n in needed]
    if soname:tags.append((14,offsets[soname]))
    if runpath:tags.append((29,offsets[runpath]))
    tags.append((0,0));dfmt=endian+('iI' if bits==32 else 'qQ');dynamic=b''.join(struct.pack(dfmt,*t) for t in tags)
    headers=[(1,0,0x10000,size,size),(2,1024,0x10000+1024,len(dynamic),len(dynamic))]
    if interpreter:
        raw=interpreter.encode()+b'\0';data[1536:1536+len(raw)]=raw;headers.append((3,1536,0x10000+1536,len(raw),len(raw)))
    for i,(kind,offset,va,filesz,memsz) in enumerate(headers):
        if bits==32:values=(kind,offset,va,va,filesz,memsz,5,4);pfmt='IIIIIIII'
        else:values=(kind,5,offset,va,va,filesz,memsz,4);pfmt='IIQQQQQQ'
        struct.pack_into(endian+pfmt,data,ehsize+i*phsize,*values)
    data[512:512+len(strings)]=strings;data[1024:1024+len(dynamic)]=dynamic
    return data


def be_crc(raw):
    # Independent reflected zlib oracle, transformed into the on-disk MSB CRC.
    flipped=bytes(int(f'{b:08b}'[::-1],2) for b in raw)
    return int(f'{(zlib.crc32(flipped,0xffffffff)^0xffffffff):032b}'[::-1],2)


def image_fixture(*,cycle=False,longname=False,bad_pointer=False):
    bs=512;blocks=64;base=12288;image=bytearray(base+blocks*bs+4096)
    superblock=bytearray(512);struct.pack_into('<IIQ',superblock,0,0x68191122,0,3)
    struct.pack_into('<6I',superblock,48,bs,8,4,blocks,32,0)
    def node(at,size,pointers):
        struct.pack_into('<Q',superblock,at,size)
        struct.pack_into('<16I',superblock,at+8,*(pointers+[0xffffffff]*(16-len(pointers))))
    node(72,1024,[0,1]);node(232,512,[2])
    struct.pack_into('<I',superblock,4,be_crc(superblock[8:]))
    image[8192:8704]=superblock;second=base+blocks*bs;image[second:second+512]=superblock
    def inode(number,size,mode,pointers,status):
        at=base+(number-1)*128;struct.pack_into('<Q',image,at,size);struct.pack_into('<H',image,at+32,mode)
        struct.pack_into('<16I',image,at+36,*(pointers+[0xffffffff]*(16-len(pointers))));image[at+101]=status
    inode(1,512,stat.S_IFDIR|0o755,[3],1)
    binary=elf(needed=(),interpreter=None);inode(2,len(binary),stat.S_IFREG|0o755,[999 if bad_pointer else 4,5,6,7],3)
    image[base+4*bs:base+4*bs+len(binary)]=binary
    target=b'/host/secret';inode(3,len(target),stat.S_IFLNK|0o777,[8],3);image[base+8*bs:base+8*bs+len(target)]=target
    names=[(1,'.'),(1,'..'),(1 if cycle else 2,'app'),(3,'alias')]
    for n,(ino,name) in enumerate(names):
        at=base+3*bs+n*32;struct.pack_into('<I',image,at,ino);image[at+4]=len(name);image[at+5:at+5+len(name)]=name.encode()
    if longname:
        name=b'very-long-filename-for-synthetic-app';at=base+3*bs+2*32;image[at+4]=255;struct.pack_into('<I',image,at+8,0)
        checksum=0
        for byte in name:checksum=((checksum>>1)+byte)^(0x80000000 if checksum&1 else 0)
        struct.pack_into('<I',image,at+12,checksum);struct.pack_into('<H',image,base+2*bs,len(name));image[base+2*bs+2:base+2*bs+2+len(name)]=name
    return image


def der(tag,payload):
    n=len(payload);length=bytes([n]) if n<128 else bytes([0x80+(n.bit_length()+7)//8])+n.to_bytes((n.bit_length()+7)//8,'big')
    return bytes([tag])+length+payload


def version_fixture(payloads,part='ABCD-14G381-AAA'):
    text=f'Ford Part Number = {part}\nVersion Number = SYNTHETIC_3.4_TEST\nType = Application\n'
    for n,(name,raw) in enumerate(payloads.items(),1):text+=f'File{n} = {name}\nFile{n} Hash Value = {hashlib.sha256(raw).hexdigest()}\nFile{n} Size = {len(raw)}\n'
    text+='Save Location = /fs/mp/\n'
    return der(0x30,der(6,bytes.fromhex('2a864886f70d010702'))+der(4,text.encode()))


class ReferenceTests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory();self.addCleanup(self.tmp.cleanup);self.root=Path(self.tmp.name).resolve()
    def write_elf(self,name='binary',**kwargs):
        path=self.root/name;path.parent.mkdir(parents=True,exist_ok=True);path.write_bytes(elf(**kwargs));return path
    def tar(self,entries,mode='w:gz',name='ABCD-14G381-AAA_1234567890.tar.gz'):
        path=self.root/name
        with tarfile.open(path,mode) as archive:
            for name,raw,kind in entries:
                item=tarfile.TarInfo(name);item.type=kind;item.mode=0o7777;item.size=len(raw) if kind==tarfile.REGTYPE else 0
                if kind in (tarfile.SYMTYPE,tarfile.LNKTYPE):item.linkname='../outside'
                archive.addfile(item,io.BytesIO(raw) if raw else None)
        return path
    def test_elf32_and64_both_endian_and_dynamic_metadata(self):
        for bits in (32,64):
            for endian in ('<','>'):
                with self.subTest(bits=bits,endian=endian):
                    result=inspect_elf(self.write_elf(bits=bits,endian=endian,soname='example.so',runpath='$ORIGIN/../lib'))
                    self.assertEqual(result['bits'],bits);self.assertEqual(result['endianness'],'little' if endian=='<' else 'big')
                    self.assertEqual(result['architecture'],'ARM');self.assertEqual(result['needed'],['libc.so.1']);self.assertEqual(result['soname'],'example.so')
                    self.assertEqual(result['runpath'],'$ORIGIN/../lib');self.assertFalse(result['qnx_qualified']);self.assertFalse(result['executed'])
    def test_osabi_zero_or_loader_hint_does_not_qualify_qnx(self):
        result=inspect_elf(self.write_elf());self.assertEqual(result['osabi_name'],'System V / unspecified');self.assertIn('candidate',result['runtime_hint']);self.assertFalse(result['abi_execution_qualified'])
        result=inspect_elf(self.write_elf(interpreter='/lib/ld-musl-armhf.so.1'));self.assertIn('Linux',result['runtime_hint']);self.assertFalse(result['qnx_qualified'])
    def test_elf_architectures_and_unknown_float_abi(self):
        for machine,name,bits in ((3,'x86',32),(62,'x86_64',64),(183,'AArch64',64),(65500,'unknown',32)):
            with self.subTest(machine=machine):
                result=inspect_elf(self.write_elf(machine=machine,bits=bits,flags=0,interpreter=None,needed=()))
                self.assertEqual(result['architecture'],name);self.assertIsNone(result['interpreter']);self.assertEqual(result['needed'],[])
        self.assertEqual(inspect_elf(self.write_elf(flags=0))['float_abi'],'not established')
    def test_malformed_identity_program_table_and_segments_refused(self):
        for mutate in (lambda b:b.__setitem__(4,0),lambda b:b.__setitem__(5,0),lambda b:struct.pack_into('<I',b,28,1000000),lambda b:struct.pack_into('<H',b,44,65535),lambda b:struct.pack_into('<I',b,52+16,1000000)):
            raw=elf();mutate(raw);path=self.root/'bad';path.write_bytes(raw)
            with self.assertRaises(ValueError):inspect_elf(path)
        short=self.root/'short';short.write_bytes(b'\x7fELF')
        with self.assertRaises(ValueError):inspect_elf(short)
    def test_dynamic_table_bad_mapping_string_bounds_and_termination(self):
        for mutate in (lambda b:struct.pack_into('<I',b,1028,0x99999999),lambda b:struct.pack_into('<I',b,1036,4*1024**2+1),lambda b:struct.pack_into('<I',b,1044,9999),lambda b:b.__setitem__(slice(512,523),b'x'*11)):
            raw=elf();mutate(raw);path=self.root/'bad';path.write_bytes(raw)
            with self.assertRaises(ValueError):inspect_elf(path)
        raw=elf();struct.pack_into('<iI',raw,1048,1,1);path.write_bytes(raw)
        with self.assertRaisesRegex(ValueError,'Unterminated'):inspect_elf(path)
    def test_contradictory_float_and_unterminated_interpreter_refused(self):
        with self.assertRaises(ValueError):inspect_elf(self.write_elf(flags=0x5000600))
        raw=elf();raw[1536:1536+20]=b'x'*20;path=self.root/'bad';path.write_bytes(raw)
        with self.assertRaises(ValueError):inspect_elf(path)
    def test_inspection_inventory_has_no_identity_or_execution_overclaim(self):
        package=self.tar([('dir',b'',tarfile.DIRTYPE),('dir/app',bytes(elf()),tarfile.REGTYPE)])
        result=inspect_reference_package(package)
        self.assertEqual(result['package_part_number'],'ABCD-14G381-AAA');self.assertIsNone(result['package_version']);self.assertEqual(len(result['entries']),2)
        for field in ('executed','issuer_authenticated','license_verified','qnx_qualified','bootable_qualified'):self.assertFalse(result[field])
        self.assertEqual(result['authorization'],'not established');self.assertFalse((self.root/'dir').exists())
    def test_extraction_is_new_private_inert_and_integrity_recorded(self):
        package=self.tar([('dir',b'',tarfile.DIRTYPE),('dir/install.sh',b'exit 99\n',tarfile.REGTYPE),('dir/app',bytes(elf()),tarfile.REGTYPE)])
        destination=self.root/'extracted';digest=hashlib.sha256(package.read_bytes()).hexdigest()
        result=extract_reference_package(package,destination,authorized=True,expected_sha256=digest)
        self.assertEqual((destination/'dir/install.sh').read_bytes(),b'exit 99\n');self.assertEqual(stat.S_IMODE((destination/'dir/app').stat().st_mode),0o600)
        self.assertEqual(stat.S_IMODE(destination.stat().st_mode),0o700);self.assertFalse(result['executed'])
        manifest=json.loads((destination/'syncscan-reference-manifest.json').read_text());self.assertEqual(manifest['sha256'],digest)
        self.assertEqual(dependency_plan(destination)['dependencies'][0]['status'],'missing')
    def test_required_authorization_identity_and_destination_guards(self):
        package=self.tar([('file',b'inert',tarfile.REGTYPE)]);dest=self.root/'output'
        with self.assertRaises(ValueError):extract_reference_package(package,dest)
        with self.assertRaises(ValueError):extract_reference_package(package,dest,authorized=True,expected_sha256='0'*64)
        dest.mkdir();(dest/'preserve').write_text('precious')
        with self.assertRaises(ValueError):extract_reference_package(package,dest,authorized=True)
        self.assertEqual((dest/'preserve').read_text(),'precious')
    def test_links_special_files_traversal_and_reserved_paths_rejected(self):
        entries=[('../escape',tarfile.REGTYPE),('/escape',tarfile.REGTYPE),('C:/escape',tarfile.REGTYPE),('a\\b',tarfile.REGTYPE),('a/./b',tarfile.REGTYPE),('link',tarfile.SYMTYPE),('hardlink',tarfile.LNKTYPE),('fifo',tarfile.FIFOTYPE),('device',tarfile.CHRTYPE),('syncscan-reference-manifest.json',tarfile.REGTYPE)]
        for name,kind in entries:
            with self.subTest(name=name):
                package=self.tar([(name,b'',kind)])
                with self.assertRaises(ValueError):extract_reference_package(package,self.root/'output',authorized=True)
                self.assertFalse((self.root/'output').exists())
    def test_case_unicode_and_file_directory_collisions_rejected(self):
        for names in (['File','file'],['\u00e9','e\u0301'],['a','a/b'],['a/b','a']):
            with self.subTest(names=names):
                package=self.tar([(name,b'inert',tarfile.REGTYPE) for name in names])
                with self.assertRaises(ValueError):inspect_reference_package(package)
    def test_safe_dot_root_prefixes_are_normalized(self):
        package=self.tar([('.',b'',tarfile.DIRTYPE),('./dir',b'',tarfile.DIRTYPE),('./dir/file',b'inert',tarfile.REGTYPE)])
        extract_reference_package(package,self.root/'output',authorized=True)
        self.assertEqual((self.root/'output/dir/file').read_bytes(),b'inert')
    def test_archive_total_and_entry_bounds(self):
        package=self.tar([('a',b'x'*1024,tarfile.REGTYPE),('b',b'x',tarfile.REGTYPE)])
        with self.assertRaises(ValueError):inspect_reference_package(package,max_expanded=1024)
        with self.assertRaises(ValueError):inspect_reference_package(package,max_files=1)
        for budget in (-1,True,9*1024**3):
            with self.assertRaises(ValueError):inspect_reference_package(package,max_expanded=budget)
    def test_low_capacity_and_interrupted_output_leave_no_destination(self):
        package=self.tar([('file',b'inert',tarfile.REGTYPE)]);dest=self.root/'output'
        disk=type('Disk',(),{'free':1})()
        with patch('syncscan.reference_packages.shutil.disk_usage',return_value=disk),self.assertRaises(ValueError):extract_reference_package(package,dest,authorized=True)
        original=os.fsync
        def fail(_):raise OSError('synthetic interrupted write')
        with patch('syncscan.reference_packages.os.fsync',side_effect=fail),self.assertRaises(OSError):extract_reference_package(package,dest,authorized=True)
        self.assertFalse(dest.exists());self.assertFalse(list(self.root.glob('.syncscan-reference-*')))
    def test_symlinked_source_destination_or_dependency_tree_rejected(self):
        package=self.tar([('file',b'inert',tarfile.REGTYPE)]);link=self.root/'link';link.symlink_to(package)
        with self.assertRaises(OSError):inspect_reference_package(link)
        outside=self.root/'outside';outside.mkdir();parent=self.root/'parent';parent.symlink_to(outside,target_is_directory=True)
        with self.assertRaises(ValueError):extract_reference_package(package,parent/'output',authorized=True)
        tree=self.root/'tree';tree.mkdir();(tree/'host').symlink_to('/bin/sh')
        with self.assertRaises(ValueError):dependency_plan(tree)
    def test_dependency_candidates_missing_ambiguous_and_wrong_abi(self):
        root=self.root/'tree';root.mkdir();app=self.write_elf('tree/bin/app',interpreter=None)
        missing=dependency_plan(root);self.assertEqual(missing['missing_dependencies'][0]['name'],'libc.so.1')
        self.write_elf('tree/lib/libc.so.1',needed=(),interpreter=None,soname='libc.so.1')
        ready=dependency_plan(root);self.assertEqual(ready['dependencies'][0]['status'],'candidate-present');self.assertFalse(ready['execution_qualified']);self.assertFalse(ready['host_dependency_fallback'])
        self.write_elf('tree/other/libc.so.1',needed=(),interpreter=None,soname='libc.so.1')
        self.assertEqual(dependency_plan(root)['dependencies'][0]['status'],'ambiguous')
        (root/'other/libc.so.1').unlink();self.write_elf('tree/lib/libc.so.1',machine=183,bits=64,flags=0,needed=(),interpreter=None)
        self.assertEqual(dependency_plan(root)['dependencies'][0]['status'],'abi-mismatch')
    def test_absolute_interpreter_candidate_is_resolved_within_root_only(self):
        root=self.root/'tree';root.mkdir();self.write_elf('tree/app');self.write_elf('tree/usr/lib/ldqnx.so.2',needed=(),interpreter=None);self.write_elf('tree/lib/libc.so.1',needed=(),interpreter=None)
        result=dependency_plan(root);self.assertFalse(result['missing_dependencies']);self.assertEqual(len(result['dependencies']),2)
        self.assertFalse(result['qnx_qualified']);self.assertFalse(result['loader_search_qualified'])
    def test_zip_crc_corruption_is_detected_during_extraction(self):
        path=self.root/'package.zip'
        with zipfile.ZipFile(path,'w',compression=zipfile.ZIP_STORED) as z:z.writestr('file',b'inert-content')
        raw=path.read_bytes();path.write_bytes(raw.replace(b'inert-content',b'WRONG-content'))
        with self.assertRaises(zipfile.BadZipFile):extract_reference_package(path,self.root/'output',authorized=True)
        self.assertFalse((self.root/'output').exists())
    def test_compressed_tar_pax_bomb_rejected(self):
        path=self.root/'bomb.tar.gz';header=tarfile.TarInfo('pax');header.type=tarfile.XHDTYPE;header.size=2**30
        with gzip.open(path,'wb') as out:out.write(header.tobuf()+b'\0'*(5*1024**2))
        with self.assertRaisesRegex(ValueError,'budget'):inspect_reference_package(path,max_expanded=1024)
    def test_xz_header_cannot_request_unbounded_decoder_memory(self):
        # Modify only the LZMA2 dictionary property and its public block CRC.
        # This does not allocate a large compression dictionary in the fixture.
        raw=bytearray(lzma.compress(b'inert',format=lzma.FORMAT_XZ,preset=0))
        self.assertEqual(raw[14:16],b'\x21\x01');raw[16]=30 #128MiB requested dictionary
        crc_at=12+(raw[12]+1)*4-4
        struct.pack_into('<I',raw,crc_at,zlib.crc32(raw[12:crc_at]))
        path=self.root/'large-dictionary.tar.xz';path.write_bytes(raw)
        with self.assertRaisesRegex(ValueError,'memory limit'):inspect_reference_package(path)
    def test_valid_zip_bz2_and_xz_extraction(self):
        path=self.root/'package.zip'
        with zipfile.ZipFile(path,'w') as z:z.writestr('file',b'inert')
        extract_reference_package(path,self.root/'zip',authorized=True)
        for mode,name in (('w:bz2','bz2'),('w:xz','xz')):
            path=self.tar([('file',b'inert',tarfile.REGTYPE)],mode=mode,name='package.'+name)
            extract_reference_package(path,self.root/name,authorized=True);self.assertEqual((self.root/name/'file').read_bytes(),b'inert')

class ActualFormatSafetyTests(unittest.TestCase):
    setUp=ReferenceTests.setUp
    tar=ReferenceTests.tar
    def test_gzip_truncated_trailer_and_crc_rejected_during_inventory(self):
        original=self.tar([('file',b'inert payload',tarfile.REGTYPE)]).read_bytes()
        for raw in (original[:-4],original[:-8]+bytes([original[-8]^1])+original[-7:]):
            path=self.root/'broken.tar.gz';path.write_bytes(raw)
            with self.assertRaises((OSError,EOFError,ValueError)):inspect_reference_package(path)
    def test_zip_crc_rejected_by_inspection_before_indexing(self):
        path=self.root/'package.zip'
        with zipfile.ZipFile(path,'w',compression=zipfile.ZIP_STORED) as z:z.writestr('file',b'inert-content')
        path.write_bytes(path.read_bytes().replace(b'inert-content',b'WRONG-content'))
        with self.assertRaises(zipfile.BadZipFile):inspect_reference_package(path)
    def test_note_segment_can_have_zero_memory_size(self):
        raw=elf();struct.pack_into('<I',raw,52+2*32,4);struct.pack_into('<I',raw,52+2*32+20,0)
        path=self.root/'binary';path.write_bytes(raw)
        self.assertEqual(inspect_elf(path)['architecture'],'ARM')
    def test_der_payload_hashes_verified_without_issuer_trust(self):
        payloads={'apps.tar.gz':b'archive','QNX-IFS':b'boot','MLO':b'loader'}
        for name,raw in payloads.items():(self.root/name).write_bytes(raw)
        path=self.root/'Version.der';path.write_bytes(version_fixture(payloads))
        result=inspect_version_der(path,payload_root=self.root)
        self.assertTrue(result['embedded_payload_integrity_verified']);self.assertFalse(result['issuer_trusted']);self.assertFalse(result['cms_signature_verified'])
        (self.root/'MLO').write_bytes(b'tampered')
        with self.assertRaises(ValueError):inspect_version_der(path,payload_root=self.root)
    def test_der_traversal_indefinite_truncation_and_nesting_refused(self):
        path=self.root/'Version.der'
        for raw in (b'\x30\x80',der(0x30,der(6,b'\x80')),b'\x30\x04\x00'):
            path.write_bytes(raw)
            with self.assertRaises(ValueError):inspect_version_der(path)
        raw=der(4,b'content')
        for _ in range(20):raw=der(0x30,raw)
        path.write_bytes(raw)
        with self.assertRaises(ValueError):inspect_version_der(path)
        path.write_bytes(version_fixture({'../outside':b'inert'}))
        with self.assertRaises(ValueError):inspect_version_der(path,payload_root=self.root)
    def test_qnx_image_crc_metadata_longnames_and_nonfollowed_links(self):
        path=self.root/'image';path.write_bytes(image_fixture(longname=True));destination=self.root/'analysis'
        result=analyze_qnx6_image(path,destination,authorized=True)
        self.assertEqual(result['elf_count'],1);self.assertEqual(result['symlinks'],1);self.assertEqual(result['elfs_parsed'],1)
        inventory=json.loads((destination/'inventory.json').read_text())
        link=next(e for e in inventory['entries'] if e['kind']=='symlink');self.assertEqual(link['target'],'/host/secret');self.assertFalse(link['followed'])
        self.assertTrue(any('very-long-filename' in e['path'] for e in inventory['entries']))
        self.assertFalse(any(p.is_symlink() for p in destination.rglob('*')));self.assertFalse(result['qnx_executed'])
    def test_qnx_corrupt_superblock_pointer_cycle_and_bounds_fail_closed(self):
        path=self.root/'image'
        for variant in ('checksum','pointer','cycle'):
            raw=image_fixture(bad_pointer=variant=='pointer',cycle=variant=='cycle')
            if variant=='checksum':raw[8192+20]^=1
            path.write_bytes(raw);destination=self.root/('result-'+variant)
            with self.subTest(variant=variant),self.assertRaises(ValueError):analyze_qnx6_image(path,destination,authorized=True)
            self.assertFalse(destination.exists())
        path.write_bytes(image_fixture())
        with self.assertRaises(ValueError):analyze_qnx6_image(path,self.root/'output')
        with self.assertRaises(ValueError):analyze_qnx6_image(path,self.root/'output',authorized=True,max_entries=1)
        with self.assertRaises(ValueError):QNX6Image(path,max_seconds=0)
    def test_real_format_wrapper_preserves_explicit_no_execution_scope(self):
        image=bytes(image_fixture());nested=io.BytesIO()
        with tarfile.open(fileobj=nested,mode='w:gz') as archive:
            member=tarfile.TarInfo('apps.img');member.size=len(image);archive.addfile(member,io.BytesIO(image))
        payloads={'apps.tar.gz':nested.getvalue(),'QNX-IFS':b'TI-OMAP5432-Pasa-Ford-Sync3 Cortex A15 6.5.0','MLO':b'OMAP54XX inert fixture'}
        entries=[('Version.der',version_fixture(payloads),tarfile.REGTYPE)]+[(name,raw,tarfile.REGTYPE) for name,raw in payloads.items()]
        package=self.tar(entries);output=self.root/'reference';digest=hashlib.sha256(package.read_bytes()).hexdigest()
        report=analyze_sync_package(package,output,authorized=True,expected_sha256=digest)
        self.assertEqual(report['kind'],'qnx-runtime-factory-candidate');self.assertEqual(report['image']['elf_count'],1);self.assertEqual(report['cpu_candidate'],'TI OMAP5432 / Cortex-A15')
        self.assertFalse(report['factory_sync_executed']);self.assertFalse(report['qnx_runtime_executed'])
        again=analyze_sync_package(package,output,authorized=True,expected_sha256=digest);self.assertEqual(again['source_sha256'],digest)
        hashed=self.root/digest;hashed.write_bytes(package.read_bytes())
        cas=analyze_sync_package(hashed,self.root/'hashed-reference',authorized=True,expected_sha256=digest)
        self.assertEqual(cas['part_number'],'ABCD-14G381-AAA');self.assertFalse(cas['executed'])
        with self.assertRaises(ValueError):analyze_sync_package(package,output,authorized=True,expected_sha256='0'*64)
        limited=self.root/'limited-reference'
        with self.assertRaisesRegex(ValueError,'storage budget'):analyze_sync_package(package,limited,authorized=True,storage_budget=64*1024**2)
        self.assertFalse((limited/'outer').exists())


if __name__=='__main__':unittest.main()
