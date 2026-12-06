#!/usr/bin/env python3
"""Free-source standard-stream runtime investigation. No SDK/host installation.
Uses the existing compiler, pinned GNU library source, and verified public newlib.
Target archives are private; process/syscall adaptation must be qualified before
any claim of stream or original QtQml execution.
"""
import json,sys,shutil,tarfile,hashlib
from pathlib import Path
from syncscan.package import ROOT
from syncscan.qnx_toolchain import Toolchain,recipe
from syncscan.integrity import atomic_json
from syncscan.packages import digest_file

def build_newlib():
 t=Toolchain();record=json.loads((ROOT/'data/native-cxx-runtime.json').read_text());spec=record['sources'][0];src=t.acquire(spec);target='arm-none-eabi';folder=t.root/'build/free-newlib-pic';folder.mkdir(exist_ok=True);prefix=t.root/'prefix/bin';native=t.target
 flags='-O2 -march=armv7-a -mfpu=neon -mfloat-abi=softfp -marm -U__QNXNTO__ -ffreestanding -fPIC -fno-stack-protector -ffunction-sections -fdata-sections'
 values={'CC_FOR_TARGET':str(prefix/(native+'-gcc')),'CXX_FOR_TARGET':str(prefix/(native+'-g++')),'CFLAGS_FOR_TARGET':flags,'CXXFLAGS_FOR_TARGET':flags+' -fno-exceptions','AR_FOR_TARGET':str(prefix/(native+'-ar')),'RANLIB_FOR_TARGET':str(prefix/(native+'-ranlib')),'NM_FOR_TARGET':str(prefix/(native+'-nm')),'AS_FOR_TARGET':str(prefix/(native+'-as')),'LD_FOR_TARGET':str(prefix/(native+'-ld'))}
 t.env.update(values)
 configure=[src/'configure','--target='+target,'--build=aarch64-apple-darwin','--host=aarch64-apple-darwin','--prefix='+str(t.root/'build/free-runtime-prefix'),'--disable-multilib','--disable-libgloss','--disable-newlib-supplied-syscalls','--disable-nls']
 t.command(configure,folder,'free-newlib-configure',seconds=120)
 t.command(['gmake','-j2','all-target-newlib'],folder,'free-newlib-build',seconds=300)
 paths=[folder/target/'newlib/libc.a',folder/target/'newlib/libm.a']
 if not all(p.is_file() for p in paths):raise ValueError('Expected target newlib archives absent')
 result={'kind':'free-source-ARM-newlib-target-archives','source_sha256':spec['sha256'],'compiler_target':native,'generic_library_configuration_target':target,'proprietary_QNX_headers':False,'host_installation':False,'target_execution':False,'QNX':False,'configuration':values,'archives':{str(p.relative_to(t.root)):digest_file(p) for p in paths},'license_file_sha256':digest_file(src/'COPYING.NEWLIB'),'build_recipe_sha256':digest_file(Path(__file__))};atomic_json(t.root/'free-newlib-build.json',result);return result
