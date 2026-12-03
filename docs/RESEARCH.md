# Research and source register — checked 2026-12-02

Primary sources below informed interface research. Source files and proprietary
assets have not been imported. No compatibility conclusion below substitutes for
Owner-vehicle measurements.

| Source | Finding and disposition |
|---|---|
| [SyncDB getting started](https://syncdb.fmods.net/manuals/getting-started) | Documents a jailbreak plus Installer/Tools setup and the USB `SyncMyMod/autoinstall.sh` entry point. The installed daemon version remains unknown. |
| [FMods FAQ](https://www.fmods.net/community/faqpage) | Installer is a separate prerequisite. Does not establish arbitrary native CAN diagnostic access. |
| [Quake mod installer](https://github.com/bigunclemax/ford_s3_quake_mod/blob/9749c9fbff4cd2f68e9d0e7adc6841f4e9da6e20/SyncMyMod/autoinstall.sh) | Confirms `/bin/sh`, relative package lookup, common system paths and Tools integration. The example remounts/installs/reboots; none of those behaviors are copied into discovery. Repository API reported no license; no code/assets imported. |
| [Enhanced Camera Control](https://github.com/Trist0ne/enhanced-camera-control/tree/f5e56a6a5dc488b05cf1366237ddac5bf644e7c4) | MIT. Its `mc.h`, `mc_dl.c` and `canshadow.h` describe Ford message-channel symbols and a CANShadow subscription interface on listed builds. Treat as a candidate receive-data interface, not arbitrary CAN TX or diagnostic routing. No camera behavior, memory patching or code imported. |
| [Original OBDLink MX product page](https://www.obdlink.com/mxbt/) | Bluetooth Classic, standard legislated OBD protocols, Ford MS-CAN and GM SW-CAN advertised. Original MX excludes iOS support; MX+ capabilities are not substituted. APIM SPP support is unknown. |
| [Original MX specification](https://www.obdsol.com/wp-content/uploads/MXBT_spec_sheet_20160809.pdf) | Original-device primary reference. A physical Connect button enables pairing. Does not establish APIM pairing, concurrent phone use or access to each Ford HS bus. |
| [STN1100 family manual](https://www.scantool.net/scantool/downloads/234/stn1100-frpm-preliminary.pdf) | Device table distinguishes STN1150/1151/1153 product identities from standalone STN1170. Do not identify the actual MX by a guessed chipset. Identity commands ATI/STI/STDI and readbacks are allowlist candidates; none are sent by discovery. |
| [ELM327 datasheet](https://www.elmelectronics.com/wp-content/uploads/2016/07/ELM327DS.pdf) | Primary framing and protocol reference. Host core implements strict, bounded header-free parsing; no speculative header or prompt recovery and no live serial provider. |
| [FORScan home](https://forscan.org/home.html) | Primary benchmark categories: network/module identification, DTCs, PIDs, tests, services, Windows configuration/programming and supported protocol families. No proprietary code or definitions copied. Exhaustive per-vehicle benchmark awaits lawful comparison exports. |
| [FORScan release feed](https://forscan.org/index.html) and [module list](https://forscan.org/modules_list.html) | Release feed identifies Windows 2.3.72 on 2026-11-19, alongside evolving mode-06, factory-data and module/parameter coverage. The public module list is a benchmark scope reference, not a validated SyncScan vehicle database. Detailed per-release service applicability still needs independent research; no database imported. |
| [QNX pidin 6.5 reference](https://www.qnx.com/developers/docs/6.5.0SP1.update/com.qnx.doc.neutrino_utilities/p/pidin.html) | Documents short-name format and resource queries. Fixed formats avoid process arguments and environment. Target command availability is not assumed. |
| [QNX 6.5 shell](https://www.qnx.com/developers/docs/6.5.0SP1.update/com.qnx.doc.neutrino_utilities/k/ksh.html), [head](https://www.qnx.com/developers/docs/6.5.0SP1.update/com.qnx.doc.neutrino_utilities/h/head.html), [cksum](https://www.qnx.com/developers/docs/6.5.0SP1.update/com.qnx.doc.neutrino_utilities/c/cksum.html) | Shell docs explicitly say file-size ulimit is unsupported. Collector uses documented byte-limited head instead, captures producer status separately, and uses the documented default POSIX checksum format. |
| [QEMU SABRE Lite](https://www.qemu.org/docs/master/system/arm/sabrelite.html) | i.MX6/Cortex-A9 board model has multiple peripheral models including FlexCAN; does not supply a Ford APIM board or prove APIM firmware bootability. |
| [QEMU ARM targets](https://www.qemu.org/docs/master/system/target-arm.html) | Board-specific boot images generally require the corresponding emulated board. Matching ISA alone is insufficient. |
| [QNX Everywhere QEMU](https://www.qnx.com/developers/docs/qnxeverywhere/com.qnx.doc.target_images/topic/qsti_qemu/getting_started.html) | Lawful QNX 8 quickstart acquisition uses the QNX Software Center/license path. A newer x86 runtime is not evidence of compatibility with a discovered older ARM runtime. |
| [Motorcraft As-Built](https://www.motorcraftservice.com/AsBuilt) | Official retrieval destination. Automated browsing did not expose a supported public API during this run. No VIN/account credentials supplied; no retrieval performed. Implement Owner download plus offline import first. |
| [APIM As-Built decoder](https://github.com/consp/apim-asbuilt-decode) | GPL-3.0. Confirms the XML BCE_MODULE/DATA/CODE format is used by an existing parser. No source or feature mapping copied. Our parser is independently written, narrow and not hardware qualified. |
| [OBDb Ford F-150](https://github.com/OBDb/Ford-F-150/tree/c6b3322d877ca730e405eda15aea3f7e5441516a) | CC-BY-SA-4.0. Per-year data must be scoped and validated before incorporation. Maintainers request contact before shipping a product with their data; no data incorporated and no message sent. Future adoption needs attribution/license review and release coordination. |
| [opendbc](https://github.com/commaai/opendbc/tree/c4567c885ba61429c5b4d517ce47aa69c38f57f7) | Repository license is MIT. Individual Ford definitions require provenance/model/firmware review; passive signal dictionaries are not diagnostic configuration or service definitions. No definitions incorporated. |

## Still unknown

Installed QNX/firmware/APIM revision, available target libraries and compiler ABI;
actual CAN driver/IPC contracts; VIP/CIP responsibilities; Bluetooth stack/profile
support; phone concurrency; target HTTPS/TLS; exact bus topology and gateway
permissions; factory-data API/terms and real file variations; all vehicle write
semantics. Source names are leads, not validation receipts. No external contact,
account login, firmware download, license purchase or vehicle command occurred.


## Consolidation research — 2026-12-03

| Primary source | Current finding and disposition |
|---|---|
| [QNX ARMv7 ABI technote](https://www.qnx.com/developers/docs/6.5.0SP1.update/com.qnx.doc.neutrino_technotes/QNX_for_ARMv7_Cortex_Processors.html) | QNX 6.5 armle GNU-APCS and armle-v7 EABI runtimes are not binary interchangeable. Runtime/compiler/float ABI must be measured; no default variant is guessed. The toolchain rejects generic host compilers. |
| [SDL Ford member/developer page](https://smartdevicelink.com/members/ford/) | Documents AppLink integration, review/self-validation and a Ford submission route. No application was submitted and no partnership, entitlement or developer approval is claimed. |
| [SDL protocol specification](https://github.com/smartdevicelink/protocol_spec) | Defines phone/smart-device applications talking to head-unit Core; protocol negotiation and application registration precede services. This is a legitimate integration candidate, not evidence of native third-party APIM binary installation. |
| [SDL vehicle-data guide](https://2406.smartdevicelink.com/en/guides/android/other-sdl-features/retrieving-vehicle-data/) and [permission guide](https://smartdevicelink.com/en/guides/android/getting-started/understanding-permissions/) | Vehicle data is OEM/app-identity/user-permission dependent. Connection alone grants no RPC access. A future projected gauge/read-only interface may be feasible subject to actual Ford permissions and supported RPCs. |
| [SDL RPC specification](https://github.com/smartdevicelink/rpc_spec) and [Core example policy](https://github.com/smartdevicelink/sdl_core/blob/master/src/appMain/sdl_preloaded_pt.json) | DiagnosticMessage, GetDTCs and ReadDID exist in the upstream ecosystem with proprietary permission groups. Their presence is not proof that the Owner's stock SYNC exposes or authorizes them. No diagnostic RPC is sent or policy altered. |
| [Official Ford USB update instructions](https://wwwac.ownaem.ford.com/content/dam/own/ford/us/en-us/vsam/components/software-updates/software-updates/sync-cards/Update_Your_SYNC_Software_MAC_Instructions.pdf) | Describes VIN-selected Ford software updates, not a public native application signing/distribution SDK. Its exFAT SYNC 3 update guidance is a different package workflow from the FMods FAT32 collector. No firmware update is packaged or executed. |
| [QEMU CAN models](https://www.qemu.org/docs/master/system/devices/can.html) | Current upstream docs include CAN buses and peripheral models. Installed QEMU 10.1.2 was tested, rather than assuming master-doc features: generic ARM virt plus a CTU dual-CAN PCI model instantiated in paused mode with two private buses and no host CAN/network connection. No guest instruction or QNX image ran. |

### Stock installation conclusion

A legitimate AppLink/SDL phone-hosted integration is worth preserving as a future
adapter/deployment strategy. It does not satisfy the native-on-APIM objective by
itself. Ford approval, actual RPC permissions, available UX and runtime version
would need verification; As-Built writes and factory service access cannot be
inferred from the upstream RPC catalog. The application core is kept separate
from deployment so an authorized integration can be added later.

No documented, generally available third-party native SYNC 3 signing key, signing
service, arbitrary binary USB installer or distribution entitlement was established
by this research. This is a finding about available evidence, not proof that Ford
could never offer an authorized partnership. Native stock installation remains
blocked on a documented approved channel and technical entitlement. We do not
implement a signature bypass, security circumvention, bootloader change or firmware
modification. Existing nonpersistent FMods discovery continues independently.
