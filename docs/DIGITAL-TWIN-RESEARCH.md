# Digital Twin providers and target execution research

Research snapshot: 2026-12-03. Public sources were inspected without extracting
credentials, calling authenticated catalog endpoints, acquiring proprietary
packages, accepting licenses, or executing downloaded software. This document
records external facts and implementation gates; it is not a hardware
qualification receipt. See [EMULATION.md](EMULATION.md), [MANAGER.md](MANAGER.md)
and [SAFETY.md](SAFETY.md) for the existing platform and operational boundaries.

## CyanLabs v3: current implementation and integration boundary

The current [Syn3 Updater page](https://cyanlabs.net/applications/syn3updater/)
provides Windows, Linux and Intel/Apple Silicon macOS downloads. It lists 3.0.3;
its release heading and [maintainer announcement](https://community.cyanlabs.net/t/syn3-updater-v3-0-released-windows-linux-and-macos-compatible/28733)
identify the November 13, 2026 v3 release. This is a .NET 10/Avalonia rewrite,
not the legacy Windows-only product. The canonical repository remains
[cyanlabs/Syn3Updater](https://github.com/cyanlabs/Syn3Updater), default branch
`main`, inspected at `7425ae26d109d8e1fce238a02597ae3fbe6cbc0e`.
Its [LICENSE](https://github.com/cyanlabs/Syn3Updater/blob/7425ae26d109d8e1fce238a02597ae3fbe6cbc0e/LICENSE)
is GPL-3.0. No upstream code or fixtures were incorporated during this research.
Independent provider implementation keeps the native SwiftUI Manager intact;
any later GPL component reuse needs the corresponding license compliance review.

The source [README](https://github.com/cyanlabs/Syn3Updater/blob/7425ae26d109d8e1fce238a02597ae3fbe6cbc0e/README.md)
describes resumable downloads, profile-specific Generator Keys, utility packages
and a `syn3updater://` handoff for region/release/map preselection. That handoff
does not start a run, format a drive, or supply arbitrary filesystem paths. It is
an optional external application integration, not an unattended acquisition API.
The website advertises automatic application updates while the README describes
checking GitHub and offering a download link. SyncScan must qualify source
behavior rather than inherit the stronger marketing claim. Upstream also warns
that its author's real-drive testing covered Linux; macOS code/tests alone do
not qualify SyncScan USB operations.

The [building instructions](https://github.com/cyanlabs/Syn3Updater/blob/7425ae26d109d8e1fce238a02597ae3fbe6cbc0e/docs/BUILDING.md)
describe a build-time API bearer supplied outside tracked source. A build without
that token is possible but its API requests are rejected. No token file,
generated secret source, installed application credential, or credential value
was inspected. The public
[API client](https://github.com/cyanlabs/Syn3Updater/blob/7425ae26d109d8e1fce238a02597ae3fbe6cbc0e/src/Syn3Updater.Core/Services/ApiClient.cs)
reveals these interface facts, **not a third-party access grant**:

| Research interface | Public source behavior |
| --- | --- |
| `https://syn3updater.cyanlabs.net/graphql` | Release/map/package catalog queries; profile Generator Key and region affect visibility. |
| `https://api.cyanlabs.net/` | REST service base used by the application. |
| `https://status.cyanlabs.net` | Service status origin. |
| Release metadata | Name, version, region, notes and feedback URL. |
| IVSU metadata | Exact identity/name/type/version, URL, MD5, byte size, regions and package-specific attributes. |
| Map metadata | Compatibility, region and ESN-related flags. |
| Utilities | Named packages include interrogator/log tools, RWData cleaner, smaller voice and Gracenote removal. Their listing is not execution qualification. |

A Generator Key is a per-profile catalog/license filter, distinct from the
application's API bearer. Neither establishes a Ford map entitlement, authorizes
redistribution, nor overrides hardware restrictions. No public self-service
third-party API authorization contract, token-issuance procedure or rate limit
was established. The provider therefore needs an explicit **authorization
required** state until CyanLabs grants a SyncScan client credential and permitted
endpoints/scopes, caching, request-rate and distribution terms. Do not call the
catalog without that grant, borrow another application's bearer, or scrape
restricted catalog data. This gate does not block local/other authorized
providers and requires no Owner action during this campaign.

Catalog MD5 plus expected byte size detects ordinary transfer errors; it does
not provide modern cryptographic authenticity. A locally calculated SHA-256 is
content identity, not proof of publisher authorization. The updater repository's
release SHA256SUMS concerns updater assets, not every Ford IVSU package. Preserve
upstream checksum algorithm and trust provenance separately. Never silently
replace an unavailable exact package with another version. A website download
listing is not authorization to redistribute Ford payloads or the
[CyanLabs As-Built database](https://cyanlabs.net/asbuilt-db/); no blanket database
redistribution grant was found.

## Provider and cache implementation contract

Use independent provider adapters for authorized Ford/CyanLabs/FMods endpoints
and owner-authorized local files. Each resolved record should carry exact part
number/version, provider/revision, URL scope, byte size, digest algorithm/value,
verification trust, license/entitlement state, target applicability, dependencies
and original source reference. Resolution must return exact, experimental
substitution, unavailable, authorization-required or unverified; these states
must not collapse into deployment-ready. Do not automatically upload interrogator
logs, VINs, configuration or telemetry to a provider.

Store verified immutable objects by SHA-256 outside Git. Profile references and
recovery pins, not directory copies, retain objects. Forecast compressed bytes,
extraction/overlay peak and reserve before acquisition; enforce quota, bounded
partials and resumable transfer validation. Revalidate object hashes before
reuse, separate provider-approved digests from local hashes, reject unsafe
archive paths/symlinks, and never execute an installer on the Mac. A successful
download proves neither QNX execution nor APIM compatibility. Staging a package
on USB does not supply a missing APIM loader/daemon.

A lawful small **inert source acquisition** probe is
[Enhanced Camera Control `program/mc.h`](https://github.com/Trist0ne/enhanced-camera-control/blob/f5e56a6a5dc488b05cf1366237ddac5bf644e7c4/program/mc.h),
commit `f5e56a6a5dc488b05cf1366237ddac5bf644e7c4`, 1,010 bytes, Git blob
`339535e7b2d06bd87034d8b0f30acfa385ed8e8f`.
The pinned [MIT LICENSE](https://github.com/Trist0ne/enhanced-camera-control/blob/f5e56a6a5dc488b05cf1366237ddac5bf644e7c4/LICENSE)
requires retention of its copyright/permission notice. This source-only probe
must not compile or run the program, patch camera behavior, or establish any
CAN transmit authority. Preserve a separate calculated SHA-256 acquisition
receipt rather than interpreting a Git blob identifier as SHA-256.

## Official interrogator metadata compatibility

The upstream
[Interrogator parser](https://github.com/cyanlabs/Syn3Updater/blob/7425ae26d109d8e1fce238a02597ae3fbe6cbc0e/src/Syn3Updater.Core/Services/Interrogator.cs)
and its sanitized test fixtures provide inspectable format evidence, not an
official Ford schema license or a universal format guarantee. Implement an
independent bounded, namespace-aware/namespace-tolerant XML metadata reader;
reject DTDs/entities and never interpret imported text as instructions.

| Element/field | Permitted reconstruction use |
| --- | --- |
| Root `OTAModuleSnapShot` | Recognize a supported snapshot shape; namespaces observed include `urn:ford/com/productdesign/ipp/ModuleSnapshot/v2.0` and `urn:ford/Vehicle/Module/Information/v3.0`. |
| `DID` attributes `didType`, `didValue`, child `Response` | Match explicit allowed metadata fields only. |
| DID `F113`, type ECU Delivery Assembly Number | APIM assembly/model identifier, with no invented model-year certainty. |
| Type Embedded Consumer Operating System Part Number | Exact OS package identifier. |
| DIDs `8060`, `8061` | Decode bounded hex ASCII package identifiers, splitting NUL padding; preserve unknown identifiers. |
| `PartitionHealth` attributes `type`, `total`, `available` | Per-mount observations; support K/M/G/T binary units, reject invalid/overflow values. A partition size is not raw eMMC size. |
| `AdditionalAttributes` | Allowlist RAM and vmcuVersion; clock/source timestamps retain explicit confidence. |

Do not retain ordinary raw logs wholesale. Exclude VIN, MAC addresses, serial
DID F141, pairing/user databases, `SyncData` certificate material and installation
logs. Configuration DIDs DE00–DEFF (including the observed misspelled type
`Direct Configuraation DID DE`) require a separately owner-authorized
configuration snapshot workflow; they are not ordinary discovery metadata.
Do not adopt upstream image-partition-size heuristics as authoritative
navigation/hardware identification. Unknown stays unknown. The source's
sanitization script demonstrates why raw interrogator data is privacy-sensitive.

## Genuine QNX execution: present evidence and lawful next path

Local read-only inventory found `/opt/local/bin/qemu-system-arm` and
`qemu-system-x86_64` at **10.1.2**. `qcc` was absent from PATH; the project has no
receipt for a licensed matching QNX SDK/runtime. The ARM machine list includes
SABRE Lite, vexpress-a9 and virt. No target binary or QNX guest was executed by
this research. Existing machine-inspection/synthetic adapter tests are not
booted-QNX evidence.

The current [QEMU SABRE Lite manual](https://www.qemu.org/docs/master/system/arm/sabrelite.html)
describes an i.MX6 Quad/Cortex-A9 development board and selected controllers.
The fetched master documentation is newer than local QEMU 10.1.2: listed device
support must be checked against the installed executable. Linux/U-Boot/ELF
loader support does not mean a Ford APIM can boot. An APIM-specific display,
graphics, audio, Bluetooth/Wi-Fi, CIP/VIP interface, storage layout and startup
path remain unqualified. A generic development board is not an APIM.

The [QNX BSP directory](https://community.qnx.com/sf/wiki/do/viewHtml/projects.bsp/wiki/BSPAndDrivers)
is for SDP 6.6 and earlier. Its
[SABRE Lite entry](https://community.qnx.com/sf/wiki/do/viewPage/projects.bsp/wiki/FreescaleImx6QSabreLite)
identifies i.MX6Q Cortex-A9 BSPs for 6.5.0 SP1/6.6. Availability of board source is
not a runtime redistribution/toolchain license and does not establish APIM
peripheral equivalence. The
[QNX ARMv7 ABI note](https://www.qnx.com/developers/docs/6.5.0SP1.update/com.qnx.doc.neutrino_technotes/QNX_for_ARMv7_Cortex_Processors.html)
distinguishes legacy armle GNU-APCS and armle-v7 EABI. CPU instruction set,
endianness, calling/float ABI, loader and library versions must match physical
evidence before target execution is claimed.

[QNX Everywhere](https://www.qnx.com/products/everywhere/) offers a personal,
noncommercial SDP 8 pathway subject to myQNX registration and license terms.
The [QEMU quickstart](https://www.qnx.com/developers/docs/qnxeverywhere/com.qnx.doc.target_images/topic/qsti_qemu/getting_started.html)
uses QSC package `com.qnx.qnx800.quickstart.qemu`. Its newer runtime is a useful
separate genuine-QNX laboratory; it is not a substitute for an older ARM32 SYNC
runtime. Do not download it, accept the Owner's license, or mark it available
without the applicable authorization.

[SDP 8.0.5 release notes](https://get.qnx.com/developers/docs/relnotes8.0/com.qnx.doc.release_notes/topic/8.0.5_prod_release_notes/8.0.5_rn.html)
and [QSC 2.0.4 host requirements](https://www.qnx.com/developers/articles/rel_7160_1.html)
list x86 Windows/Linux hosts, excluding ARM hosts and macOS. The
[toolchain notice](https://www.qnx.com/developers/docs/relnotes8.0/com.qnx.doc.discontinuation_notice/topic/toolchain.html)
confirms macOS host discontinuation. An ARM Linux container therefore does not
make the current SDK a supported host configuration. After license entitlement,
an isolated x86_64 Ubuntu 22.04/24.04 VM under QEMU/TCG is a candidate Apple
Silicon development route. Use sparse/COW storage, bounded CPU/RAM and restricted
host sharing; measure performance before adopting it. Older
[SDP 7.1 host documentation](https://www.qnx.com/developers/articles/rel_6778_0.html)
mentions Intel macOS releases, not native Apple Silicon support or matching
SYNC ABI compatibility.

## Stock, homebrew and fidelity requirements

The [FMods community](https://www.fmods.net/community/) directs users to
[SyncDB](https://syncdb.fmods.net/) and its
[getting-started manual](https://syncdb.fmods.net/manuals/getting-started).
The latter surfaces did not provide readable manual content through the research
fetcher. This is an evidence limitation, not proof that no API exists. No public
catalog machine contract or blanket component redistribution license was
established. Each actual Installer/Tools/app requires version/dependency evidence,
its own license and authorized acquisition path. Existing MIT installer examples
are interface research, not a redistributable FMods bootstrap. No exploit or
jailbreak reproduction is needed for the authorized virtual-environment goal.

Maintain separate stock and homebrew profiles. Stock models documented
restrictions; homebrew models existing loader permissions/dependencies, without
claiming actual FMods execution. Before genuine runtime/components are available,
use isolated simulated package lifecycle adapters only. APIM-only tests can
exercise storage, USB, installation planning, restart/rollback and interface
priority without simulated external ECUs. They do not qualify physical RF,
audio, touchscreen, CAN or independent recovery execution.

| Fidelity milestone | Evidence required; present research state |
| --- | --- |
| Application simulation / shared production logic | Existing local builds/tests; preserve as a parallel product. |
| Compatible target ABI execution | Measured target ABI plus a real executable receipt; not established. |
| Genuine QNX runtime | Licensed bootable guest and execution receipt; not established. |
| Partial APIM hardware | Identified peripherals, implemented adapters and subsystem tests; planning only. |
| Factory application / graphical environment | Authorized payload plus actual launch/render receipts; not established. |
| Actual homebrew execution | Compatible genuine guest, authorized components and observed lifecycle; not established. |
| Physical APIM / vehicle qualification | Separate vehicle-specific hardware receipts; pending first F-150 and Explorer discovery. |

Independent progress remains executable: provider/cache implementation, sanitized
metadata ingestion, versioned replication manifests, compatibility/fidelity
reporting, stock/homebrew simulated lifecycles, APIM-only failure suites and
reproducible portable builds. Exact QNX execution and licensed payload acquisition
remain explicit gates rather than simulated successes.
