# Native laboratory acquisition and package inspection

Research refreshed 2026-12-03 for 0.6 development. This supplements
[DIGITAL-TWIN-RESEARCH.md](DIGITAL-TWIN-RESEARCH.md) with exact legacy acquisition
paths and observed access results. The initial research did not acquire proprietary
payloads or accept terms. Subsequently the Owner explicitly authorized the official
Download Only workflow; the final section records real package inspection under
that scope. No credential was extracted or factory binary executed. See separate
native-lab receipts for the Linux guest; Linux is not QNX or factory SYNC execution.

## Legacy QNX: actual acquisition gates

The [official legacy catalog](https://www.qnx.com/download/group.html?programid=64559)
marks SDP 6.5.x EOL on December 31, 2022 and 6.6.x EOL on February 29, 2024.
End of life does not mean public domain or an unrestricted download license.
The actual catalog paths are:

| Required asset | Official path and observed result |
| --- | --- |
| Full SDP 6.5.0 / SP1 | [Program 20905](https://www.qnx.com/download/group.html?programid=20905) redirects to myQNX login. No entitlement was demonstrated. |
| SDP 6.6 | [Program 26071](https://www.qnx.com/download/group.html?programid=26071) redirects to myQNX login. |
| Specific Linux 6.6 installer | [Program 26114](https://www.qnx.com/download/feature.html?programid=26114) publicly lists commercial `qnx-sdp-6.6-201402230339.bin`, 902,707,694 bytes, MD5 `4f67f1c44fecd7d6049b07cf3755e052`. Listing/direct-download link is not a license; payload was not requested. |
| SABRE Lite 6.6 BSP | [Board page](https://community.qnx.com/sf/wiki/do/viewPage/projects.bsp/wiki/FreescaleImx6QSabreLite) lists October 25, 2016 6.6 BSP and Apache II. Its actual BSP/user-guide/release-note links return TeamForge Permission Denied without authorization. |
| SABRE Lite 6.5.0 SP1 BSP | Same board page lists January 23, 2015 experimental BSP under QDL and Apache II. Actual project-download/release-note links return Permission Denied. |
| Genuine x86 6.5 SP1 runtime | [Release notes](https://www.qnx.com/developers/docs/6.5.0SP1/momentics/release_notes/rel_6.5.0_SP1.html) identify `target/650SP1-VM.tar` on the installation DVD/download center and `650SP1-VM.vmx`. No image was acquired. This is an x86 laboratory route, not ARM APIM execution. |

The board catalog distinguishes source components from binary USB/Wi-Fi/touch
components and directs 6.5 SP1 graphics requests to Sales. Therefore a nominal
Apache BSP listing cannot be treated as permission for all required driver and
runtime binaries. A generic i.MX6Q BSP also does not reproduce Ford-specific
peripherals or start a Ford factory interface.

The [official registered-products guide](https://www.qnx.com/developers/docs/qsc/com.qnx.doc.qsc.user_guide/topic/view_registered_products.html)
says 6.6-and-earlier registered products come from the website download center,
not the current QSC product installer. Missing registered products require the
license administrator. The historical
[6.6 licensing guide](https://support7.qnx.com/download/download/27069/LicenseGuide%20v2%2021.Mar25-15.pdf)
distinguishes development tools, runtime components and BSP licensing, with
commercial, partner and evaluation/noncommercial/academic developer agreements.
It is evidence of the licensing model, not an issued SyncScan license.

The exact unresolved prerequisite is an Owner-controlled myQNX account with a
valid deployed **legacy full ARM-capable SDP** license and authorized downloads,
plus applicable runtime/BSP/middleware rights for the proposed VM use. If no such
entitlement exists, QNX licensing/Sales must confirm whether a legacy license or
an evaluation covering this use can be issued. The
[6.6 installation notes](https://www.qnx.com/developers/articles/inst_5847_11.html)
provide `licensing@qnx.com` as the licensing contact. No message was sent. A future
Manager authorization screen should describe this specific request and open the
official account/provider flow; the Owner should not be asked to find random
mirrors or execute an installer. QNX may decline legacy access; availability and
price have not been established.

## Matching host/compiler/runtime, not a substitute SDK

[6.5 SP1 installation documentation](https://www.qnx.com/developers/docs/6.5.0SP1.update/com.qnx.doc.momentics_installation_guide/linux_hosts.html)
requires the existing 6.5.0 base, the SP1 package, checksum verification and tool
activation. Its supported Linux generations include Ubuntu 12.04. The
[special x86-only SDK note](https://www.qnx.com/developers/articles/inst_5191_4.html)
explicitly says that edition cannot be upgraded to support other targets; it is
unsuitable for an ARM build. The full SDK must be acquired.

The [6.6 Linux host note](https://www.qnx.com/developers/articles/inst_5847_11.html)
identifies x86 RHEL 6 / Ubuntu 12.04 and 32-bit compatibility libraries, with
roughly 3.1 GB recommended installation space. A current Ubuntu 24 guest is not
a documented legacy host. An isolated, network-restricted x86 Ubuntu 12.04 guest
under QEMU/TCG is a candidate legacy compiler host after entitlement; dependency
installation and activation must then be qualified inside that guest. Do not
apply historical instructions to disable host security or globally change the
Mac's license-file permissions.

On this Mac, read-only inspection found `qcc` and `qconfig` absent from PATH and
QEMU ARM/i386 10.1.2 available. Direct entries of `~/Downloads/Syn3Updater`,
`~/Downloads` and `/opt` contained no matching QNX installer or `14G381` application
archive. This is a bounded location check, not a claim to have searched every
private file or account. No matching licensed compiler/runtime receipt exists.

A current [QNX evaluation](https://www.qnx.com/products/evaluation/) explicitly
covers SDP 8.0 and requires a myQNX request, acceptance and deployment. It does
not establish legacy 6.5/6.6 entitlement. Genuine QNX 8 execution, if later
licensed, remains a separately identified portability laboratory. ARM ABI,
loader, floating-point calling convention and target library compatibility must
be measured independently before qualifying a SYNC binary.

## Ford non-navigation application package rights and paths

The [official Ford USB update instructions](https://wwwac.ownaem.ford.com/content/dam/own/ford/us/en-us/vsam/components/software-updates/software-updates/sync-cards/Update_Your_SYNC_Software_MAC_Instructions.pdf)
select updates through the Owner's VIN on Ford support. This supplies a concrete
vehicle-update acquisition workflow, not an authenticated public archive API or
a general SYNC runtime development license. Non-navigation selection removes map
requirements; it does not remove Ford software licensing or establish a complete
bootable QNX image. No VIN was submitted or harvested for this research.

The [published SYNC 3 EULA](https://www.ford.com/content/dam/brand_ford/en_us/brand/resources/general/pdf/sync3eulareformatted.pdf)
and the readable EULA in Ford's
[2016 SYNC 3 supplement](https://www.fordservicecontent.com/Ford_Content/Catalog/owner_information/Owners_maunal_SYNC3_AUSandNZL.pdf)
limit use to the provided devices/interfaces and restrict copying/modification,
subject to applicable-law and open-source exceptions. No explicit grant for
executing Ford's complete proprietary application stack on a separate emulated
APIM was established. Owner possession of a truck or a publicly reachable CDN
URL is insufficient evidence for that additional use. A provider must retain
rights scope separately for acquisition, local inspection, off-device execution
and redistribution. These scopes are currently unresolved for factory execution.

At Syn3 Updater source commit `7425ae26d109d8e1fce238a02597ae3fbe6cbc0e`,
[`AppPaths.cs`](https://github.com/cyanlabs/Syn3Updater/blob/7425ae26d109d8e1fce238a02597ae3fbe6cbc0e/src/Syn3Updater.Core/Services/AppPaths.cs)
defaults downloads to `~/Downloads/Syn3Updater`;
[`SettingsStore.cs`](https://github.com/cyanlabs/Syn3Updater/blob/7425ae26d109d8e1fce238a02597ae3fbe6cbc0e/src/Syn3Updater.Core/Services/SettingsStore.cs)
permits a configured download location. Manager can offer import of already
lawfully acquired archives without calling the protected catalog. It should not
read Generator Keys or private profiles merely to discover paths. Catalog MD5 or
matching an existing local copy is not issuer authentication. The
[`FileService.cs`](https://github.com/cyanlabs/Syn3Updater/blob/7425ae26d109d8e1fce238a02597ae3fbe6cbc0e/src/Syn3Updater.Core/Services/FileService.cs)
implementation demonstrates `.tar.gz` multipackage support, but GPL source reuse
does not grant Ford payload rights. No updater credential or proprietary archive
was acquired during this work.

## Implemented inspection boundary

`tools/syncscan/reference_packages.py` provides independently implemented,
stdlib-only archive inventory, explicitly authorized local extraction and ELF
metadata/dependency analysis. It accepts real ZIP/TAR/gzip/bzip2/XZ data without
running hooks or installers. Extraction uses a fresh private staging directory,
strict path/name/link/device restrictions, size/count/decompression/time limits,
XZ decoder memory limits, disk reserve checks, file hashes and atomic
publication. Archive modes/ownership are not applied; extracted files remain
non-executable. Interrupted work cannot publish a completed destination.

The ELF parser reports 32/64-bit class, endianness, machine, OSABI, ARM EABI/float
flags, interpreter and dynamic dependencies/SONAME/search-path strings. OSABI 0
is deliberately unspecified. A name resembling `ldqnx` is a candidate, not proof
of QNX execution or release compatibility. Dependency candidates are resolved
inside the isolated tree only, with ABI-mismatch/ambiguity/missing states; no
fallback to host libraries and no loader execution occurs. Symbol versions,
relocations, runtime services and actual startup remain qualification gates.
Opaque IFS/filesystem images are not mounted or represented as inspected ELF.

Automated fixtures test structural ELF and inert archives, not licensed QNX or
Ford software. Actual Linux ARM artifacts can be inspected separately when
provided by the authorized native-lab acquisition flow. No factory SYNC runtime,
QNX guest or actual FMods package execution is demonstrated by this module.

## Official Syn3 Updater application route: concrete alternative

The third-party API integration gate does **not** prohibit normal use of the
official Syn3 Updater application. The shipped official client can use its
intended backend without SyncScan obtaining/extracting that client's credential.
A separate Generator Key is optional for private catalog content; public
releases do not require one. This route must remain distinct from an independent
SyncScan API adapter.

The normal v3 **Download Only** route is demonstrated by public source at
`7425ae26d109d8e1fce238a02597ae3fbe6cbc0e`:

1. [`DisclaimerGate.cs`](https://github.com/cyanlabs/Syn3Updater/blob/7425ae26d109d8e1fce238a02597ae3fbe6cbc0e/src/Syn3Updater.App/Services/DisclaimerGate.cs)
   first shows welcome information, then a risk/liability acceptance dialog.
   Its default action exits. Acceptance is persisted only after the acceptance
   button is chosen.
2. [`SettingsView.axaml`](https://github.com/cyanlabs/Syn3Updater/blob/7425ae26d109d8e1fce238a02597ae3fbe6cbc0e/src/Syn3Updater.App/Views/SettingsView.axaml)
   and
   [`HomeViewModel.cs`](https://github.com/cyanlabs/Syn3Updater/blob/7425ae26d109d8e1fce238a02597ae3fbe6cbc0e/src/Syn3Updater.App/ViewModels/HomeViewModel.cs)
   require profile SYNC version/region, then a chosen release/region/map choice
   and selected packages. Non-navigation is an explicit profile/selection, not
   evidence that a particular reference vehicle has no navigation. A research
   reference profile must be labeled experimental rather than impersonating an
   unmeasured truck configuration.
3. Home exposes Download Only independently of drive selection. It asks for a
   download-only confirmation; the application warning explains that this saves
   and verifies archives but does not produce a ready installation USB.
4. [`Workflow.cs`](https://github.com/cyanlabs/Syn3Updater/blob/7425ae26d109d8e1fce238a02597ae3fbe6cbc0e/src/Syn3Updater.App/Services/Workflow.cs)
   still requires first-run disclaimer acceptance for this route. With
   `DownloadOnly=true` it skips drive sanity/format preparation and performs a
   download-space check.
5. [`UpdateRunner.cs`](https://github.com/cyanlabs/Syn3Updater/blob/7425ae26d109d8e1fce238a02597ae3fbe6cbc0e/src/Syn3Updater.Core/Services/UpdateRunner.cs)
   skips target preparation and returns after download/validation, before target
   copying and install-file generation. Its queue may include required utilities
   selected by the application's install-mode plan; review the actual queue
   rather than assuming only an APPS archive is acquired.

The public
[English strings](https://github.com/cyanlabs/Syn3Updater/blob/7425ae26d109d8e1fce238a02597ae3fbe6cbc0e/src/Syn3Updater.Core/Languages/en-US.json)
name the first-run dialog **Before you start**, its default button **Exit** and
its acceptance button **I understand and accept**. The notice covers APIM damage
risk, truthful configuration, following update instructions, lack of warranty
and liability, unofficial status and possible warranty consequences. This is a
meaningful Owner risk acceptance. It is not a Ford grant to run proprietary
factory software on a separate emulator. SyncScan must not silently set
`DisclaimerAccepted`, click through the notice, extract a client credential, or
represent downloading as a completed vehicle update.

No Syn3 Updater installation was found among direct application entries in
`/Applications` or `~/Applications`. The official
[3.0.3.0 release](https://github.com/cyanlabs/Syn3Updater/releases/tag/3.0.3.0)
Apple Silicon DMG was lawfully acquired as an inert GPL application artifact:

- Filename: `Syn3Updater-3.0.3-macos-arm64.dmg`.
- Bytes: 55,820,381.
- SHA-256: `0787208c9b9dd25bef079dcc3ab9be5e64df9cb5783e5e39bab858ce7f2949c9`.
- Digest source: official release
  [SHA256SUMS](https://github.com/cyanlabs/Syn3Updater/releases/download/3.0.3.0/SHA256SUMS).
- Staging: `~/Library/Application Support/SyncScan Manager/provider-tools/syn3updater-3.0.3/`.
- Adjacent `acquisition.json` records source URL, digest, scope and unexecuted state.

It was not mounted, installed or launched by this research. No first-run notice
or proprietary payload terms were accepted. The digest was verified against the
publisher's HTTPS release manifest; independent code-signing/notarization
qualification has not been established by this receipt.

Manager can expose one action to open the verified official application, retain
a continuation checkpoint at required Owner acceptance, and import the resulting
lawfully acquired archives from the standard download folder after completion.
It can then hash, quarantine, inspect and prepare a structural reference manifest
without its own CyanLabs API key. A changed custom download location can use a
native directory grant; do not inspect private profile credentials to find it.
The import must preserve exact package identity/checksum provenance and leave
runtime execution disabled until separately qualified. This route avoids
conflating four different questions: permission to run the official updater,
acceptance of its risk notice, lawful acquisition/inspection for an owned radio,
and authorization to execute factory software off-device. Only the inert
application acquisition and source-level download-only path were demonstrated
here; proprietary package download and real factory execution remained unperformed at that checkpoint. The subsequent
Owner-authorized download and inert inspection are recorded below.

## Owner-authorized real factory package inspection

After the initial source research, the Owner authorized the normal official-app
Download Only risk acceptance. The root campaign operated the official app and
reported successful verified downloads into the private provider inbox; no USB
was selected. This consent authorizes acquisition and inert inspection, **not
execution of Ford/QNX/FMods code or an RWData Cleaner**. No additional terms were
accepted by this research agent.

Actual APPS source:
`5U5T-14G381-EK_1606255141000.TAR.GZ`, 889,838,273 bytes,
SHA-256 `a015285dc9db3f187dc438efb44e9a448169c8f50c404f876c6f8f24bda82f3c`.
The official application's additional utility archive remains inert and is not
needed for the filesystem inspection. All proprietary bytes remain outside Git.

The outer archive was fully streamed, hashes calculated and gzip CRC/trailer
validated before extracting four regular files into private non-executable
storage. The parser now also streams ZIP member contents through CRC validation;
metadata-only archive iteration is insufficient for completed integrity checks.
The nested `apps.tar.gz` contains one `apps.img`, not an ordinary directory tree.
Its SHA-256 is
`f0de10a323034163752730029aac44ffd7d43500c8e3fa1ffe5d3c035f7cda0c`;
its exact size is 1,610,612,736 bytes.

`Version.der` is a CMS/PKCS7 SignedData structure. The bounded independent DER
reader obtained the following encapsulated metadata and verified every listed
payload size/SHA-256 against the actual extracted bytes:

| Field | Observed value |
| --- | --- |
| Ford part number | `5U5T-14G381-EK` |
| Application version | `SYNCGen3.0_3.4.20282_PRODUCT` |
| Payloads | `apps.tar.gz`, `QNX-IFS`, `MLO` |
| Declared save location | `/fs/mp/` |
| CMS trust state | Embedded certificate/signature metadata parsed; no trusted issuer-chain or CMS-signature claim |

A self-contained certificate is not a trust anchor. Matching embedded hashes
establish consistency with that encapsulated manifest, not a new license,
authorized publisher identity or execution qualification. Historical signer
names/timestamps are metadata only; no credentials were extracted.

### Package CPU and filesystem evidence

The actual MLO contains an OMAP54XX marker. The supplied QNX-IFS contains explicit
`TI-OMAP5432-Pasa-Ford-Sync3`, Cortex A15 and `startup-pasa-ford-sync3` board markers,
as well as 6.5.0-family strings. These are **package reference facts**, not proof
of the hardware or installed software in either Owner vehicle. They invalidate
assuming the reference is an i.MX6/SABRE Lite target. Exact QNX patch/build and
floating-point calling convention remain unqualified.

`apps.img` is QNX6/power-safe, with a superblock at offset `0x2000`, 1,024-byte
blocks, 1,572,848 data blocks and capacity for 98,304 inodes. Both redundant
superblock CRCs pass. The independent read-only parser uses documented disk
layout facts cross-checked against the upstream Linux
[QNX6 format definitions](https://github.com/torvalds/linux/blob/master/include/linux/qnx6_fs.h),
[inode reader](https://github.com/torvalds/linux/blob/master/fs/qnx6/inode.c) and
[directory reader](https://github.com/torvalds/linux/blob/master/fs/qnx6/dir.c).
No kernel source was copied, no image was mounted, and no device was written.

Measured inspection results:

- 78,597 namespace entries: 34,792 regular files and 41,722 symlink records.
- All symlinks remain non-followed metadata. No host links or guest filesystem
  hierarchy were constructed.
- 578 ELF files retained as flat, privately readable, non-executable content-hash
  objects; 227,965,879 bytes retained.
- All 578 parse as 32-bit little-endian ARM, ELF ARM EABI version 5, flags
  `0x05000002`. The absent float-ABI flags do not establish the VFP argument ABI.
- 234 executable interpreter records identify `/usr/lib/ldqnx.so.2`.
- 182 distinct dynamic dependency names; 55 have no matching parsed ELF candidate
  in this application image. Boot IFS or other components may supply them.
- Static version/build metadata agrees with 3.4.20282 and records build 51720,
  October 8, 2020. This does not identify the Owner's installed build.

Observable software candidates include `VS_CANShadow`, audio processes,
`MM_BTAudioManager`, `NET_WifiConnectionMgr`, Screen/EGL/GLES libraries, Qt 5 QML
plugins and bundled Qt 4 navigation libraries. Their filenames/dependencies do
not qualify CAN transmission, Bluetooth adapter communication, graphics startup
or advanced audio control. Missing candidates include core QNX libraries and
some HMI/Qt components; they are reported as missing **from this image**, not
necessarily absent from the complete APIM environment.

The ELF parser was corrected for valid PT_NOTE segments whose file bytes are
present while memory size is zero. File/memory consistency remains mandatory
for PT_LOAD segments. The actual package exposed this legitimate distinction;
a synthetic regression now preserves it.

### Permanent Manager analysis entry point

`analyze_sync_package(path, outputdir, authorized=True, expected_sha256=...)`
accepts either a normal filename or a content-addressed cache filename. It derives
part identity from fresh archive/CMS observations, validates pre-existing
extracted payloads, adopts verified prior image/ELF storage without duplicating
the 1.5 GiB image, and emits a bounded JSON report. It never invokes an installer,
QNX binary, bootloader, FMods component or cleaner.

The actual stable report is:
`~/Library/Application Support/SyncScan Manager/package-cache/inspection/ford-reference-a015285dc9db/analysis.json`.
It is 10,588 bytes at this checkpoint; the full 78,597-entry inventory and ELF
analysis stay in separate private files, referenced by the report. Latest
revalidation took 14.84 seconds. The image traversal/initial analysis took
10.52 seconds and read 366,344,704 bytes through bounded random-access operations.
Observed inspection storage was approximately 2.754 GB under a 4 GiB inspection
budget. Original downloads and immutable source-cache objects are separate
storage categories and must be included in the Manager's overall disk inventory.

The report kind is `qnx-runtime-factory-candidate`. All runtime, factory execution
and physical qualification flags remain false. Backend tests cover whole-archive
CRC/truncation failures, CMS hash mismatch/traversal, QNX6 checksum failures,
invalid pointers, directory cycles, long names, non-followed links, retained ELF
permissions, interruption cleanup, CAS-filename identity and repeated analysis.
No proprietary test fixture is committed.

### Corrected QNX/OMAP next step

The [official OMAP5432 EVM BSP page](https://community.qnx.com/sf/wiki/do/viewPage/projects.bsp/wiki/TexasInstrumentsOMAP5432EVM)
lists both 6.5.0 SP1 and 6.6 BSPs, including an ARM Cortex-A15 kernel/libc patch
for the former. The actual
[6.6 BSP link](https://community.qnx.com/sf/frs/do/viewRelease/projects.bsp/frs.qnx_sdp_6_6_bsp_for_the_ti_omap5.qnx_sdp_6_6_bsp_for_the_ti_omap5),
[6.5 SP1 BSP link](https://community.qnx.com/sf/frs/do/viewRelease/projects.bsp/frs.ti_omap_5432_uevm_bsp.ti_omap_5432_uevm_bsp) and
[A15 patch link](https://community.qnx.com/sf/frs/do/viewRelease/projects.bsp/frs.kernel_and_libc_patch_for_arm_co.kernel_and_libc_patch_for_arm_co)
return Permission Denied without account access. The
[QNX/TI partner page](https://www.qnx.com/partners/ti/omap5432.html?lang=cn)
requires free myQNX registration for BSP download; this does not supply the
separate commercial/other licensed SDK, runtime or graphics rights. No account
was created and no BSP license was accepted.

Local QEMU 10.1.2 lists Cortex-A15 `virt`/`vexpress-a15` but no OMAP5432/OMAP5/APIM
machine. Its old OMAP310 SX1 machine is a different SoC. The
[official Arm emulator guidance](https://www.qemu.org/docs/master/system/target-arm)
explains why an image for an unmodeled board generally cannot boot merely by
selecting the same CPU architecture. The campaign's actual Cortex-A15 Linux
production-core execution remains separate evidence. Remaining blockers are
now concrete: rights for off-device factory execution, a compatible licensed
QNX development environment, boot-IFS/library analysis and an OMAP5432/APIM
peripheral implementation or an appropriately qualified hardware test path.
The downloaded boot/runtime material is no longer described as unavailable;
its **execution rights and compatible execution environment** are unestablished.

## Second exact reference: SYNC 3.4.21020

The second Owner-authorized official Download Only acquisition was analyzed
inertly with the existing API and no source-code changes during qualification.
The immutable input is 888,275,167 bytes, SHA-256
`204a8df37019b3b0a8fe4e450b2d151e48df1bf5e58fb6935ec3e9e4b4764dfa`.
CMS payload metadata identifies **5U5T-14G381-ER**, exact application version
`SYNCGen3.0_3.4.21020_PRODUCT`. All three encapsulated payload sizes and SHA-256
values match. Static build metadata records build 52567, January 20, 2021;
no private/internal build paths are included here.

| Actual observation | 3.4.20282 reference | 3.4.21020 reference |
| --- | ---: | ---: |
| Part suffix | EK | ER |
| QNX6 image bytes | 1,610,612,736 | 1,610,612,736 |
| Namespace entries | 78,597 | 78,315 |
| Regular files | 34,792 | 34,506 |
| Non-followed symlink records | 41,722 | 41,738 |
| Parsed ELF files | 578 / 578 | 570 / 570 |
| Interpreter references to `/usr/lib/ldqnx.so.2` | 234 | 235 |
| Unique dynamic dependency names | 182 | 181 |
| Missing candidates from application image | 55 | 54 |
| Retained inert ELF bytes | 227,965,879 | 226,374,159 |

Both sets of ELF metadata show ARM32 little-endian, EABI 5 and flags
`0x05000002`. Both supplied boot files contain the same OMAP5432/Cortex-A15 and
6.5.0-family evidence. These observations do not establish identical complete
runtimes, exact QNX patch levels, physical APIM identity or binary execution.
The 3.4.21020 image SHA-256 is
`7d4e77628cab2388fffdbcdc3513453f44828d46dc6e34fc2e4c762c297d7f99`.
The version-specific manifest remains separate; no version was substituted.

The stable 3.4.21020 report is
`~/Library/Application Support/SyncScan Manager/package-cache/inspection/ford-reference-204a8df37019/analysis.json`
(10,124 bytes). First complete analysis took 80.95 seconds. The preflight measured
4,632,457,842 cache bytes and reserved a conservative 3,040,870,400 additional
bytes before extraction, fitting the 8,589,934,592-byte cache quota. The measured
new inspection scope occupied 2,750,275,658 bytes, below its individual 4 GiB
budget. The complete cache then measured 7,382,743,624 bytes, including both
reference analyses and existing source objects. No recovery object, original
package or existing reference was removed. All factory/QNX execution and
physical qualification flags remain false.

### Gracenote 1.1.1.2218 / NA-0020 candidate

Metadata research identifies **4U5T-14G423-CB**, commonly recorded as
`4U5T-14G423-CB_1598636132000.TAR.GZ`, as the relevant NA-0020 candidate. The
[CyanLabs support maintainer's package discussion](https://community.cyanlabs.net/t/getting-red-screen-and-error-update-packages-not-found/2391/24)
identifies CB in the contemporary Ford 3.4.20282 owner package. A
[direct updater-log observation](https://community.cyanlabs.net/t/sync-upgrade-stuck/2805)
records that exact archive name and approximately 566.3 MB; this is reported
compressed size, not a newly measured package or installed footprint.

The **exact displayed version mapping remains unverified** without the
corresponding trusted catalog/embedded manifest or authorized local package
inspection. NA-0020 is insufficient to select a revision: the
[maintainer's Gracenote guide](https://community.cyanlabs.net/t/no-gracenote-after-sync-3-4-installation-manual-installation-instructions/1855)
identifies newer **4U5T-14G423-CC** as **1.1.1.2323**, also NA-0020. CC must not
silently substitute for a request for 1.1.1.2218. Neither a community filename nor
a regional label establishes an exact version, payload hash, entitlement,
restoration qualification or removal authorization. No Gracenote payload was
downloaded, extracted, installed or removed for this research. Manager should
retain CB as a research candidate with this specific missing-evidence state,
not promote it into an executable storage-optimization operation.

The retained namespace inventories for both application images contain neither
`instutility` nor `utserviceutility`, nor a standalone QNX loader/kernel under
those exact names. This is an observation about these APPS images, not the
complete physical radio. The documented discovery notification helpers remain
homebrew/runtime prerequisites to discover and qualify; acquiring a factory
application archive does not provide or qualify them. No helper was executed,
redistributed or silently substituted.
