"""Authored ELF fixtures only; proprietary software is never a test fixture."""
import hashlib
import json
from pathlib import Path
import struct
import sys
import tempfile
import unittest
from unittest.mock import patch
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'tools'))
sys.path.insert(0, str(Path(__file__).resolve().parent))
from test_reference_packages import elf
from syncscan.compatibility_analysis import inspect_symbols, arm_attributes, inspect_reference, compare_references


def fixture(*, bits=32, endian='<', export='screen_create_context', invalid=False, attributes=True):
    raw=elf(bits=bits,endian=endian,needed=(),interpreter=None);raw.extend(bytes(4096-len(raw)))
    names=b'\0.shstrtab\0.dynstr\0.dynsym\0.text\0.ARM.attributes\0';strings=b'\0needs_runtime\0optional_runtime\0'+export.encode()+b'\0hidden\0'
    raw[2048:2048+len(names)]=names;raw[2304:2304+len(strings)]=strings
    offsets={s:strings.index(s.encode()) for s in ['needs_runtime','optional_runtime',export,'hidden']}
    symbols=[(0,0,0,0,0,0),(offsets['needs_runtime'],0,0,0x12,0,0),
             (offsets['optional_runtime'],0,0,0x22,0,0),(offsets[export],123,4,0x12,0,30 if invalid else 4),
             (offsets['hidden'],123,4,0x12,2,4)]
    fmt=endian+('IIIBBH' if bits==32 else 'IBBHQQ');size=16 if bits==32 else 24
    for i,(name,value,length,info,other,index) in enumerate(symbols):
        values=(name,value,length,info,other,index) if bits==32 else (name,info,other,index,value,length)
        struct.pack_into(fmt,raw,2560+i*size,*values)
    body=b'\x05Cortex-A15\0\x06\x0a\x07A\x1c\x00';sub=b'\x01'+struct.pack(endian+'I',len(body)+5)+body
    vendor=b'aeabi\0'+sub;attrs=b'A'+struct.pack(endian+'I',len(vendor)+4)+vendor
    raw[2800:2800+len(attrs)]=attrs
    sections=[(0,0,0,0,0,0,0,0,0,0), (names.index(b'.shstrtab'),3,0,0,2048,len(names),0,0,1,0),
              (names.index(b'.dynstr'),3,0,0,2304,len(strings),0,0,1,0),
              (names.index(b'.dynsym'),11,0,0,2560,len(symbols)*size,2,0,4,size),
              (names.index(b'.text'),1,0,0,1536,4,0,0,4,0)]
    if attributes:sections.append((names.index(b'.ARM.attributes'),0x70000003,0,0,2800,len(attrs),0,0,1,0))
    shsize=40 if bits==32 else 64
    header=list(struct.unpack(endian+('HHIIIIIHHHHHH' if bits==32 else 'HHIQQQIHHHHHH'),raw[16:52 if bits==32 else 64]))
    header[5]=3072;header[10]=shsize;header[11]=len(sections);header[12]=1
    struct.pack_into(endian+('HHIIIIIHHHHHH' if bits==32 else 'HHIQQQIHHHHHH'),raw,16,*header)
    for i,section in enumerate(sections):struct.pack_into(endian+('IIIIIIIIII' if bits==32 else 'IIQQQQIIQQ'),raw,3072+i*shsize,*section)
    return raw


