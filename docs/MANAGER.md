# Current native product separation

Manager retains Home, USB Manager, My Vehicles and Backups with standard Settings.
The standalone Simulator is now a thin native radio window with no consumer test
modes or dashboards. Manager launches it and does not embed a second emulator.
The former simulation interfaces are internal engineering source, not relocated
consumer controls. Backups' comparison action is explicitly factory-versus-saved
settings; its two native dialogs now name the requested files accurately.

Actual returned USB is protected during this campaign: recognition/import/report
inspection only. No formatting, preparation, ejection or physical radio operation
was authorized or performed. Build/package tests use owned files/images. Existing
private F-150 and Explorer records remain independent and preserved.

---

# SyncScan Manager — current Owner workflow

The native SwiftUI/AppKit application is installed in `/Applications`.
Primary navigation is **Home, USB Manager, My Vehicles, Backups**. Preferences
use macOS Settings. Simulator, software research and qualification tools remain
in the Development menu; Manager has no competing embedded simulator.
Unavailable radio installation, updates and restoration executors are hidden from
ordinary navigation. File comparison/import and verified archives are real host
operations, not vehicle modifications or simulated recovery success.

Select a vehicle and USB in **USB Manager → Scan vehicle**. Manager downloads the
original Ford GB5T-14G386-AD utility privately and builds Ford-only scan media for
documented SYNC3.4.20282–23188 compatibility. Ford scans require MBR/exFAT;
formatting must be acknowledged for the exact device. Existing unimported results,
internal/system/recovery/Time Machine disks and identity changes are protected.
The separate minimal homebrew entry test is an advanced action, not a prerequisite
for this Ford scan, and never repairs or installs FMods.

Returned official scan XML is recognized automatically, securely archived and
checked against a saved vehicle VIN. Current radio configuration is separate from
factory settings and lacks restoration checksums. Reports update the vehicle's
logical Digital Twin and create a private durable continuation file. **Development
→ Continue Development With Scan Results** exposes the existing explicit Codex CLI
action; it does not manipulate an active session and cannot grant vehicle authority.
Private results survive without Codex running. Unknown QNX/graphics/homebrew and
live vehicle capabilities remain unknown until independently qualified.

The optional native login import helper is off unless the Owner enables it.
Ordinary Manager operation has no local HTTP server and requires no Owner Python
installation. Bundled Python performs real disk/file/import orchestration; the
interface and lifecycle remain native Swift. See USB-GUIDE.md for physical
instructions and AUDIT.md for the current control inventory and qualification limits.

---

The material below preserves earlier implementation details; current navigation
and the Ford-first scan workflow above supersede historical homebrew-only steps.

# SyncScan Manager — native companion, 0.7.1

## Product and scope

The turnkey directive supersedes manual USB preparation, archive extraction,
fixed-time completion and manual import. SwiftUI provides the permanent native
Mac interface, not a collection of user-launched shell scripts. A bundled private
JSON worker coordinates storage, transactional state, discovery, ingestion,
As-Built comparison. The standalone Simulator owns simulation. The Simulator HTTP server exists only while an explicit simulation session runs.
Ordinary Manager operation uses process/JSON IPC without a local HTTP server.
See ARCHITECTURE.md for the Swift/Python/C ownership matrix and distinct products.
The original comprehensive Ford,
five-menu native SYNC, gauges, services, configuration, factory comparison and
original OBDLink MX objectives remain tracked in the original directive/parity
inventory. Companion implementation is not full SyncScan vehicle completion.

