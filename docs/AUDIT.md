# Build26 product correction

Simulator's former four-mode dashboard, browser application, fixture/vehicle
selectors, synthetic menus/gauges, native-demo launcher and runtime access panels
are removed from the installed product. Useful code remains in the internal
SyncScanEngineeringHarness and automated tooling. Only the native display,
power/retry, restart, USB and concise status remain. No qualified operating
environment exists, so the installed display stays black and boot fails safely.
Actual QNX/Ford/FMods execution is not claimed. Native launch/relaunch, failure,
retry, scaling and shutdown were graphically exercised on the installed app.

Manager's four sections, actual saved vehicle/software/storage records, physical
USB recognition, Settings/integrity and comparison cancellation were exercised.
The comparison control described generic files but invoked factory-versus-saved
comparison: label and dialog prompts were corrected without changing validation.
No returned USB was written. Host tests do not qualify radio installation/recovery.

Installed-code ARM testing exposed a further defect: default native graphics
builds used the source-root build directory, which is inside the signed bundle
when invoked from Manager. The owned test was stopped, generated files were
preserved privately, and removal of only those new files restored signature
verification. Defaults now use private native-development/build storage; the
regression test treats the source bundle as read-only, verifies cache reuse,
and rejects a changed cached binary. The final installed run must leave the
application signature and component hashes unchanged.

The first final ARM run and remote CI then failed while fetching the new
radio-entry result: the fixed read-only guest HTTP exporter omitted that exact
filename. The C entry had run, but this was not a passed pipeline. The exporter
now allowlists radio-entry.json; arbitrary paths remain rejected. The actual
ARM qualification stage fetches and validates it, so removing this route causes
a real integration failure. The earlier closed-connection annotation was not
sufficient evidence to attribute failure to an external package provider.

---

# Physical data recovery audit — 0.7.3

The real returned USB was archived privately before repairs and remained
unmodified. Native Manager reproduced the error. The Ford file contained six
XML-forbidden vertical tabs in unavailable identification responses and literal
`Blank` current-settings responses. Neither is usable configuration. Entire bad
response bodies are quarantined; their remaining text is never converted into a
hardware value. The original bytes and all intact information remain archived.
DTD/entity declarations, invalid surrounding markup and unsafe links remain denied.

Recovery now includes bounded nested/case-varied discovery, BOM-aware parsing,
per-file archival, duplicate handling, wrong-vehicle reassociation, persisted review,
mount-delay retries and interrupted-import recovery without requiring the USB.
The actual file imported automatically through installed build19; generated
assessments, inventories and Twin inputs remain private. Raw identifiers/settings
are excluded from Simulator context and public fixtures. Missing information stays
unavailable; a saved settings snapshot is never relabeled factory data.

Native acceptance also found an older build running from an executable installation
backup. Backups are now verified ZIP recovery archives, obsolete registrations are
removed, and the installer refuses to move a running application. A transient
empty USB inventory was separately observed while the device remained present.
The bundled disk helper now enumerates whole external devices by positive USB
ancestry in IOKit; selected-device identity/protection checks remain mandatory.
The native helper positively identified the actual USB without opening raw storage.

Saved radio profiles drive the shared production storage engine in simulation.
Authored reserve/writability assumptions remain labeled and cannot qualify physical
installation. A missing scan is an explicit prerequisite rather than fabricated
vehicle information. No physical write, cleanup, homebrew repair, module request or
new vehicle procedure was performed. Final build22 receipts are in
manager-verification.json. Native unsafe-file testing
found that a saved failure review appeared only after Refresh; both manual import
error paths now schedule state reconciliation after releasing their operation.
A ninth model regression and final installed test prove the new review appears without
Refresh while preserving the error, selected device and original file. Native
restart also verifies selected-vehicle persistence without carrying authorization.
Stock-model installation controls now explain and disable the prohibited test;
backend denial remains independent. Each capacity identifies saved versus authored
provenance. The historical audit below is retained.

---

# Production correction audit — 0.7.2

