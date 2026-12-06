#!/usr/bin/env python3
"""Strict host compiler checks for the actual native frontend; not a QNX build."""
import argparse,json,os,shutil,subprocess,sys
from pathlib import Path
from syncscan.native_ui import sdl_source
from syncscan.package import ROOT
from syncscan.packages import digest_file
from syncscan.integrity import atomic_json

def qualify(home):
    source,spec=sdl_source(home)
    compiler=shutil.which('cc')
    if not compiler:raise ValueError('Host C compiler unavailable')
    files=['apps/syncscan/native/main.c','platforms/native/journal.c']
    flags=['-std=c99','-D_POSIX_C_SOURCE=200809L','-Wall','-Wextra','-Werror','-fsyntax-only']
    for name in files:
        result=subprocess.run([compiler,*flags,'-I'+str(ROOT/'core/include'),'-I'+str(ROOT/'platforms/native'),'-I'+str(ROOT/'platforms/simulation'),'-I'+str(source/'include'),str(ROOT/name)],stdout=subprocess.PIPE,stderr=subprocess.STDOUT,text=True,timeout=30)
        if result.returncode:raise ValueError('Strict native check rejected '+name+': '+result.stdout[-4000:])
    return {'kind':'strict-native-source-qualification','result':'passed','compiler':subprocess.check_output([compiler,'--version'],text=True).splitlines()[0],
        'source_sha256':{f:digest_file(ROOT/f) for f in files},'SDL_source_sha256':spec['sha256'],'syntax_only':True,'QNX_compiled':False,'hardware_qualified':False}

def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--home',type=Path,default=ROOT/'var/native-source-qa');a=p.parse_args()
    try:report=qualify(a.home)
    except Exception as error:
        message=(type(error).__name__+': '+str(error))[-4096:]
        report={'kind':'strict-native-source-qualification','result':'failed','error':message,'QNX_compiled':False,'hardware_qualified':False}
        # Keep the actual bounded cause visible through GitHub check annotations,
        # even when access to the authenticated full job log is unavailable.
        if os.environ.get('GITHUB_ACTIONS')=='true':
            escaped=message.replace('%','%25').replace('\r','%0D').replace('\n','%0A')
            print('::error title=Native source qualification::'+escaped)
    atomic_json(ROOT/'var/qa/native-source-qualification.json',report);print(json.dumps(report,indent=2));return 0 if report['result']=='passed' else 1
if __name__=='__main__':sys.exit(main())