| Requested area | Implemented behavior | Remaining qualification or implementation |
|---|---|---|
| Native Mac application | SwiftUI sidebar, Home, USB Manager, Vehicles, Knowledge Base, Recovery; native Settings and Development menu; installed in Applications | Broader macOS versions, notarized distribution |
| Prerequisites | Pinned SHA-256 Apple Silicon CPython; licenses; built C core; signed resources; verification and local-build repair | Automatic remote update distribution requires a trusted release channel |
| USB monitoring | Native Disk Arbitration, debounced mount/unmount/property events; optional SMAppService login helper; no permanent polling; actual connected USB recognition demonstrated | Broader device/macOS diversity |
| USB preparation | Identity-bound one-use plan, FAT32 reuse, exact-drive erase sheet, native file-access grant, staged copy, hashes, flush and safe eject demonstrated on actual USB; destructive path demonstrated on owned images | Physical erasure requires Owner confirmation and was not performed |
| Result protection | Refuses overwrite of unknown mod; refuses erasure of unarchived or invalid results; retains earlier own packages under USB history | Corrupt/incomplete archives require review before drive reuse |
| Discovery | Package 0.5.2 prerequisite-audit/refusal; retained inactive 0.5.1 collector and legacy import | Qualified Installer operational/version contract, actual APIM/QNX execution and notification behavior |
| Screen feedback | Retained inactive instutility/popup interface; no GUI promise for prerequisite refusal | Physical graphics/daemon behavior, persistence and factory UI coexistence |
| Automatic import | Checksums/schema limits, no-follow snapshots, content-addressed archives, trusted profile association, duplicate detection, incomplete-data quarantine, restart handoff recovery | No authentic hardware attestation is claimed |
| Development continuation | Application Support and repository var/manager JSON checkpoints; one explicit supported codex exec action with confirmation | No undocumented active-session injection or unattended new agent |
| Simulator | Shared C99 production application in the independently packaged SYNC 3 Simulator; Manager only launches it; profiles, scenarios, replay, backup journal and headless C target | Matching licensed QNX runtime and actual APIM board model absent |
| Deployment lifecycle | Typed catalog and preparation history cover discovery/probes/install/update/definitions/backups/recovery/uninstall/rollback | Vehicle operations unavailable until target ABI, executors, recovery and compatibility are qualified |
| Original MX | Explicit Bluetooth Classic/SPP investigation; next-pass recommendation uses associated prior evidence | Pairing, communication and read-only diagnostic pass need actual measured interfaces and bounded implementation |

## Architecture and disk safeguards

The Swift app verifies bundled component hashes before worker execution. Its
isolated Python subprocess receives structured data over stdin, never imported
commands. Worker actions serialize through an Application Support file lock;
SQLite transactions store plans, profiles, imports, preparations, reviews and
history. The optional helper shares the same state and is disabled by default.
It listens for native storage events and requests notification permission only
when the Owner enables background importing. It does not create a daemon that
polls indefinitely. In-app notices work without notification permission.

Disk selection uses native Disk Arbitration/IOKit whole-disk metadata, diskutil partition property lists and native I/O Registry identity.
Eligibility requires a whole external physical USB disk, writable/ejectable
media, a complete mounted inventory, bounded capacity, stable I/O Registry entry
and device-tree path. Internal/root physical stores, APFS roles, boot/recovery
partitions and Time Machine indicators are protected. Disk images are excluded
from production preparation. Tests may create and format their own disposable
image, never substitute it into the production physical-disk check.

Routine native storage reconciliation is silent and never owns foreground busy/progress. The watched provider inbox is chmodded only when permissions actually need repair. A per-home UI lock prevents competing Manager instances.

Before copying, a native file-access panel opens the already selected USB root.
**Allow USB Access** grants access to that exact volume; it is separate from
erase authorization. Cancellation cannot produce Ready. The volume identity is
checked again and the worker still revalidates the physical disk before copying.
The actual installed worker previously blocked at mkdir without this grant;
the same physical preparation completed after native authorization. No global
Full Disk Access change is required.

Owned JSON workers stop when their native parent closes its lifetime pipe.
One-shot deadlines bound ordinary operations to 120 seconds, preparation to
180 seconds, and explicit package/lab qualification to 1,800 seconds. Timeout is
failure, never proof of readiness. Serialized restart marks abandoned preparation
records interrupted only after obtaining the coordinator lock. Simulator server
shutdown is owned and bounded, with no name-based process termination.

A five-minute plan binds a selected profile to device identity. Formatting needs
both the exact-drive confirmation and macOS's administrator authorization when
required. The narrowly scoped privileged worker rechecks expiry, physical
identity and result protection before unmount; disk identity is checked again
immediately before erase. The normal worker then revalidates and copies without
formatting a second time. No persistent privileged service or password storage
is installed. File-copy interruptions and ejection failure cannot produce Ready.

The standalone Simulator resolves interrupted isolated installation recovery from its authenticated durable journal after restart. Use Storage Manager’s explicit **Test Independent Recovery** action; Configuration read-back cannot restore installation files. History and profile binding remain intact. This is a host simulation executor, not a qualified physical APIM recovery facility.