## Failed physical scan

Confirmed: returned 0.5.2 contained the expected `SyncMyMod/autoinstall.sh` layout
and no SyncScan results. The entry intentionally refused before comprehensive
collection, suppressed notifications and checked utilities/capacity before writing
STARTED. Therefore absence of files cannot prove that entry never executed. No
physical radio/root-cause receipt is available. Missing Installer is a hypothesis:
[FMods FAQ](https://www.fmods.net/community/faqpage) explicitly says SYNC updates
remove the daemon while preserving jailbreak/Tools. No automatic repair is offered.

Actual vendor examples inspected inertly: Installer1.0 (SHA256
9c1e8a54fe51bb0362d6fe717c3627f9d403c2ed0d3f170b9b80ec25b008b03e), Tools3.5
(570957cfee21ab174659ead9cf23db49c648bd4eac89b5c60b131647025b78c8), Fingerprint2.4
(2026 public download, published MD5 54bb86e17eafd40fd1311d62c3e14343). Tools and
Fingerprint are LF, no BOM, `/bin/sh`, ZIP permissions0666: executable mode is not
required when the daemon invokes `sh`. Installer1.0 watches USB0 and invokes the
fixed `SyncMyMod/autoinstall.sh`; it performs three sync calls after child exit.
Tools/Fingerprint use `/fs/tmpfs/status` with `instutility`; Fingerprint also uses
`utserviceutility popup` and explicitly requires Tools and Custom Apps Loader.
None was installed or run. Jailbreak1.0 was inspected only for outer format
(root autoinstall.lst, overlay image, SyncMyRide); exploit contents were not executed,
reimplemented or included on media. Packages remain private and are not redistributed.

The installed exFAT rehearsal exposed an additional host defect: macOS creates
AppleDouble companions beside archived package directories. The history reader
previously rejected them as unknown entries, blocking automatic return import
after media reuse. It now ignores only bounded valid companions with existing,
non-linked siblings; malformed/unknown files remain protected. Actual exFAT
behavior and synthetic positive/negative regression cases provide separate evidence.
The utility is downloaded and verified **before** an erase plan can be offered;
network failure cannot cause the application to erase a drive first.

Native simultaneous-app acceptance also reproduced blank Manager vehicle/USB
state while the ARM lab held `operation.lock`. The lab now uses its existing
independent execution and cache locks; it neither waits for the USB coordinator
nor marks an active preparation interrupted. A real subprocess regression holds
the USB lock and verifies that lab inspection completes without altering a
preparing record, while ordinary refresh still waits for that lock.

## Current reachable functionality

| Surface | Real operation / disposition |
|---|---|
| Home | Selected private vehicle, current reported software, next scan action. No fabricated project readiness or simulator preview. |
| USB Manager | Exact-device selection, real Ford utility download, package-specific exFAT / FAT32 checks and native erase confirmation, copy, byte verification, flush/eject, automatic returned XML import; manual Ford XML import. |
| My Vehicles | Add/select independent local profiles, official manufacturer lookup, account-gated factory lookup, real settings file import/cache, scan reports and read-only knowledge references. No executable unqualified configuration controls. |
| Backups | Verified imported archives and actual offline file comparison. No simulated vehicle backup, Undo or recovery success. |
| Settings | Optional native login import helper, bundled component verification and support folder. |
| Development | Existing research, software library, separate minimal homebrew test, Qualification Center, build and explicit continuation tools. Useful implementations retained outside ordinary navigation. |
| Standalone Simulator | Shared C engine application simulation, deterministic vehicle/APIM-only fixtures, ARM Linux lab; reference23188 static library. Simulated gauges, transactions/recovery and faults are labeled simulation. |
| Unavailable runtime modes | Licensed compatible ARM32 QNX SDK/runtime/board model and factory execution permission remain prerequisites. No actual factory GUI or FMods execution claimed. |
| Production target | Six-menu portable C99 application and shared offline/protocol/safety/storage/transaction engines. Live hardware hooks and consequential operations remain denied until qualified. |

Regression additions cover authentic Ford layout, hashes, competing entry protection,
path rejection, real temporary-filesystem copy/import/duplicate handling, wrong
vehicle, XML injection, early entry evidence and missing optional utilities. Existing
legacy safety/bootstrap tests remain explicitly bound to retained legacy source.
Final native acceptance is recorded separately; source or test presence is not UI
acceptance. All prior physical limitations remain.

---

# Implementation audit — architectural consolidation

Baseline independently verified: `2859fa8` on `codex/discovery-foundation`;
working tree clean, previous source-bound qualification hashes match, installed
Manager engine matches repository source. No discovery handoff was present.

| Question | Finding at baseline |
|---|---|
| Native Manager? | Yes. `manager/Sources/SyncScanManager` is SwiftUI/AppKit; lifecycle, selection, progress, native dialogs and window management are Swift. `ManagerShared` uses Disk Arbitration and native Process/JSON IPC. |
| Python role? | Bundled isolated CPython executes `tools/manager_worker.py`: SQLite profiles/history/plans, diskutil inventory/guards, package generation, archival/import, As-Built comparison, replay and handoff. It is substantial backend orchestration, not the GUI. |
| Browser/server dependency? | Ordinary Manager operation has neither HTTP nor a browser GUI. Emulator screen launches a loopback Python server with JavaScript/HTML/CSS in WKWebView. That is the simulator rendering layer only. |
| Shared code? | C99 protocol, PID/DTC/ISO-TP/ELM, safety and transport code is real and called by ctypes. Simulator application state, synthetic responses and transaction lifecycle are mostly Python; this is a material sharing gap. |
| Separate SYNC application? | None at baseline. A portable library and QNX toolchain stub exist, but no application entry point, application target or target rendering/platform interface. |
| Simulator independence? | Existing CLI/web simulator can run separately; no dedicated native simulator app/product package or shared production application state yet. |
| Bundled dependencies? | Pinned Apple Silicon CPython, standard-library dependencies/license notices, C dylib, worker sources, definitions, web assets and embedded native login helper. No pip packages needed at runtime. |
| Host dependencies? | macOS frameworks, diskutil/ioreg/sync, optional administrator authorization; supported Codex CLI is external and only used on explicit continuation. Engineering build requires Xcode/Swift/clang, host Python, and CMake/Node for full checks. QEMU is optional; QNX compiler/image is absent. |
| Reproducibility? | All independently authored baseline sources/build scripts are committed. The build downloads hash-pinned third-party CPython runtime/licensing artifacts; it is not an offline or bit-for-bit reproducible build, and does not rebuild Apple SDKs/CPython from their source. No Owner Python installation is required by the app. |
| Installed app? | `/Applications/SyncScan Manager.app`; ad-hoc signature/dependency checks pass in the baseline receipt. Not notarized or a qualified QNX binary. |
| Git ownership/synchronization? | Canonical origin is `git@github.com:rconescu/SyncScan.git`. Live read access succeeded; only `main` at initial `bce1f2c` was advertised. `3339586`, `8a3d888` and `2859fa8` were local only. No private vehicle data, OS image or compiled binary is tracked. |

## Consolidation decision

Preserve the working native Manager and host utilities. Add a portable C99
application/state engine and versioned definition/compatibility contracts, a
distinct `apps/syncscan` executable and platform interfaces. Route the simulator
through that same engine and a virtual vehicle transport; retain the tested web
rendering and Python archival/storage layers. Add independently buildable GUI
and headless simulator products. Native QNX rendering/ABI and live adapters
remain discovery-gated, with physical operations denied independently of data.

The completed architecture, build/qualification evidence and remaining scope
are recorded in ARCHITECTURE.md, STATUS.md and checkpoint.json. This audit records
the actual starting point; it does not claim the baseline already had those targets.

## 0.7.1 corrective maintenance (2026-12-03)

Baseline `7cb5f3c` was reproduced in the installed native application. These
findings supersede the old baseline table where product architecture has evolved.

| Reported defect | Root cause / actual observation | Correction / evidence boundary |
|---|---|---|
| Repeated USB banner and disabled preparation | Background reconciliation owned the same busy flag as foreground preparation. `private_root(provider-inbox)` unconditionally chmodded the watched directory, feeding `.attrib` events back into reconciliation. Two Manager processes also shared the coordinator. | Silent coalesced event reconciliation, conditional chmod, one UI owner per support directory. Main action progress is independent. |
| macOS sees USB, Manager stays empty/loading | Installed app child `diskutil info disk12` timed out. A process sample stopped in DiskManagement's raw-device low-level-format probe (`__open`). The terminal query succeeded. No specific permission denial was established. | A small bundled Swift Disk Arbitration/IOKit metadata helper avoids opening raw media merely to enumerate whole disks. Partition `diskutil` metadata retains bootability and APFS protection. Timeout/error propagation is explicit. |
| Physical copy stalls | After enumeration was repaired, the actual GUI-launched worker blocked in `os_mkdir` at staging creation. No package was created. An exact-volume native file-access grant allowed the same preparation to complete. The specific kernel/TCC cause was not independently established. | Native exact-root access panel, Cancel/retry and volume identity checks; no global privacy-setting change. Actual FAT32 USB copy/hash/flush/eject passed. Owned-worker deadlines and parent lifetime prevent indefinite preparation/orphans. |
| Erase confirmation | Previous NSAlert lacked a separate affirmative acknowledgement and full inventory. | Native sheet shows device/model/vendor/capacity/disk/bus/partitions/current and intended filesystems. Acknowledgement starts unchecked; Cancel is explicit; changed identity invalidates the plan. Compatible-media review cannot erase. |
| Sidebar / duplicate emulator | Fourteen top-level areas included an embedded view using the same SimulatorSession as the standalone app. | Five areas. Embedded view removed; launch standalone simulator. Research and deployment remain available under Vehicles, USB Manager and Development. |
| Simulator usability | Application mode actually launched and rendered shared-engine menus during reproduction. Three orphan worker processes existed; old stop path did not reap children. ARM Linux evidence was presented under a QNX heading. | Owned lifetime pipe, restored signal handling, bounded shutdown/reaping and startup timeout. Separate Application Simulator, ARM Linux Lab, unavailable QNX Lab and Digital Twin. No invented startup-crash diagnosis. |
| APIM prerequisites | Previous entry established storage and utility availability but did not qualify Installer version/operational status. Jailbreak/Tools markers do not establish a live Installer. | Default package 0.5.2 performs only bounded prerequisite reporting and refuses comprehensive collection. A versioned liveness contract remains missing. Retained collector 0.5.1 and legacy import are preserved but not authorized by the new entry. |

Native acceptance also found scroll position carrying into another functional
area and stale readiness after media returned. Navigation now resets scroll only
for deliberate section/tab changes; returning media clears the previous Ready
card. An intermediate worker-lifetime implementation caused CPython's buffered
stdin shutdown failure. Replacing the background buffered read with raw owned-pipe
reads fixed it; both normal exit with an open parent pipe and parent disappearance
have executable regression coverage. These intermediate builds were replaced
before the successful final physical preparation.

The final installed 0.7.1(9) build additionally repeated native cancellation,
unchecked reauthorization, actual MBR/FAT32 image formatting, copy, verification,
flush and detach after the physical test. These remain separate qualifications.
Linux CI then exposed an `EINVAL` from the test adapter's Darwin `confstr`
query. Its portability fallback now also catches `OSError`, with a regression
vector. This qualification-only follow-up does not change the macOS physical
preparation implementation. The installed build9 at that checkpoint is reproducible from
`38d6788`; CI on `ac172d8` passed Linux, macOS and actual ARM execution.

A subsequent final native check reproduced a second Simulator defect: an
interrupted isolated installation remained durable and correctly blocked new
mutations after restart, but `AssuranceSimulation.last_install` was only in
memory. Test Independent Recovery consequently reported no transaction, while
Configuration read-back lacked an installation adapter. Recovery now resolves
the authenticated original transaction and any interrupted recovery chain from
the existing shared journal. It binds target, firmware, module and resources;
unrelated pending work and ambiguous records cannot be used. Restoration remains
an explicit, Park-gated action with the existing current-state and health checks.
History is preserved. Cleanup recovery takes precedence over an older completed
installation. Regression tests reproduce restart, interrupted restoration,
profile mismatch, idempotency and cleanup precedence.

The Simulator now labels an indeterminate installation as requiring recovery and
replaces stale error text only after verified isolated completion. Configuration
read-back directs installation failures to Storage Manager. Manager's Ready
instructions also no longer refer to a completion screen that prerequisite audit
0.5.2 cannot promise; generic FMods Done is explicitly not safe-removal proof.
These final corrections require build10. The physical USB preparation receipt
remains build9 evidence; the disk executor and actual packaged USB bytes are
unchanged. Final build10 native and owned-image acceptance is recorded separately.

### Reachable functionality inventory

All UI groups below were inspected in source. Native acceptance outcomes are
recorded separately in the corrective qualification receipt; source presence is
not execution evidence. No physical vehicle operation is qualified.

| Product / location | User actions | Implementation, dependencies and current disposition |
|---|---|---|
| Manager / Home | Open USB Manager; open standalone Simulator | Native navigation and installed-app launcher; useful. No embedded emulator or routine scanning status. |
| USB / Discovery | Choose vehicle/device; prepare; review/cancel erase | Native state and confirmation, JSON worker, DA/IOKit, guarded diskutil, staged hashes/flush/eject. Non-destructive FAT32 reuse; physical erasure requires Owner action. |
| USB / Returned Results | Automatic import; view report/review; Continue Development | Bounded untrusted-data validation/archive/duplicate handling. Refused prerequisite data stays unverified and cannot populate a current APIM. Explicit CLI continuation only for a validated handoff; no active-session injection. |
| USB / Deployment | Review offline deployment categories, compatibility/storage/recovery plan; verify/repair local build | Working planning/source functions retained. Physical application installation/updates unavailable; no executable vehicle install button. Remote release delivery not established. |
| USB / Recovery Media | Prepare rescue audit or recovery plan | Audit/refusal media only, not a qualified APIM restorer. Exact-device safeguards still apply. |
| Vehicles / Profiles | Add/select profile | Local SQLite model, native forms; no VIN hardcoding. |
| Vehicles / Factory Records | Inspect records/cache; authorize official lookup; import XML/ABT; compare snapshots | Manager-only network providers; account-gated Ford retrieval remains blocked. File import/normalization/comparison is offline. Credentials never entered into conversation. |
| Vehicles / Reports & Storage | Read inventory/reports, inspect storage/recovery and optimization recommendations | Imported metadata and bounded local archives. Unknown storage is displayed as unavailable. Factory removal and audio control remain unavailable. |
| Vehicles / Software & Compatibility | Inspect Twin; build stock/homebrew plan; acquire authorized packages; import package/interrogator; open Syn3 Updater; inspect provenance/fidelity | Host-only providers/cache/static analysis and logical overlays. No downloaded installer execution. Genuine QNX/FMods/factory runtime not established. |
| Knowledge Base | Search/filter; inspect sources/definitions; build research/qualified database; import authorized dataset; compare As-Built | Repository definitions and bounded importers. Candidates cannot authorize physical mutation; zero hardware qualification remains explicit. |
| Recovery / History & Storage | Search/filter history; review recovery eligibility and recommendations | Shared transaction/storage records; no unqualified live Undo or cleanup executor. |
| Recovery / Backups | Compare configurations; open Simulator | Offline comparison and simulated backup history. Live backup transport unavailable. |
| Recovery / Rescue Planning / Activity | Review plan; prepare audit media; inspect events | Consolidated with USB lifecycle; intentionally no unconditional rescue promise. |
| Settings | Optional login import; verify; repair local build; view handoff/continuation log | Native Settings window, SMAppService opt-in, component SHA-256 and signatures. Repair uses a validated local build; updater channel unavailable. Login helper stays opt-in. |
| Development menu | Qualification Center; build portable products; standalone Simulator; handoff | Developer tools moved out of primary sidebar. Host, guest and physical evidence remain distinct. |
| Simulator / Application | Six menus, backup/preview/apply/reconcile, scoped Undo, gauges/layouts, fixture/scenario selection, warning/factory priority, storage faults/recovery, audio fixtures, knowledge, replay/export | WKWebView is the rendering layer; bundled Python and actual shared C production state/policy engine execute. All vehicle values are synthetic. No live interface. |
| Simulator / APIM-only | Stock/homebrew contract model, isolated radio storage/install/recovery tests | No external ECUs; no actual FMods or factory software execution. Unavailable vehicle services fail explicitly. |
| Simulator / ARM Linux Lab | Inspect evidence; run bounded ARM guest qualification; resource selection | Genuine ARM Linux/QEMU and production executable, on demand. Not QNX. |
| Simulator / QNX / Twin | Explain missing QNX entitlement; view replication manifests and evidence | QNX unavailable; Twin is a manifest/overlay plan, not bootable APIM emulation. |
| Production SyncScan | Six-menu lifecycle/input interface; storage/history/recovery/diagnostic/audio boundaries; headless simulation options | Portable native C99 plus platform adapters. macOS/ARM Linux reference execution; QNX rendering, physical registration, live diagnostics and writes remain gated. Offline-first. |

### FMods source qualification

The [official FMods FAQ](https://www.fmods.net/community/faqpage) identifies the
Installer daemon and Tools as separate mandatory components and says an update
can remove the daemon. The [official Tools installation source, revision
59cc8dbe](https://github.com/AuRoN89/FMods-Tools/blob/59cc8dbe328b563782a812e5bb5348a7dbdbd3fd/SyncMyMod/autoinstall.sh)
uses `/fs/rwdata/dev/mods_tools.txt`, native `instutility` and the volatile status
surface. Its [version history](https://github.com/AuRoN89/FMods-Tools/blob/59cc8dbe328b563782a812e5bb5348a7dbdbd3fd/README.md)
adds version-dependent integration, including reinstall requirements for newer
Tools. Those facts are insufficient to prove a live compatible Installer from
inside an arbitrary parent shell. No private API, proprietary binary or installer
code was copied or executed. We retain the documented interface references but
make no physical notification claim. Resolving the versioned, corroborated
Installer execution contract is a genuine blocker to comprehensive discovery.

The official SyncDB browser workflow subsequently allowed an **inspection-only**
download of Installer v1.0 (52,079 bytes). Its MD5 matches the published
`c15569cba02e9155c407a339471e77fa`; local SHA-256 is
`9c1e8a54fe51bb0362d6fe717c3627f9d403c2ed0d3f170b9b80ec25b008b03e`.
No installer was run or placed on the Owner USB. The ZIP remains outside Git.
Bounded inert archive inspection identified its 374-byte daemon script,
SHA-256 `5546df34d97214a3d78bf12c1ad66d7928cf639ab56ed6640b1be1bc41f5052a`,
POSIX checksum `974117259`. It monitors USB0 and waits synchronously for the USB
entry, then issues three sync calls. Therefore launcher disappearance alone is
insufficient proof of host completion. No acknowledgement is provided by this
contract. The current gate can record its fixed-path checksum and a filtered
parent descriptor clue, using the documented [QNX 6.6 pidin %o
metadata](https://www.qnx.com/developers/docs/6.6.0_anm11_wf10/com.qnx.doc.neutrino.utilities/topic/p/pidin.html),
without arguments/environment or unrelated descriptor names. These are clues,
not proof that a supported daemon finished its work. Comprehensive collection
and positive safe-removal feedback remain disabled. The source still lacks a
qualified runtime/host-completion contract; this is now a source-specific blocker,
not merely an unavailable download.
