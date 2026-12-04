# Active reference: SYNC 3.4.23188

## Stripped updater tables and actual native link

The updater's IFS-stripped libc retains PT_DYNAMIC/SysV symbol tables but lacks
ordinary .dynsym section descriptions. The former analyzer reported no exports;
GNU BFD could not resolve write/_exit from that file either. Bounded program-header
inspection now observes1920 symbols/1912 exported names and explicitly excludes
an obsolete stack marker as a callable address. PT_NOTE data is not incorrectly
subjected to PT_LOAD memory-size rules. Unsupported float-flag combinations remain
quarantined rather than silently accepted.

A private linker-only section view describes the actual retained symbols and
normalizes their section references; it supplies no fake functions and preserves
original loadable bytes. The original firmware remains unchanged. The result is
an actual2572-byte ARM/QNX ET_EXEC with ldqnx.so.2/libc.so.3 and a failing unknown-
symbol negative control. It uses a nonstandard entry and **does not establish
normal CRT initialization, execution or deployability**. The probe and linker view
are excluded from radio packages. See [link receipt](qnx-link-qualification.json)
and [updater analysis](updater-runtime-analysis.json). Runtime/compiler/header/
CRT/graphics and off-device rights remain distinct requirements.


Ford NU5T-14G381-AD, 912,091,858 bytes, published MD5
4562682493218bfa1f1826665b9bd6f9, SHA256
e80fdbd52eb199be57e2a8155d5244c23831852f32e650dd288d291806d753de.
Downloaded from the public Ford IVSU distribution link identified by the
[CyanLabs package record](https://cyanlabs.net/fhub/sync3/sw-db/?ivsu=NU5T-14G381-AD).
Archive members and embedded application payload hashes verified. Vendor CMS
signature/issuer trust is not established by our static parser; no factory code
was executed or redistributed.

The bounded QNX6 image analyzer parsed 578 ARM32 little-endian ELF objects,
237 loader declarations for `/usr/lib/ldqnx.so.2`, and183 dependency names.
QNX Screen/EGL, Qt4/Qt5, audio, Bluetooth, USB and CANShadow-related paths/symbols
are observed candidates, not qualified callable APIs. Boot metadata strings
identify an OMAP5432/Cortex-A15 and QNX6.5.0 family reference; they do not identify
the Owner's physical APIM, complete boot dependencies or licensed executable
runtime. The radio's hardware, full ABI and services remain discovery-gated.

The architectural reassessment additionally inspected eight embedded IFS images
using the MIT `qnx-ifs` 0.2.0 parser, rather than treating the outer filesystem as
a complete runtime inventory. All eight image checksums pass. They contain 230
ELF objects: 229 pass the existing ELF structural parser; one navigation library
is retained with an explicit string-table inspection failure. The 807 accepted
outer/nested objects leave 26 dependency names absent from those inspected
namespaces (previously54), with22 ambiguous names. This is not dynamic loader
resolution: mount order, symbol versions, IPC and hardware remain unqualified.

The 57,346,584-byte `fordhmi.ifs` contains82 ELF objects, including Qt5 Core/Gui/
Qml/Quick libraries and QNX/offscreen platform plugins. The QNX plugin depends
on Screen, PPS, EGL/GLES and the legacy C++ runtime. This confirms an existing
native graphics ecosystem worth reusing; it does not authorize copying Ford's
HMI bridge or establish that offscreen factory execution is possible.

The separate outer **updater** `QNX-IFS` has111 entries and58 ELF objects, with a
valid filesystem checksum. It includes a genuine QNX process manager/kernel,
libc and socket libraries. Earlier blanket claims that this acquired package
contains no QNX runtime components were too broad. These updater components are
not substituted into the normal radio namespace or represented as a complete
bootable radio. No SDK headers/CRT, compatible APIM board model, permitted
factory execution or successful guest boot has been demonstrated. The public
[aggregate](nested-runtime-analysis.json) retains identities/checksums/counts;
full paths/objects stay in private managed inspection storage. No firmware code
was executed, no host path tree was reconstructed and no library was installed.

Only this active application release is retained locally. Historical 20282/21020
comparison findings below and their JSON reports/hashes are preserved; old binaries
and extracted resources were retired after this replacement passed analysis.
The following comparison is historical, not a current multi-release software cache.

Catalog-only NA companion candidates for23188: Gracenote
[4U5T-14G423-CC](https://cyanlabs.net/fhub/sync3/sw-db/?ivsu=4U5T-14G423-CC),
564.23MB compressed, MD5 1cb292178cc6a43e5c122649daf50cee; system voice
[5U5T-14G391-CS](https://cyanlabs.net/fhub/sync3/sw-db/?ivsu=5U5T-14G391-CS),
385.50MB compressed, MD5 8c49db996f5354ef672995c1599a6593. Neither was downloaded.
The About-screen Gracenote display version and map version alone do not prove
exact installed package identifiers or installed sizes; await the Interrogator
inventory. Navigation packages are deliberately excluded from acquisition.

---

# Static SYNC reference compatibility

The production platform interfaces are guided by observations from the two
Owner-authorized, inert application packages. No Ford executable, dynamic
loader, shared library or startup component was executed. No archive was
downloaded or extracted again for this comparison. Static names do not establish
a callable, safe or supported interface.

`tools/syncscan/compatibility_analysis.py` consumes the existing inspection
reports and retained flat ELF objects. It verifies content hashes and namespace
association, then independently parses ELF32/64 section tables, dynamic symbols,
binding/visibility, and bounded ARM file attributes. It reuses identical ELF
content within a comparison. Unknown attribute encodings remain unparsed;
missing attributes do not become guessed ABI facts. It invokes no subprocess,
loader, mount helper, archive hook or proprietary program.

## Actual observations

[The machine-readable aggregate](binary-compatibility.json) preserves exact
package/image/report hashes and analyzer source identity. The private detailed
matrix is `var/qa/binary-compatibility-private.json`; it contains symbol names and
per-path changes and must remain outside Git. The public aggregate contains no
symbol table, proprietary file content, private vehicle data or host path.

| Observation | 3.4.20282 | 3.4.21020 |
| --- | --- | --- |
| Exact application part | 5U5T-14G381-EK | 5U5T-14G381-ER |
| ELF objects analyzed | 578 | 570 |
| Dynamic-symbol entries observed | 236,400 | 233,889 |
| Explicit ARM CPU name | 7-A in all objects | 7-A in all objects |
| CPU architecture/profile attributes | 10 / 65 in all objects | 10 / 65 in all objects |
| Explicit VFP argument attribute | Absent | Absent |
| Unusable section-index markers excluded | 446 | 493 |

Across **569 common ELF paths**, 399 are byte-identical; all 569 have the same
observed ABI-header tuples, and 513 retain the same observed imported/exported
name sets. All569 retain the same dependency lists. There are 51 common paths
with removed exported names and 7 with added exported names; 9 ELF paths disappear
and 1 appears. These are static set comparisons, not claims of binary or behavioral
compatibility. Symbol versions, calling signatures, threading rules, privileges,
service availability and startup assumptions remain unqualified.

Some stripped objects retain a linker marker such as `_stack` with an obsolete
section index. The parser never follows that index and excludes the marker from
callable-export candidates. It records the count and an explicit limitation.
This does not relax bounds on section tables, strings, symbol entry size or
memory/file ranges.

## Implications for platform adapters

| Family | Reference observations | Production boundary |
| --- | --- | --- |
| Graphics/rendering | Screen/EGL/GLES/Qt-related names in both releases; 95/86 lexical candidate binaries | Keep renderer behind a capability adapter. A matching library name does not qualify display ownership or graphics ABI. |
| Input | Screen/input/touch-related names in both; 36/36 candidates | Bounded own-window input is a plausible adapter. Calibration-file names are metadata, not verified touchscreen behavior. |
| Notifications | 78/75 lexical candidate binaries | Factory popup/QML names do not establish the documented homebrew notification helpers. `instutility`/`utserviceutility` remain absent from these APPS namespaces. |
| Audio | 57/57 candidates | No amplifier, equalizer, chime routing or safe gain control is qualified. |
| Bluetooth | 26/26 candidates | Phone/audio libraries do not prove Classic SPP availability for the original OBDLink MX. |
| USB | 41/41 candidates | Factory USB components do not prove FMods execution, installation rights or safe physical media behavior. |
| Vehicle communication | 40/41 candidates | CAN-related names never grant transmission authority or provide trustworthy gear/speed definitions. |
| CIP/VIP |No match to the narrow lexical rule in either image | Interface remains unknown; absence of this name match is not proof that the subsystem does not exist. |
| Startup/registration |Factory launch executables and AppLink configuration names are inventoried | Do not replace launchers or treat AppLink configuration as permission to register an unrestricted native application. |
| Storage | 60/60 candidates; exact image/source hashes retained | Mounted paths, write permissions, storage reserves and recovery behavior require separate qualification. |
| Factory networking |Network-related static names remain present | SyncScan's offline policy must not disable factory internet, telephone, CarPlay or Android Auto components. |

Only allowlisted relevant configuration path/size metadata is collected: factory
launch executables, AppLink registration/capability filenames, acoustic
configuration and touch-calibration filenames. No configuration contents,
certificates, pairing data, credentials or user databases are copied. The names
are packaging clues, not a supported application-registration contract.

The [QNX 6.5 SP1 loader documentation](https://www.qnx.com/developers/docs/6.5.0SP1.update/com.qnx.doc.neutrino_utilities/l/ldd.html)
explains that `ldqnx.so.2` commonly links to `/proc/boot/libc.so`. Therefore a
loader or symbol missing from the application image may be provided by boot IFS
or another package; it is not proven absent from a complete radio. No host `ldd`
is run on these untrusted binaries.

The official [Screen overview](https://get.qnx.com/developers/docs/6.5.0SP1.update/com.qnx.doc.screen/topic/manual/cscreen_about.html)
and [event API](https://get.qnx.com/developers/docs/6.5.0SP1.update/com.qnx.doc.screen/topic/screen_get_event.html)
support investigating a bounded Screen renderer/input adapter after entitlement.
Receiving events supports finite timeouts; injecting events requires separate
privilege and is not an integration shortcut. These documents do not establish
Ford window-manager behavior, reverse-camera priority or physical qualification.

## Reproduction and tests

The engineering API is `compare_references([first_analysis_json,
second_analysis_json], private_output, public_output,
inspection_root=managed_inspection_root)`. CLI entry point:
`python -m syncscan.compatibility_analysis` with the corresponding options.
The Owner workflow remains Manager; no manual extraction or shell use is needed.
References must lie inside the managed inspection root. The detailed output has
a 64 MiB ceiling, files/sections/symbols/strings have independent bounds, and a
comparison deadline prevents an unbounded scan.

`tests/test_binary_compatibility.py` covers authored ELF32/64 in both byte orders,
strong/weak imports, hidden exports, ARM attribute bounds/conflicts, stripped
section-index limitations, malformed tables/strings, hash and path association,
symlink/path escape refusal, invalid report schemas, source binding and the
no-subprocess boundary. It uses no proprietary fixture. Nine scoped tests pass.
The parser follows the [ELF gABI symbol specification](https://gabi.xinuos.com/elf/05-symtab.html)
and Arm's [ELF ABI](https://github.com/ARM-software/abi-aa/blob/main/aaelf32/aaelf32.rst)
and [build-attribute addenda](https://github.com/ARM-software/abi-aa/blob/main/addenda32/addenda32.rst).
No implementation from these documents is copied.
