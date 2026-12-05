import hashlib,io,json,sys,tarfile,tempfile,unittest
from pathlib import Path
from unittest.mock import patch
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'tools'))
from syncscan.engineering_source import verified_source

class EngineeringSourceTests(unittest.TestCase):
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory();self.addCleanup(self.temp.cleanup)
        self.root=Path(self.temp.name).resolve()/'source';self.root.mkdir()
        self.commit='a'*40;self.archive='b'*64
        (self.root/'source.c').write_bytes(b'owned reviewed fixture\n')
        self.files={'source.c':hashlib.sha256((self.root/'source.c').read_bytes()).hexdigest()}
        self.tree=hashlib.sha256(json.dumps(self.files,sort_keys=True,separators=(',',':')).encode()).hexdigest()
        self.receipt={'commit':self.commit,'archive_sha256':self.archive,'files':self.files}
        (self.root/'provenance.json').write_text(json.dumps(self.receipt))
    def verify(self,**extra):
        args=dict(repository='owned/test',commit=self.commit,archive_sha256=self.archive,tree_sha256=self.tree,select=lambda p:True);args.update(extra)
        return verified_source(self.root,**args)
    def test_source_and_receipt_tampering_cannot_authorize_changed_code(self):
        self.assertEqual(self.verify(),self.root)
        (self.root/'source.c').write_bytes(b'changed unreviewed fixture\n')
        self.receipt['files']['source.c']=hashlib.sha256((self.root/'source.c').read_bytes()).hexdigest()
        (self.root/'provenance.json').write_text(json.dumps(self.receipt))
        with self.assertRaisesRegex(ValueError,'Unreviewed'):self.verify()
    def test_extra_and_symlinked_inputs_fail_closed(self):
        other=self.root/'extra.h';other.write_text('not admitted')
        with self.assertRaisesRegex(ValueError,'Unexpected'):self.verify()
        other.unlink();outside=Path(self.temp.name)/'outside.c';outside.write_bytes((self.root/'source.c').read_bytes())
        (self.root/'source.c').unlink();(self.root/'source.c').symlink_to(outside)
        with self.assertRaisesRegex(ValueError,'changed'):self.verify()
    def test_pinned_but_unsafe_archive_does_not_escape(self):
        target=Path(self.temp.name)/'new';blob=io.BytesIO()
        with tarfile.open(fileobj=blob,mode='w:gz') as archive:
            row=tarfile.TarInfo('repo/src/../../escape');row.size=1;archive.addfile(row,io.BytesIO(b'x'))
        data=blob.getvalue()
        with patch('syncscan.engineering_source.urllib.request.urlopen',return_value=io.BytesIO(data)):
            with self.assertRaisesRegex(ValueError,'Unsafe'):
                verified_source(target,repository='owned/test',commit=self.commit,archive_sha256=hashlib.sha256(data).hexdigest(),tree_sha256=self.tree,select=lambda p:True)
        self.assertFalse(target.exists());self.assertFalse((Path(self.temp.name)/'escape').exists())