def build_stdcxx():
 t=Toolchain();spec=next(x for x in recipe()['sources'] if x['id']=='gcc-qnx-11.2.0');src=t.root/'sources'/spec['prefix']/'libstdc++-v3';folder=t.root/'build/free-stdcxx';folder.mkdir(exist_ok=True);prefix=t.root/'prefix/bin';native=t.target
 n=json.loads((t.root/'free-newlib-build.json').read_text())
 if any(digest_file(t.root/p)!=h for p,h in n['archives'].items()):raise ValueError('Actual free C library identity changed')
 newlib=t.root/'sources/newlib-4.4.0.20231231/newlib/libc/include';generated=t.root/'build/free-newlib-pic/arm-none-eabi/newlib/targ-include'
 unwind=folder/'gnu-public-unwind';unwind.mkdir(exist_ok=True)
 for source,name in [(src.parent/'libgcc/config/arm/unwind-arm.h','unwind.h'),(src.parent/'gcc/ginclude/unwind-arm-common.h','unwind-arm-common.h')]:shutil.copyfile(source,unwind/name)
 flags='-O2 -march=armv7-a -mfpu=neon -mfloat-abi=softfp -marm -U__QNXNTO__ -ffreestanding -fPIC -fno-stack-protector -ffunction-sections -fdata-sections -I'+str(generated)+' -I'+str(newlib)+' -I'+str(unwind)
 values={'CC':str(prefix/(native+'-gcc')),'CXX':str(prefix/(native+'-g++')),'AR':str(prefix/(native+'-ar')),'RANLIB':str(prefix/(native+'-ranlib')),'NM':str(prefix/(native+'-nm')),'AS':str(prefix/(native+'-as')),'LD':str(prefix/(native+'-ld')),'CFLAGS':flags,'CXXFLAGS':flags+' -fno-exceptions -fno-unwind-tables -fno-asynchronous-unwind-tables'}
 t.env.update(values)
 configure=[src/'configure','--host=arm-none-eabi','--build=aarch64-apple-darwin','--prefix='+str(t.root/'build/free-runtime-prefix'),'--disable-shared','--disable-multilib','--disable-libstdcxx-threads','--disable-libstdcxx-pch','--disable-nls','--disable-libstdcxx-verbose','--disable-libstdcxx-filesystem-ts','--with-newlib']
 t.command(configure,folder,'free-stdcxx-configure',seconds=120)
 # Community QNX source assumes its proprietary math-header overloads.
 # Our private newlib configuration must let GNU provide those real overloads.
 configuration=folder/'config.h';original=configuration.read_text();marker='#define __CORRECT_ISO_CPP_MATH_H_PROTO\n'
 if original.count(marker)!=1:raise ValueError('Expected reviewed QNX math configuration absent')
 configuration.write_text(original.replace(marker,'/* Private newlib: GNU supplies C++ math overloads. */\n'))
 configuration_adjustment={'original_sha256':hashlib.sha256(original.encode()).hexdigest(),'configured_sha256':digest_file(configuration),'removed_QNX_math_overload_assumption':True}
 # Compiler defaults to POSIX; this private library intentionally uses GNU's
 # actual single-context implementation, without changing compiler identity.
 generated_thread=folder/'include/arm-none-eabi/bits/gthr-default.h'
 if generated_thread.exists():generated_thread.unlink()
 t.command(['gmake','thread_header=gthr-single.h','all'],folder/'include','free-stdcxx-single-headers',seconds=45)
 t.command(['gmake','-j2','all'],folder,'free-stdcxx-build',seconds=300)
 paths=[folder/'src/.libs/libstdc++.a',folder/'libsupc++/.libs/libsupc++.a']
 if not all(p.is_file() for p in paths):raise ValueError('Actual GNU C++ archives absent')
 result={'kind':'free-source-GNU-ARM-standard-library-archives','GCC_archive_sha256':spec['sha256'],'newlib_archives':n['archives'],'compiler_target':native,'generic_library_configuration_target':'arm-none-eabi','configuration':values,'archives':{str(p.relative_to(t.root)):digest_file(p) for p in paths},'host_installation':False,'target_execution':False,'QNX':False,'exceptions':False,'threads':False,'thread_header':'unchanged GNU gthr-single.h (explicit make override)','configuration_adjustment':configuration_adjustment,'build_recipe_sha256':digest_file(Path(__file__))};atomic_json(t.root/'free-stdcxx-build.json',result);return result
if __name__=='__main__':print(json.dumps(build_stdcxx() if '--stdcxx' in sys.argv else build_newlib(),indent=2))

