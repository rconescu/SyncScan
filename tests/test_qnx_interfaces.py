"""Independent C99 declarations must agree with a real host C library's APIs.

This does not qualify any QNX structs, runtime initialization or calling ABI.
"""
from pathlib import Path
import subprocess
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]

class InterfaceTests(unittest.TestCase):
    def test_standard_declarations_match_host_and_are_not_a_deployable_sdk(self):
        folder = ROOT / 'platforms/qnx/analysis-include'
        source = '\n'.join('#include <'+h+'>' for h in ('stdio.h', 'stdlib.h', 'string.h'))
        source += '\n' + '\n'.join('#undef '+n for n in ('snprintf','vsnprintf','memcpy','memset','memcmp','strlen','strcmp','strncmp','strcpy'))
        source += '\n#define SYNCSCAN_INERT_LINK_ANALYSIS 1\n'
        source += '\n'.join('#include "'+str(folder/h)+'"' for h in ('stdio.h','stdlib.h','string.h'))
        source += '\nint main(void) { char b[8]; return snprintf(b,sizeof b,"%s","ok") != 2; }\n'
        with tempfile.TemporaryDirectory() as temporary:
            p = Path(temporary); (p/'check.c').write_text(source)
            r = subprocess.run(['cc','-std=c99','-Wall','-Wextra','-Werror',p/'check.c','-o',p/'check'],capture_output=True,text=True,timeout=20)
            self.assertEqual(r.returncode,0,r.stderr)
            self.assertEqual(subprocess.run([p/'check'],timeout=10).returncode,0)
            (p/'denied.c').write_text('#include "'+str(folder/'stdio.h')+'"\n')
            r = subprocess.run(['cc','-std=c99','-fsyntax-only',p/'denied.c'],capture_output=True,text=True,timeout=20)
            self.assertNotEqual(r.returncode,0)
            self.assertIn('not a deployable target sysroot',r.stderr)

    def test_no_active_registration_or_vendor_request_control(self):
        view = (ROOT/'manager/Sources/ManagerShared/CommunityRuntimeView.swift').read_text()
        for obsolete in ('QNXAccessRequest','account/login','Copy Access Request','Suggested access request','getqnx'):
            self.assertNotIn(obsolete,view)
        self.assertIn('Genuine QNX execution is not yet available',view)
        self.assertFalse((ROOT/'manager/Sources/ManagerShared/QNXAccessView.swift').exists())

if __name__ == '__main__': unittest.main()
