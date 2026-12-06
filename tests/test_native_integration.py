import ast
import copy
import json
from pathlib import Path
import sys
import unittest
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'tools'))
from syncscan.compatibility_analysis import dependency_graph
from syncscan.knowledge import KnowledgeBase,normalize_apim_decoder,SharedKnowledgePolicy,validate_definition

class NativeIntegrationTests(unittest.TestCase):
    def test_actual_component_fixed_count_copy_under_sanitizers(self):
        import shutil, subprocess, tempfile
        compiler=shutil.which('cc')
        if not compiler:self.skipTest('Native C compiler unavailable')
        source=Path(__file__).resolve().parents[1]/'emulation/compat/component_string.c'
        with tempfile.TemporaryDirectory() as directory:
            folder=Path(directory);caller=folder/'copy.c';binary=folder/'copy'
            caller.write_text('#include <stddef.h>\n#include <string.h>\n#include '+json.dumps(str(source))+r"""
int main(void){unsigned count,i;unsigned char out[32];char repeated[]="aaaab",bytes[]={1,(char)0xff,2,0};
 char *(*volatile find)(const char *,const char *)=ss_component_strstr;
 if(find(repeated,"aaab")!=repeated+1||find(repeated,"")!=repeated||find(repeated,"aabx")||find("","x")||find(repeated,"aaaabx")||find(bytes,bytes+1)!=bytes+1)return 4;
 char *(*volatile copy)(char *,const char *,size_t)=ss_component_strncpy;
 for(count=0;count<=16;count++){
  memset(out,0x5a,sizeof(out));
  if(copy((char *)out+4,"abc",count)!=(char *)out+4)return 1;
  for(i=0;i<32;i++){unsigned expected=0x5a;
   if(i>=4&&i<4+count)expected=i<7?(unsigned char)"abc"[i-4]:0;
   if(out[i]!=expected)return 2;
  }
 }
 memset(out,0x5a,sizeof(out));copy((char *)out+4,"abcdefghijklmnop",16);
 if(memcmp(out+4,"abcdefghijklmnop",16)||out[3]!=0x5a||out[20]!=0x5a)return 3;
 return 0;
}
""")
            subprocess.run([compiler,'-std=c99','-O1','-fno-builtin','-fsanitize=address,undefined','-fno-omit-frame-pointer',str(caller),'-o',str(binary)],check=True,capture_output=True,timeout=30)
            subprocess.run([str(binary)],check=True,capture_output=True,timeout=10)
    @unittest.skipUnless(sys.platform=='darwin' and Path('/usr/bin/sandbox-exec').is_file(),'Actual macOS sandbox command required')
    def test_native_step_failure_reports_actual_exit_status_and_keeps_log(self):
        import tempfile
        from syncscan.qnx_toolchain import Toolchain
        with tempfile.TemporaryDirectory() as directory:
            tool=Toolchain(Path(directory).resolve())
            with self.assertRaisesRegex(ValueError,r'exit 4, expected 0'):
                tool.command(['/bin/sh','-c','exit 4'],tool.root/'build','known-exit-four',seconds=5)
            self.assertTrue((tool.root/'logs/known-exit-four').is_file())

    def test_ifs_output_never_accepts_paths_links_or_executable_files(self):
        import tempfile
        from syncscan.ifs_analysis import validate_inventory
        with tempfile.TemporaryDirectory() as directory:
            folder=Path(directory)
            base={'parser':'qnx-ifs 0.2.0','executed':False,'entries':[{'path':'usr/lib/test','elf':'../bad.elf'}]}
            (folder/'inventory.json').write_text(json.dumps(base))
            with self.assertRaises(ValueError):validate_inventory(folder)
            base['entries'][0]['elf']='1.elf';(folder/'1.elf').write_bytes(b'not an ELF');(folder/'1.elf').chmod(0o700)
            (folder/'inventory.json').write_text(json.dumps(base))
            with self.assertRaises(ValueError):validate_inventory(folder)
            (folder/'1.elf').unlink();(folder/'1.elf').symlink_to('/usr/bin/true')
            with self.assertRaises(ValueError):validate_inventory(folder)
            base['entries']=[];base['executed']=True;(folder/'inventory.json').write_text(json.dumps(base))
            with self.assertRaises(ValueError):validate_inventory(folder)

    def test_compiler_storage_budget_blocks_before_execution(self):
        import tempfile
        from syncscan.qnx_toolchain import Toolchain
        with tempfile.TemporaryDirectory() as directory:
            t=Toolchain.__new__(Toolchain);t.root=Path(directory)
            t.spec={'resource_limits':{'managed_storage_bytes':8,'minimum_host_free_bytes':0}}
            (t.root/'owned-source').write_bytes(b'12345678')
            self.assertEqual(t.storage_budget(),8)
            (t.root/'extra').write_bytes(b'!')
            with self.assertRaisesRegex(ValueError,'managed-storage'):t.storage_budget()

    def test_compiler_availability_requires_matching_local_build_identity(self):
        import tempfile,hashlib
        from syncscan.qnx_toolchain import compiled_status,recipe
        with tempfile.TemporaryDirectory() as directory:
            root=Path(directory);self.assertFalse(compiled_status(root)['available'])
            cc=root/'prefix/bin'/(recipe()['target']+'-gcc');cc.parent.mkdir(parents=True);cc.write_bytes(b'synthetic identity fixture, never executed')
            saved={'target':recipe()['target'],'compiler_sha256':hashlib.sha256(cc.read_bytes()).hexdigest()}
            (root/'compiler-build.json').write_text(json.dumps(saved))
            self.assertTrue(compiled_status(root)['available']);self.assertFalse(compiled_status(root)['QNX_executed'])
            cc.write_bytes(b'changed');self.assertFalse(compiled_status(root)['available'])
            cc.unlink();cc.symlink_to('/usr/bin/true');self.assertFalse(compiled_status(root)['available'])

    def test_runtime_namespace_does_not_invent_missing_or_ambiguous_libraries(self):
        objects={'/apps/main':{'needed':['libA.so','libc.so.3'],'abi':{'interpreter':'/usr/lib/ldqnx.so.2'}},
                 '/apps/libA.so':{'needed':[]},'/apps/other/libA.so':{'needed':[]}}
        report=dependency_graph(objects)
        self.assertEqual(report['absent_from_inspected_namespace'],['libc.so.3'])
        self.assertEqual(report['ambiguous_namespace_names'],['libA.so'])
        self.assertEqual(len(report['objects']['/apps/main'][0]['namespace_candidates']),2)
        self.assertFalse(report['executed']);self.assertFalse(report['dependency_resolution_qualified'])
    def test_runtime_namespace_rejects_imported_paths(self):
        for objects in ({}, {'/apps/x':{'needed':['../../lib.so']}}, {'/apps/../x':{'needed':[]}}, {'/apps/x':{'soname':'/lib.so'}}):
            with self.assertRaises(ValueError):dependency_graph(objects)
    def test_apim_literal_normalizer_never_executes_source(self):
        source={'id':'consp-apim','revision':'synthetic-parser-test','license':'GPL-3.0-only','attribution':'Synthetic parser fixture'}
        field={'name':'Extended Play','byte':1,'bit':0,'size':1,'items':2,'type':'mask','0':'On','1':'Off'}
        raw=('raise RuntimeError("must never execute")\nclass Fields:\n de00 = ['+repr(field)+']\n').encode()
        rows=normalize_apim_decoder(raw,source,selected_fields=['Extended Play'])
        self.assertEqual(rows[0]['fields'][0]['mask'],'008000000000')
        self.assertEqual(rows[0]['fields'][0]['values'][1]['value'],'008000000000')
        self.assertFalse(rows[0]['recovery']['qualified']);self.assertFalse(rows[0]['validation']['hardware_qualified'])
        for name in ('Rear Camera','Warning Chimes','Immobilizer','Remote Start (Feature)'):
            with self.assertRaises(ValueError):normalize_apim_decoder(raw,source,selected_fields=[name])
        with self.assertRaises(ValueError):normalize_apim_decoder(raw,{**source,'license':'unknown'},selected_fields=['Extended Play'])
        injected=raw.replace(repr(field).encode(),b"{'name':'Extended Play','byte':evil()}")
        with self.assertRaises(ValueError):normalize_apim_decoder(injected,source,selected_fields=['Extended Play'])
    def test_real_research_masks_preserve_unrelated_bits_but_cannot_dispatch(self):
        kb=KnowledgeBase();policy=SharedKnowledgePolicy();rows=[d for d in kb.rows if d['kind']=='configuration']
        self.assertEqual(len(rows),19)
        for row in rows:
            field=row['fields'][0];mask=int(field['mask'],16)
            self.assertEqual(mask&255,0) # checksum never becomes a feature field
            for option in field['values']:
                original=0xA5F00F5A9900;value=int(option['value'],16)
                changed=policy.masked(original,mask,value,48)
                self.assertEqual(changed&~mask,original&~mask);self.assertEqual(changed&mask,value)
            self.assertFalse(kb.deployment_eligible(row,{}))
            self.assertFalse(policy.operation_allowed(row['security']['operation'],1))
            with self.assertRaises(ValueError):kb.plan_combination(row,{}, {}, simulated=False)
            with self.assertRaises(ValueError):kb.plan_combination(row,{}, {}, simulated=True)

if __name__=='__main__':unittest.main()