def build_streams(ex,time_support=False,numeric_support=False,math_support=False,console_support=False):
 """Link actual free stream code into its own bounded DSO; no SDK imports."""
 root=ex.prefix.parent;report=json.loads((root/'free-stdcxx-build.json').read_text());n=json.loads((root/'free-newlib-build.json').read_text())
 for row in [report,n]:
  if any(digest_file(root/p)!=h for p,h in row['archives'].items()):raise ValueError('Free runtime archive changed')
 src=root/'sources'/next(x for x in recipe()['sources'] if x['id']=='gcc-qnx-11.2.0')['prefix']/'libstdc++-v3';build=root/'build/free-stdcxx';newlib=root/'sources/newlib-4.4.0.20231231/newlib/libc/include';gen=root/'build/free-newlib-pic/arm-none-eabi/newlib/targ-include'
 paths=[src,build,newlib,gen,root/'build/free-newlib-pic',root/'sources/compiler-rt-streams-19.1.7']
 ex.t.profile.write_text(ex.t.profile.read_text().replace('(allow file-read* ','(allow file-read* '+' '.join('(subpath '+json.dumps(str(p))+')' for p in paths)+' ',1))
 flags=[str(ex.prefix/'bin'/(ex.t.target+'-gcc')),'-nostdinc','-isystem',str(ex.prefix/'lib/gcc'/ex.t.target/'11.2.0/include'),'-isystem',str(ex.prefix/'lib/gcc'/ex.t.target/'11.2.0/include-fixed'),'-I',str(gen),'-I',str(newlib),'-march=armv7-a','-mfpu=neon','-mfloat-abi=softfp','-marm','-O2','-U__QNXNTO__','-fPIC','-ffreestanding','-fno-stack-protector','-ffunction-sections','-fdata-sections','-nostdlib']
 objects=[]
 if time_support:flags.append('-DSS_FREE_TIME_API')
 if numeric_support:flags.append('-DSS_FREE_NUMERIC_API')
 if math_support:flags.append('-DSS_FREE_MATH_API')
 for name in ['gnu_stream_entry.c','gnu_stream_syscalls.c','gnu_stream_numbers.c',*(['gnu_stream_time.c'] if time_support else []),*(['gnu_stream_console.c'] if console_support else [])]:
  source=ex.folder/name;shutil.copyfile(ROOT/'emulation/compat'/name,source);obj=source.with_suffix('.o');ex.t.command([*flags,'-std=c99','-c',source,'-o',obj],ex.folder,'streams-compile-'+name,seconds=30);objects.append(obj)
 llvm=root/'sources/compiler-rt-streams-19.1.7';review=json.loads((ROOT/'data/native-cxx-runtime.json').read_text())['compiler_rt'];local=ex.folder/'free-conversion-source';local.mkdir(exist_ok=True)
 for name,row in review['files'].items():
  path=llvm/name
  if path.is_symlink() or path.stat().st_size!=row['bytes'] or digest_file(path)!=row['sha256']:raise ValueError('Reviewed compiler-rt conversion source changed')
  shutil.copyfile(path,local/name)
 for name in ['fixdfdi.c','floatdidf.c','fixunsdfdi.c']:
  obj=local/(name+'.o');ex.t.command([*flags,'-I',local,'-std=c99','-c',local/name,'-o',obj],ex.folder,'streams-LLVM-conversion-'+name,seconds=30);objects.append(obj)
 cppflags=flags.copy();cppflags[0]=str(ex.prefix/'bin'/(ex.t.target+'-g++'));cppflags[1:1]=['-nostdinc++','-I',str(build/'include/arm-none-eabi'),'-I',str(build/'include'),'-I',str(src/'libsupc++')];cppflags+=['-fno-exceptions','-fno-unwind-tables','-fno-asynchronous-unwind-tables']
 source=ex.folder/'gnu_stream_probe.cpp';shutil.copyfile(ROOT/'emulation/compat/gnu_stream_probe.cpp',source);obj=source.with_suffix('.o');ex.t.command([*cppflags,'-std=c++11','-c',source,'-o',obj],ex.folder,'streams-compile-real-probe',seconds=30);objects.append(obj)
 # These import-only symbols never execute from this metadata library. Only the
 # separately implemented root providers may satisfy them at guest relocation.
 imports=['ss_stream_heap_allocate','ss_stream_heap_resize','ss_stream_heap_release','ss_stream_console_write','ss_stream_abnormal_exit','__aeabi_atexit','__cxa_atexit','__cxa_finalize','__cxa_guard_acquire','__cxa_guard_release','__cxa_guard_abort','__cxa_pure_virtual','__aeabi_uidiv','__aeabi_idiv','__aeabi_uidivmod','__aeabi_uldivmod','__aeabi_ldivmod','__udivdi3','__divdi3','__umoddi3','__moddi3','__divsi3','__udivsi3','__umodsi3','__modsi3']
 view=ex.folder/'stream-import-view.S';view.write_text('.syntax unified\n.text\n'+''.join('.global '+s+'\n.type '+s+',%function\n'+s+':\nbx lr\n' for s in imports));lib=ex.folder/'stream-import-view.so.1';ex.t.command([*flags,'-shared','-Wl,-soname,libsyncscan-stream-api.so.1',view,'-o',lib],ex.folder,'streams-own-import-view',seconds=30)
 exports=ex.folder/'streams-exports.map';extra_exports=' ss_free_timezone_initialize; ss_free_timezone_offset; ss_free_timezone_daylight; ss_free_timezone_name; ss_free_calendar_convert; ss_free_calendar_mktime;' if time_support else '';extra_exports+=(' ss_free_strtod;' if numeric_support else '');extra_exports+=(' ss_free_floor; ss_free_fmod; ss_free_fabs; ss_free_sinf; ss_free_cosf;' if math_support else '');extra_exports+=(' ss_free_console_format;' if console_support else '');exports.write_text('{global: _ZNSt8ios_base4InitC1Ev; _ZNSt8ios_base4InitD1Ev; _ZNSt6_WinitC1Ev; _ZNSt6_WinitD1Ev; ss_stream_probe;'+extra_exports+' local: *;};\n')
 out=ex.folder/'libsyncscan-cxx-streams.so.1';archives=[root/'build/free-stdcxx/src/.libs/libstdc++.a',root/'build/free-stdcxx/libsupc++/.libs/libsupc++.a',root/'build/free-newlib-pic/arm-none-eabi/newlib/libc.a',root/'build/free-newlib-pic/arm-none-eabi/newlib/libm.a']
 ex.t.command([*cppflags,'-shared','-Wl,-soname,libsyncscan-cxx-streams.so.1','-Wl,--version-script='+str(exports),'-Wl,--gc-sections','-Wl,--no-undefined',*objects,'-Wl,--start-group',*archives,'-Wl,--end-group',lib,'-o',out],ex.folder,'streams-link-real-runtime',seconds=45)
 ex.owned[out]=digest_file(out);ex.stream_provenance={'compiler_rt':review,'GNU':report,'newlib':n,'source_sha256':{str(p.relative_to(ROOT)):digest_file(p) for p in [ROOT/'emulation/compat'/x for x in ['gnu_stream_entry.c','gnu_stream_syscalls.c','gnu_stream_numbers.c','gnu_stream_probe.cpp',*(['gnu_stream_time.c'] if time_support else []),*(['gnu_stream_console.c'] if console_support else [])]]} ,'DSO_sha256':digest_file(out),'QNX':False,'full_libcpp_ABI':False,'timezone_support':time_support,'numeric_conversion_support':numeric_support,'scalar_math_support':math_support,'bounded_console_support':console_support,'single_context_only':True,'stdin':'explicit null stream','stdout_stderr':'actual bounded guest serial console'};return out
