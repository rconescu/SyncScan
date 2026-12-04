#!/usr/bin/env python3
"""Strict host compiler checks for the actual native frontend; not a QNX build."""
import argparse,json,shutil,subprocess
from pathlib import Path
from syncscan.native_ui import sdl_source
from syncscan.package import ROOT
from syncscan.packages import digest_file
from syncscan.integrity import atomic_json
p=argparse.ArgumentParser(description=__doc__);p.add_argument('--home',type=Path,default=ROOT/'var/native-source-qa');a=p.parse_args()
source,spec=sdl_source(a.home)
compiler=shutil.which('cc')
if not compiler:raise SystemExit('Host C compiler unavailable')
files=['apps/syncscan/native/main.c','platforms/native/journal.c']
flags=['-std=c99','-D_POSIX_C_SOURCE=200809L','-Wall','-Wextra','-Werror','-fsyntax-only']
for name in files:
    subprocess.run([compiler,*flags,'-I'+str(ROOT/'core/include'),'-I'+str(ROOT/'platforms/native'),'-I'+str(ROOT/'platforms/simulation'),'-I'+str(source/'include'),str(ROOT/name)],check=True,timeout=30)
report={'kind':'strict-native-source-qualification','result':'passed','compiler':subprocess.check_output([compiler,'--version'],text=True).splitlines()[0],
        'source_sha256':{f:digest_file(ROOT/f) for f in files},'SDL_source_sha256':spec['sha256'],'syntax_only':True,'QNX_compiled':False,'hardware_qualified':False}
atomic_json(ROOT/'var/qa/native-source-qualification.json',report);print(json.dumps(report,indent=2))