## Current prerequisite gate

Package 0.5.2 refuses comprehensive collection until a qualified Installer version/liveness contract exists. It records minimal bounded evidence on USB without executing unknown notification tools or staging into internal storage. No physical graphical or safe-removal promise is made for that refusal. See USB-GUIDE.md for the normal-shutdown contingency. The following collector description applies to retained, inactive collector 0.5.1, not the current authorized entry.

## Retained collection and completion

Only SyncScan's scripts enter `/fs/tmpfs/syncscan-<UUID>`; results remain in the
USB package. Native utility availability is recorded, not interpreted as proof
of functioning graphics. instutility reads the documented `/fs/tmpfs/status`
surface. Its exit before collection finalization causes failed outcome. The
fallback popup gives starting/final notices; ongoing status-detail behavior is
not established on physical hardware. Fixed probes have time/byte bounds and
independent errors; all remaining achievable inventory still runs.

The first inventory pass is partial even with all metadata probes passing:
vehicle transports remain unqualified. Required system probes or missing display
prerequisites fail the collection. A complete/partial removal notice is possible
only after probes finish, owned children/watchdogs stop, checksum verification
passes, completion files are finalized, sync succeeds, and launcher+collector
exit. A RAM-only notifier then opens a RAM-only dialog; no USB descriptor or
path is retained. The notifier's bounded process wait produces failure on expiry.
It never treats elapsed time as success. No reboot command is sent.

A returned receipt is evidence about collector finalization, not a hardware
attestation or proof that the user saw a final screen. POSIX cksum detects
accidental corruption. Local SHA-256 archive identities also do not authenticate
an untrusted APIM. Imported strings are escaped for simulator rendering; the
live transport remains disabled independent of imported content.

## FMods research and prerequisite decision