class BinaryTests(unittest.TestCase):
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory();self.addCleanup(self.temp.cleanup);self.root=Path(self.temp.name).resolve()
    def file(self,raw,name='binary'):
        p=self.root/name;p.write_bytes(raw);return p
    def reference(self,name,raw,version='3.4.11111',part='ABCD-14G381-AA'):
        root=self.root/name;analysis=root/'analysis';(analysis/'elf').mkdir(parents=True)
        sha=hashlib.sha256(raw).hexdigest();(analysis/'elf'/f'{sha}.elf').write_bytes(raw)
        listing={'elfs':[{'sha256':sha,'retained_path':f'elf/{sha}.elf','path':'/apps/usr/lib/libscreenfixture.so'}]}
        (analysis/'elf-analysis.json').write_text(json.dumps(listing));(analysis/'inventory.json').write_text(json.dumps({'image_sha256':'2'*64,'entries':[{'path':'/apps/usr/lib/libscreenfixture.so','kind':'regular','format':'ELF','sha256':sha},{'path':'/etc/startup.conf','kind':'file','bytes':4,'sha256':'3'*64}]}))
        report={'kind':'qnx-runtime-factory-candidate','executed':False,'part_number':part,'version':'SYNCGen3.0_'+version+'_PRODUCT','source_sha256':hashlib.sha256(name.encode()).hexdigest(),'source_bytes':123,'image':{'image_sha256':'2'*64},'paths':{'analysis':str(analysis)}}
        p=root/'analysis.json';p.write_text(json.dumps(report));return p
    def test_dynsym_all_classes_and_byte_orders(self):
        for bits in (32,64):
            for endian in ('<','>'):
                with self.subTest(bits=bits,endian=endian):
                    r=inspect_symbols(self.file(fixture(bits=bits,endian=endian)))
                    self.assertEqual(r['imports'],['needs_runtime']);self.assertEqual(r['weak_imports'],['optional_runtime'])
                    self.assertEqual(r['exports'],['screen_create_context']);self.assertEqual(r['symbols_observed'],5)
                    self.assertEqual(r['arm_attributes']['observed_file_attributes']['cpu_name'],'Cortex-A15')
                    self.assertEqual(r['arm_attributes']['observed_file_attributes']['vfp_args'],0)
                    self.assertFalse(r['executed']);self.assertFalse(r['runtime_qualified'])
    def test_stripped_symbol_marker_invalid_index_excluded_not_followed(self):
        r=inspect_symbols(self.file(fixture(invalid=True)))
        self.assertEqual(r['exports'],[]);self.assertEqual(r['invalid_symbol_section_indices'],1)
        self.assertEqual(r['status'],'observed-with-limitations')
    def test_section_table_missing_is_explicit_limitation(self):
        r=inspect_symbols(self.file(elf()));self.assertEqual(r['status'],'section-table-absent');self.assertEqual(r['exports'],[])
    def test_table_link_string_and_count_malformed_fail_closed(self):
        variants=[]
        b=fixture();struct.pack_into('<H',b,48,5000);variants.append(b)
        b=fixture();struct.pack_into('<I',b,3072+3*40+24,99);variants.append(b)
        b=fixture();struct.pack_into('<I',b,3072+3*40+36,1);variants.append(b)
        b=fixture();struct.pack_into('<I',b,2560+16,65535);variants.append(b)
        b=fixture();struct.pack_into('<I',b,3072+2*40+20,17*1024**2);variants.append(b)
        for i,b in enumerate(variants):
            with self.subTest(i=i),self.assertRaises(ValueError):inspect_symbols(self.file(b))
    def test_arm_attributes_unknown_bounds_and_conflicts(self):
        with self.assertRaises(ValueError):arm_attributes(b'A'+struct.pack('<I',65535)+b'aeabi\0','<')
        with self.assertRaises(ValueError):arm_attributes(b'X','<')
        def attributes(body):
            sub=b'\x01'+struct.pack('<I',len(body)+5)+body;v=b'aeabi\0'+sub
            return b'A'+struct.pack('<I',len(v)+4)+v
        r=arm_attributes(attributes(b'\x06\x0a\x7f\x01'),'<');self.assertEqual(r['unparsed_tags'],[127])
        with self.assertRaises(ValueError):arm_attributes(attributes(b'\x06\x0a\x06\x09'),'<')
        with self.assertRaises(ValueError):arm_attributes(attributes(b'\x05no-nul'),'<')
    def test_references_preserve_provenance_and_no_execution(self):
        a=self.reference('a',fixture());b=self.reference('b',fixture(export='screen_create_context_new'),version='3.4.22222',part='ABCD-14G381-BB')
        output=self.root/'private.json';public=self.root/'public.json'
        result=compare_references([a,b],output,public,inspection_root=self.root)
        self.assertEqual(result['comparison']['common_paths'],1);self.assertEqual(result['comparison']['paths_with_removed_exports'],1)
        self.assertEqual(result['comparison']['paths_with_added_exports'],1);self.assertFalse(result['factory_execution_qualified'])
        detail=json.loads(output.read_text());self.assertEqual(detail['path_comparisons'][0]['exports_removed'],['screen_create_context'])
        text=public.read_text();self.assertNotIn('needs_runtime',text);self.assertNotIn('screen_create_context',text);self.assertNotIn(str(self.root),text)
        self.assertEqual(result['interface_families']['graphics']['reference_binary_counts'],[1,1])
    def test_corruption_symlinks_escaping_references_and_duplicate_rejected(self):
        a=self.reference('a',fixture());report=json.loads(a.read_text());analysis=Path(report['paths']['analysis'])
        binary=next((analysis/'elf').glob('*'));binary.write_bytes(b'tampered')
        with self.assertRaises(ValueError):inspect_reference(a,inspection_root=self.root)
        a=self.reference('b',fixture());with_report=json.loads(a.read_text());with_report['paths']['analysis']=str(self.root.parent);a.write_text(json.dumps(with_report))
        with self.assertRaises(ValueError):inspect_reference(a,inspection_root=self.root)
        a=self.reference('c',fixture());b=self.root/'linked';b.symlink_to(a)
        with self.assertRaises(ValueError):inspect_reference(b,inspection_root=self.root)
        with self.assertRaises(ValueError):compare_references([a,a],inspection_root=self.root)
        with self.assertRaises(ValueError):compare_references([a],inspection_root=self.root)
        with self.assertRaises(ValueError):inspect_reference(a,inspection_root=self.root,timeout=0)
    def test_untrusted_report_shapes_and_provenance_fail_closed(self):
        a=self.reference('a',fixture()); original=a.read_text()
        for malformed in ([],{}, {'kind':'qnx-runtime-factory-candidate','executed':False}, {**json.loads(original),'source_bytes':float('nan')}, {**json.loads(original),'paths':[]}):
            a.write_text(json.dumps(malformed))
            with self.assertRaises(ValueError):inspect_reference(a,inspection_root=self.root)
        a.write_text(original);r=json.loads(original);inventory=Path(r['paths']['analysis'])/'inventory.json'
        inventory.write_text(json.dumps({'image_sha256':'0'*64,'entries':[]}))
        with self.assertRaises(ValueError):inspect_reference(a,inspection_root=self.root)
    def test_no_extractor_or_subprocess_used(self):
        a=self.reference('a',fixture());b=self.reference('b',fixture(export='other'))
        with patch('subprocess.run',side_effect=AssertionError('No process allowed')):
            result=compare_references([a,b],inspection_root=self.root)
        self.assertFalse(result['runtime_executed'])

if __name__=='__main__':unittest.main()