The [FMods getting-started manual](https://syncdb.fmods.net/manuals/getting-started)
is the workflow reference (the site may present an automated-access challenge).
The [Enhanced Camera Control source](https://github.com/Trist0ne/enhanced-camera-control)
provides an inspectable MIT-licensed installer example using instutility and RAM
status, and documents FAT32 and existing FMods Tools prerequisites. It is used as
interface research; its camera patches are not included or executed. The
[Quake SYNC 3 source](https://github.com/bigunclemax/ford_s3_quake_mod) illustrates popup
usage; no unlicensed binary, asset or implementation is copied.

The existing FMods daemon is the bootstrap interpreter; a USB file cannot make a
missing daemon execute itself. Tools utilities and version markers are inspected
once code is running. No independently licensed, version-qualified bootstrap
package has been established for this APIM, so this campaign does not bundle or
automatically install FMods/Custom Apps Loader or re-jailbreak the radio. Custom
Apps Loader is not needed merely to run the documented installer notification
path; it remains a possible future native application host, pending ABI and
compatibility qualification. Native Qt/Photon/Screen libraries are inventoried
before selecting that host. Missing prerequisites remain explicit blockers.

## Durable records and updates

Application Support holds manager.sqlite3, imports/<content-id>, quarantine,
reports, simulator state and development-handoff.json. Original USB data is never
erased automatically. Profile association requires a locally recorded matching
package/collection/profile triple. Unknown data remains unassigned. Both the
foreground app and optional agent can import without Codex. The repository gets
var/manager/development-handoff.json, target-facts.json and development-status.json.
These remain ignored, private inputs and do not overwrite canonical source docs.
The handoff contains OS/ABI, library/interface inventory, qualification matrix,
Bluetooth investigation, emulator requirements and next milestone. The app shows
which follow-up pass is needed; an unimplemented active pass is not offered as
ready. Continue Development invokes the installed supported Codex CLI only on
explicit action, streams status to local logs and does not pretend to control
an already active Codex chat.

Repair/Apply Validated Local Build checks the signature and component manifest
of a known local build, replaces the app with a rollback copy and displays the outcome.
This is local maintenance, not a claim of an available remote release service.
Vehicle maintenance packages remain disabled until their operation-specific
qualification exists. No module programming, vehicle coding or service procedure
is included in companion maintenance.

## Qualification evidence

The current corrective campaign and action inventory are in AUDIT.md. Its native acceptance and disposable/physical media results must be assessed separately from historical tests below. The embedded emulator interface is removed.


Run the preserved host suite plus Manager tests, native Swift tests and installed
bundle smoke checks. The source-bound receipts live in docs/verification.json and
docs/manager-verification.json. Native UI was opened through the installed app:
Home, USB empty-state safety, embedded five-menu simulator and runtime/core
verification were exercised. The optional login item was left disabled, no real
USB was erased, no APIM was contacted and no additional Codex run was started.
Disposable-image FAT32 formatting and native Disk Arbitration insertion/removal
are separately tested. Hardware/GUI acceptance remains pending regardless of
host success. See USB-GUIDE.md for the exact next physical action and recovery.


## Original truck branding

`assets/syncscan-truck.svg` is the canonical, independently drawn front-view
pickup mark, using broad F-150 proportions requested by the Owner. The reference
was a watermarked Etsy image supplied by the Owner; no image pixels, watermark,
Ford badge or traced paths are incorporated. Manager Dock/sidebar/vehicle marks
and simulator branding share that source. Functional navigation/status symbols
retain their meanings. `manager/Icon.swift` renders both app icons and the native
PNG directly from the vector, with distinct Manager/simulator background colors.
The reference bitmap stays only in ignored local QA storage and is not packaged.
Branding does not restrict the vehicle-agnostic engine to an F-150.

## Storage and recovery lifecycle

Native **Recovery → History & Storage** shows imported per-partition before/after facts,
release budgets, optimization recommendations, searchable transaction archives
and audio interface limitations. Missing facts remain unavailable. Discovery asks
for explicit own-scratch housekeeping authorization; no internal deletion is
qualified. **Prepare Rescue Audit USB** uses the same exact-device guards, copy/
verify/flush/eject coordinator and result protection. Its independent package
records restoration-unavailable evidence only. Actual emergency APIM recovery
is blocked pending independent execution, trusted baseline and target adapter
qualification. See STORAGE-RECOVERY.md and STORAGE-RESEARCH.md.

## Digital Twin and Knowledge Explorer (0.5.0)

Native sidebar screens orchestrate exact package planning, shared private cache,
stock/homebrew replication plans, official interrogator metadata import and
source-attributed offline knowledge. Downloaded files never execute on the host.
APIM-only mode in the standalone Simulator runs no external ECU model. See
DIGITAL-TWIN.md for provider authorization, fidelity limits and the Owner workflow.

## Release 0.6 execution and private onboarding

**Emulator** now separates Application Simulator, QNX Virtual Lab and APIM Digital
Twin. The native Lab screen displays authenticated local execution evidence and
runs the real ARM/Linux reference pipeline on explicit request. Entering the mode
does not start a VM. The guest shuts down and its process is reaped before a pass
is reported. Linux production-core execution does not qualify QNX, factory SYNC,
actual FMods or a vehicle-specific APIM. The same screen exists in the standalone
Simulator. **Get QNX Access** explains the account/license steps and supplies a
copyable vendor request without sending it. See [EMULATION.md](EMULATION.md) and
[QNX-ACCESS.md](QNX-ACCESS.md).

The official Syn3 Updater can be opened from Manager. Its supported Download Only
flow acquired the two exact reference application packages during this campaign;
Manager observes completed files in its managed provider inbox through native
filesystem events, verifies/indexes them as untrusted data and performs bounded
inert APPS analysis. Incomplete files are retried on later events; unsupported
analysis preserves an explicit limitation rather than losing the package record.
No download grants execution authority. Direct private CyanLabs API integration
and fully unattended vendor selection remain authorization/integration gaps;
no private credential or Generator Key was extracted. Navigation payloads are not
required for this reference analysis and were excluded.

**Vehicles > Official vehicle records** provides an ephemeral private VIN field,
explicit official-destination authorization, cached manufacturer evidence and
separate factory/historical status. VINs travel through worker stdin and live in
private application-support records, not Git or process arguments. Current
Motorcraft As-Built access requires the Owner-controlled account/form workflow;
a successful NHTSA decode does not mean a factory file has been retrieved.
[FACTORY-DATA.md](FACTORY-DATA.md) documents registration, archival and parser
boundaries. No manual archive extraction, terminal command or vehicle write is
part of onboarding. Authenticated factory download integration cannot be claimed
qualified before account access and an actual supported response are available.
