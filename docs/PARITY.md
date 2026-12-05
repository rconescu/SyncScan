# Product and FORScan parity inventory

Directive-derived product inventory. Not an independently exhaustive per-module FORScan release inventory. No physical capability is qualified.

Canonical data: `data/parity.json`. Regenerate with `python3 tools/feature_inventory.py`.
Evidence paths identify implementation/tests, not an independent hardware receipt.
States apply only to the scope shown in the last column; broader parity stays open.

Allowed states: not researched, documented, implemented, simulator validated, hardware validated, supported with limitations, unsupported, blocked.

## Current product completion

Current product completion plus detailed original requirements below; no overall production-complete claim.

| ID / Product | Required function | Execution evidence | Remaining work / dependencies | Acceptance |
|---|---|---|---|---|
| M01 / Manager | Native consumer application | partial; docs/manager-verification.json | Final installed acceptance repeated for each changed build  | Installed signed app: four navigation sections, Settings, no fabricated production results |
| M02 / Manager | USB detection and identity protection | partial; docs/manager-verification.json | Retain device-specific authorization for each erase  | Actual external USB detected; multiple-device, re-enumeration and protected-disk tests pass |
| M03 / Manager | Ford scan preparation, verification and ejection | partial; docs/manager-verification.json | Physical preparation is not repeated on preserved returned media  | Real files copied/verified/ejected on disposable images; Owner Ford execution and original USB import recorded |
| M04 / Manager | Automatic result recovery and import | partial; docs/manager-verification.json | No additional full Ford scan required  | Original bytes archived, corruption quarantined, correct vehicle matched, duplicates/restart/mount-delay handled |
| M05 / Manager | Independent private vehicle profiles | partial; docs/manager-verification.json | Current settings, CPU and QNX remain unknown Targeted hardware evidence | Real observations preserve provenance and unknowns; Explorer independent; private identifiers excluded from Git |
| M06 / Manager | Factory settings onboarding | partial; docs/verification.json | Actual authenticated Ford retrieval remains unavailable Owner Motorcraft registration/sign-in | Authorized provider, private cache, VIN association, file import/checksum/comparison pass; no invented factory data |
| M07 / Manager | Exact authorized package acquisition and cache | partial; docs/verification.json | Provider-restricted catalogs and factory execution rights remain separate Provider authorization where required | Actual 23188 download/hash/archive analysis and offline reuse; bounded shared cache |
| M08 / Manager | Backups, restore planning and application maintenance | partial; docs/manager-verification.json | Physical radio restore/update is disabled Qualified target executor and independent recovery | Actual host installation backups, archived scans and comparisons work; unavailable radio controls hidden |
| M09 / Manager | Offline deployment and independent data updates | partial; docs/verification.json | Radio trust provisioning and activation remain unavailable Qualified target filesystem, trust provisioning and recovery | Authenticated category/generation/base/vehicle/hardware checks; real virtual USB install/update/rollback |
| M10 / Manager | Durable development continuation | partial; docs/manager-verification.json | No undocumented Codex session control  | Actual imports generate private hardware assessment, Twin and actionable durable handoff |
| S01 / Simulator | Minimal native radio emulator shell | demonstrated; docs/radio-bridge-qualification.json, docs/checkpoint.json | Genuine boot is a separate gate and remains unavailable; minimal native failure UI and actual installed lifecycle accepted Actual suitable operating environment | Native minimal display/power/retry/USB; no mock, browser, dashboard or Linux fallback; blank display and truthful failure |
| S02 / Simulator | Actual guest framebuffer/input/control bridge | demonstrated; docs/omap5-functional-qualification.json, docs/radio-bridge-qualification.json | Guest-generated DISPC/RFB pixels, reset re-execution, real USB device lifecycle and Linux HID event consumption demonstrated. No factory or QNX screen. Compatible factory graphics/runtime/peripherals | Real guest bytes reach native display at native aspect ratio; pointer mapping, virtual USB and owned process cleanup; no synthetic screen |
| S03 / Internal engineering | Actual ARM Linux regression execution (not a consumer mode) | partial; docs/verification.json | Internal engineering only; new OMAP-addressed reference OS execution is separate from existing generic virt lab and is never a consumer fallback. Managed QEMU, Alpine reference and Zig | Actual CPU/memory/serial/network/storage/USB/snapshot, production core and native SDL rendering execute |
| S04 / Simulator | Genuine QNX boot and native execution | blocked; docs/omap5-functional-qualification.json | Independent own-ELF compatibility execution demonstrated, not genuine QNX. Genuine normal OS boot/services and established off-device runtime rights remain unavailable. Freely and lawfully usable matching ARM32 startup/runtime/BSP and hosted interfaces; no vendor acquisition workflow | Boot a lawfully usable guest; execute normal native test and actual SyncScan; record serial/graphics evidence independently of linking |
| S05 / Simulator | Genuine factory SYNC screens | blocked; docs/BINARY-COMPATIBILITY.md | Nested IFS/Qt/kernel inventory inspected; no genuine factory process or screen execution Matching QNX runtime/loader/libraries/services; off-device Ford execution rights; compatible graphics/peripherals | Actual authenticated factory binaries render and accept input; reconstructed UI cannot satisfy this criterion |
| S06 / Manager/internal engineering | APIM Digital Twin and APIM-only mode | partial; docs/manager-verification.json | Plans and measured partitions remain host tools, not an installed Simulator mode or hardware execution Missing APIM hardware/QNX/interfaces and a lawfully usable runtime | Saved 15 package identities and unambiguous capacities; no fabricated ECU inventory in radio-only mode |
| S07 / Simulator | Actual homebrew execution | blocked; docs/AUDIT.md | Only documented contract simulations and inert vendor inspection exist Working authorized QNX environment and qualified FMods components | Actual FMods/native homebrew execution recorded independently of Linux simulation |
| S08 / Simulator | Resource ownership and endurance | partial; docs/verification.json, docs/radio-bridge-qualification.json, docs/omap5-functional-qualification.json | Owned bounded reference execution/shutdown and COW source protection demonstrated. Full-machine migration/live snapshots and factory environment remain unavailable. Actual APIM measurement for physical budgets | Bounded VM/child lifetimes, fixed logs/history, measured memory/CPU/storage and clean shutdown |
| T01 / SyncScan | Portable application and native graphics target | partial; docs/verification.json | QNX graphics compilation and factory integration unavailable Lawfully usable matching runtime/startup and renderer interfaces; verified factory priority/registration adapters | Same core builds/runs on macOS and ARM Linux; QNX compilation/execution separately demonstrated |
| T02 / SyncScan | Home and vehicle state | partial; docs/verification.json | Live vehicle identity/state sources unknown Qualified vehicle identity and fresh motion signal provider | Unavailable data remains unavailable; explicit fixture data never claims a physical connection |
| T03 / SyncScan | Configuration, comparison and scoped planning | partial; docs/verification.json | No physical feature masks or executor are qualified Exact hardware/firmware/current configuration and recovery evidence | Masked plans preserve unrelated bits, validate dependencies/checksums; physical dispatch fails closed |
| T04 / SyncScan | Services | partial; docs/verification.json | Only named virtual indicator procedure executes; real procedures remain descriptive Documented per-module procedures, safety signals and physical qualification | No real service dispatch inferred from a catalog name; failure and read-back verification tested |
| T05 / SyncScan | Diagnostics and original MX protocol | partial; docs/verification.json | No live CAN or Bluetooth SPP connection qualified Validated endpoints, trusted motion state and native/Bluetooth transport | Bounded CAN/ISO-TP/OBD/UDS/MX parsers and timing tests; physical writes/security operations denied |
| T06 / SyncScan | Gauges and driving dashboard | partial; docs/verification.json | Native renderer supports initial fixed gauge page; configurable browser layouts remain simulation Qualified passive/read-only telemetry and factory priority | Stale/unavailable values explicit; Drive forces dashboard; layout edits fail closed; Reverse yields |
| T07 / SyncScan | Radio Enhancements and advanced audio | partial; docs/verification.json | Audio capabilities are simulated; no actual APIM/ACM/DSP adjustment Verified audio routing, APIs, equipment, recovery and protected audio priority | Capability/range/gain/protection/Park checks are shared production logic; unsupported hardware unavailable |
| T08 / SyncScan | Storage protection | partial; docs/verification.json | Physical cleanup/install policies not qualified Verified per-partition writability, reserves, peak installation and recovery footprint | Measured rounded mounts never sum to eMMC size; extraction/rollback/reserve budgets and bounded logs enforced |
| T09 / SyncScan | Durable history, scoped Undo and recovery | partial; docs/verification.json | Radio filesystem adapter and independent rescue path unqualified Target filesystem durability, identity, executor and recovery execution mechanism | Pre-change fsync, bounded integrity records, restart reconciliation, conflict/duplicate Undo prevention; no blind retry |
| T10 / SyncScan | Offline operation | partial; docs/verification.json | Radio credential/trust provisioning not physically established Qualified offline activation on target | No production networking code enabled; ARM network syscall rejection and verified offline data updates |
| T11 / SyncScan | Permanent backend safety and security | partial; docs/verification.json | No hardware signal provider qualified Trusted fresh Park, speed, voltage and factory priority signals | Direct calls/imported definitions cannot enable prohibited operations or bypass motion/identity/recovery guards |
| T12 / SyncScan | Passive warning notifications | partial; docs/verification.json | Actual factory notification and validated warning signal definitions unavailable Qualified warning sources and nonintrusive display adapter | Deduplication/rate limits/dismissal do not invoke scans or suppress factory warnings |
| K01 / Shared | SFKB and useful configuration coverage | partial; docs/verification.json | 316 normalized definitions, including nineteen research configuration fields; zero hardware-qualified operations Corroborated per-platform hardware/firmware definitions and physical validation | Attributed licensed sources, explicit conflicts/applicability/recovery, compact qualified-only deployment |
| K02 / Shared | Comprehensive Ford/Lincoln and FORScan parity | blocked; docs/PARITY.md | Not complete; detailed feature inventory remains open Per-module definitions, protocols, execution qualification and validation across supported vehicles | Evidence for each feature/module/platform; synthetic success and source counts cannot establish parity |
| R01 / Deployment | Independent emergency rescue and first native installation | blocked; docs/verification.json | No physical rescue or radio installation authorized/qualified Working FMods execution, exact target identity, external recovery and verified safe activation | Target-matched authenticated idempotent recovery independent of UI before risky integration is enabled |
| R02 / Deployment | Minimum targeted follow-up | partial; docs/USB-GUIDE.md | Missing CPU/QNX/libraries/FMods liveness and trusted signal information Owner physically available with separate spare USB; no full Ford repeat | Bounded early USB evidence and documented notifications; no cleanup, repair, active requests or persistence |
| R03 / Deployment | Authorized stock radio deployment | blocked; docs/EMULATION.md | Ford Interrogator success does not authorize arbitrary applications Manufacturer-supported application/signing/distribution mechanism | No signature/security bypass, exploit or firmware modification; supported route must meet functional needs |

## Detailed original requirements

## Phase 1 — USB-based system and vehicle discovery

| ID | Feature | State | Scope / limitation |
|---|---|---|---|
| S04-001 | QNX version, build, processor architecture and operating environment. | not researched | No capability claim. |
| S04-002 | APIM hardware and firmware identifiers. | not researched | No capability claim. |
| S04-003 | Available CPU, memory and storage resources. | not researched | No capability claim. |
| S04-004 | Filesystem organization and mount points. | not researched | No capability claim. |
| S04-005 | Available executables, development libraries and shared libraries. | not researched | No capability claim. |
| S04-006 | Graphics frameworks, rendering capabilities and touchscreen interfaces. | not researched | No capability claim. |
| S04-007 | Application startup and integration mechanisms. | not researched | No capability claim. |
| S04-008 | CIP and VIP communication architecture. | not researched | No capability claim. |
| S04-009 | Interprocess communication interfaces. | not researched | No capability claim. |
| S04-010 | CAN drivers and exposed vehicle communication interfaces. | not researched | No capability claim. |
| S04-011 | Bluetooth hardware, drivers, services and supported profiles. | not researched | No capability claim. |
| S04-012 | Bluetooth Classic, SPP and RFCOMM capabilities. | blocked | Original MX needs Classic SPP; installed APIM stack unknown. |
| S04-013 | Wi-Fi connectivity and internet access. | not researched | No capability claim. |
| S04-014 | DNS, HTTP, HTTPS and TLS capabilities. | not researched | No capability claim. |
| S04-015 | USB capabilities. | not researched | No capability claim. |
| S04-016 | Existing diagnostic services and documented interfaces. | not researched | No capability claim. |
| S04-017 | Available recovery mechanisms. | not researched | No capability claim. |
| S04-018 | Existing homebrew application infrastructure. | not researched | No capability claim. |
| S04-019 | HS-CAN1. | not researched | No capability claim. |
| S04-020 | HS-CAN2. | not researched | No capability claim. |
| S04-021 | HS-CAN3. | not researched | No capability claim. |
| S04-022 | MS-CAN. | not researched | No capability claim. |
| S04-023 | ISO 15765-4. | not researched | No capability claim. |
| S04-024 | ISO-TP. | implemented | Receive-side Classical CAN normal addressing only; no flow-control TX. |
| S04-025 | UDS. | implemented | Response classification only; not a complete UDS client. |
| S04-026 | Applicable Ford-specific diagnostic protocols. | not researched | No capability claim. |
| S04-027 | Gateway-routed diagnostics. | not researched | No capability claim. |
| S04-028 | Additional legacy protocols where supported by the adapter and vehicle. | not researched | No capability claim. |
| S04-029 | Physical network connectivity. | not researched | No capability claim. |
| S04-030 | Passive message reception. | not researched | No capability claim. |
| S04-031 | Diagnostic request capability. | not researched | No capability claim. |
| S04-032 | Diagnostic response capability. | not researched | No capability claim. |
| S04-033 | Gateway routing. | not researched | No capability claim. |
| S04-034 | Module accessibility. | not researched | No capability claim. |
| S04-035 | Configuration read capability. | not researched | No capability claim. |
| S04-036 | Configuration write capability established through later authorized validation. | blocked | Separate physical validation required. |
| S04-037 | Service procedure availability. | not researched | No capability claim. |
| S04-038 | Device discovery. | not researched | No capability claim. |
| S04-039 | Pairing. | not researched | No capability claim. |
| S04-040 | Bluetooth Classic connectivity. | not researched | No capability claim. |
| S04-041 | SPP client functionality. | not researched | No capability claim. |
| S04-042 | RFCOMM connections. | not researched | No capability claim. |
| S04-043 | Bidirectional serial communication. | not researched | No capability claim. |
| S04-044 | Adapter identification. | not researched | No capability claim. |
| S04-045 | ELM/STN command compatibility. | implemented | Strict offline ASCII parser and metadata command allowlist; no serial I/O. |
| S04-046 | Supported network selection. | blocked | Do not derive HS-CAN2/3 routing from MX MS-CAN support. |
| S04-047 | Validated read-only vehicle diagnostics. | not researched | No capability claim. |
| S04-048 | Reliable connection recovery. | not researched | No capability claim. |
| S04-049 | Concurrent operation with normal iPhone connectivity where feasible. | not researched | No capability claim. |
| S04-050 | System inventory. | implemented | Metadata subset only; physical run outstanding. |
| S04-051 | Hardware inventory. | not researched | No capability claim. |
| S04-052 | Network topology. | not researched | No capability claim. |
| S04-053 | Available interfaces. | not researched | No capability claim. |
| S04-054 | Bluetooth capability report. | not researched | No capability claim. |
| S04-055 | Diagnostic capability matrix. | not researched | No capability claim. |
| S04-056 | Module inventory where safely obtainable. | not researched | No capability claim. |
| S04-057 | Protocol qualification results. | not researched | No capability claim. |
| S04-058 | Relevant logs. | not researched | No capability claim. |
| S04-059 | Error and limitation reports. | not researched | No capability claim. |
| S04-060 | Structured manifests and integrity checks. | implemented | CRC corruption checks on target, SHA-256 identity on host; not authenticity. |
## Phase 2 — SYNC 3 emulator and development environment

| ID | Feature | State | Scope / limitation |
|---|---|---|---|
| S05-001 | The eight-inch SYNC 3 display resolution and layout. | not researched | No capability claim. |
| S05-002 | Touchscreen interaction. | not researched | No capability claim. |
| S05-003 | Vehicle operating states. | simulator validated | Authored simulation states only. |
| S05-004 | CAN network topology. | not researched | No capability claim. |
| S05-005 | Vehicle modules. | not researched | No capability claim. |
| S05-006 | Diagnostic responses. | not researched | No capability claim. |
| S05-007 | Configuration data. | not researched | No capability claim. |
| S05-008 | Live sensor data. | not researched | No capability claim. |
| S05-009 | Supported service procedures. | not researched | No capability claim. |
| S05-010 | Communication failures. | simulator validated | Simulation scenarios only. |
| S05-011 | Interrupted transactions. | simulator validated | Simulation unknown-outcome state and reconciliation. |
| S05-012 | Adapter disconnects. | simulator validated | Synthetic disconnection; no actual adapter. |
| S05-013 | Ignition transitions. | simulator validated | Simulation scenario transitions only. |
| S05-014 | Low-voltage conditions. | simulator validated | Simulation guard thresholds; not a vehicle specification. |
| S05-015 | Processor architecture. | not researched | No capability claim. |
| S05-016 | Memory layout. | not researched | No capability claim. |
| S05-017 | Storage interfaces. | not researched | No capability claim. |
| S05-018 | Graphics hardware. | not researched | No capability claim. |
| S05-019 | CAN interfaces. | not researched | No capability claim. |
| S05-020 | Bluetooth interfaces. | not researched | No capability claim. |
| S05-021 | CIP/VIP communication. | not researched | No capability claim. |
| S05-022 | Required peripherals and firmware dependencies. | not researched | No capability claim. |
## Phase 3 — Core platform architecture

| ID | Feature | State | Scope / limitation |
|---|---|---|---|
| S06-001 | Vehicle identification. | not researched | No capability claim. |
| S06-002 | Vehicle profiles. | not researched | No capability claim. |
| S06-003 | Diagnostic transports. | not researched | No capability claim. |
| S06-004 | CAN communication. | not researched | No capability claim. |
| S06-005 | Diagnostic protocol handling. | not researched | No capability claim. |
| S06-006 | Module discovery. | not researched | No capability claim. |
| S06-007 | Diagnostic trouble codes. | not researched | No capability claim. |
| S06-008 | Live data and PID definitions. | not researched | No capability claim. |
| S06-009 | Configuration definitions. | not researched | No capability claim. |
| S06-010 | As-Built parsing. | not researched | No capability claim. |
| S06-011 | Configuration transactions. | not researched | No capability claim. |
| S06-012 | Factory service procedures. | not researched | No capability claim. |
| S06-013 | Capability discovery. | not researched | No capability claim. |
| S06-014 | Internet connectivity. | documented | Superseded by0.7 offline radio architecture: Manager owns internet operations. No radio client implemented or active; factory connectivity and original-MX diagnostics unaffected. |
| S06-015 | Factory configuration retrieval. | blocked | No supported direct API established; Owner download and strict offline import available. |
| S06-016 | Local storage. | not researched | No capability claim. |
| S06-017 | Simulation. | not researched | No capability claim. |
| S06-018 | Data recording and replay. | not researched | No capability claim. |
| S06-019 | User interface. | not researched | No capability claim. |
| S06-020 | Safety enforcement. | not researched | No capability claim. |
| S06-021 | Installation and recovery. | not researched | No capability claim. |
## Phase 4 — Native touchscreen user interface

| ID | Feature | State | Scope / limitation |
|---|---|---|---|
| S07-001 | Home. | implemented | Host interaction prototype; native target UI unimplemented. |
| S07-002 | Configuration. | implemented | Host interaction prototype; native target UI unimplemented. |
| S07-003 | Services. | implemented | Host interaction prototype; native target UI unimplemented. |
| S07-004 | Diagnostics. | implemented | Host interaction prototype; native target UI unimplemented. |
| S07-005 | Gauges. | implemented | Host interaction prototype; native target UI unimplemented. |
| S07-006 | Large touchscreen targets. | not researched | No capability claim. |
| S07-007 | Clear typography. | not researched | No capability claim. |
| S07-008 | Minimal navigation depth. | not researched | No capability claim. |
| S07-009 | Responsive interactions. | not researched | No capability claim. |
| S07-010 | Day and night themes. | implemented | Host UI only; browser qualification receipt required. |
| S07-011 | Factory-style presentation. | not researched | No capability claim. |
| S07-012 | Meaningful progress indicators. | not researched | No capability claim. |
| S07-013 | Clear error messages and recovery guidance. | not researched | No capability claim. |
| S07-014 | Plain-English terminology by default. | not researched | No capability claim. |
| S07-015 | Advanced technical information when requested. | not researched | No capability claim. |
| S07-016 | Searchable features and procedures. | not researched | No capability claim. |
| S07-017 | Favorites and frequently used functions. | not researched | No capability claim. |
| S07-018 | Vehicle-aware menus. | not researched | No capability claim. |
| S07-019 | Clear identification of unavailable or unvalidated functionality. | not researched | No capability claim. |
| S07-020 | No unnecessary confirmation dialogs for ordinary navigation. | not researched | No capability claim. |
| S07-021 | Appropriate confirmations for consequential vehicle changes. | not researched | No capability claim. |
## Home menu

| ID | Feature | State | Scope / limitation |
|---|---|---|---|
| S08-001 | Vehicle identity. | not researched | No capability claim. |
| S08-002 | Connection status. | not researched | No capability claim. |
| S08-003 | Active diagnostic transport. | not researched | No capability claim. |
| S08-004 | Ignition status where available. | not researched | No capability claim. |
| S08-005 | Battery voltage. | not researched | No capability claim. |
| S08-006 | Module availability. | not researched | No capability claim. |
| S08-007 | Diagnostic trouble code summary. | not researched | No capability claim. |
| S08-008 | Recent service history. | not researched | No capability claim. |
| S08-009 | Configuration differences. | not researched | No capability claim. |
| S08-010 | Recently used features. | not researched | No capability claim. |
| S08-011 | Favorite gauges. | not researched | No capability claim. |
| S08-012 | Quick access to the four primary functional menus. | not researched | No capability claim. |
## Configuration menu

| ID | Feature | State | Scope / limitation |
|---|---|---|---|
| S09-001 | Automatic module discovery. | not researched | No capability claim. |
| S09-002 | Current configuration retrieval. | not researched | No capability claim. |
| S09-003 | Raw As-Built data. | not researched | No capability claim. |
| S09-004 | Human-readable configuration definitions. | not researched | No capability claim. |
| S09-005 | Factory configuration retrieval. | blocked | No supported direct API established; Owner download and strict offline import available. |
| S09-006 | Module-by-module comparison. | implemented | Strict offline XML block comparison grouped by label module; no feature decoding. |
| S09-007 | Feature-by-feature comparison. | not researched | No capability claim. |
| S09-008 | Searchable configuration options. | implemented | Three synthetic features; no live definitions. |
| S09-009 | Boolean switches. | simulator validated | Synthetic configuration only. |
| S09-010 | Enumerated settings. | simulator validated | Synthetic configuration only. |
| S09-011 | Numeric settings. | simulator validated | Synthetic configuration only. |
| S09-012 | Configuration dependencies. | not researched | No capability claim. |
| S09-013 | Configuration backups. | simulator validated | Simulation backup and integrity only. |
| S09-014 | Selective restoration. | not researched | No capability claim. |
| S09-015 | Historical configuration snapshots. | simulator validated | Simulation backup history only. |
| S09-016 | Configuration import and export. | not researched | No capability claim. |
| S09-017 | Advanced hexadecimal editing with appropriate safeguards. | not researched | No capability claim. |
| S09-018 | Transaction logging and read-back verification. | simulator validated | Simulation journal/reconciliation, not a production vehicle audit store. |
| S09-019 | Hotspot connectivity. | documented | Superseded by0.7 offline radio architecture: Manager owns internet operations. No radio client implemented or active; factory connectivity and original-MX diagnostics unaffected. |
| S09-020 | DNS resolution. | not researched | No capability claim. |
| S09-021 | HTTPS compatibility. | documented | Superseded by0.7 offline radio architecture: Manager owns internet operations. No radio client implemented or active; factory connectivity and original-MX diagnostics unaffected. |
| S09-022 | TLS certificate validation. | not researched | No capability claim. |
| S09-023 | Factory As-Built availability. | not researched | No capability claim. |
| S09-024 | Download integrity. | not researched | No capability claim. |
| S09-025 | VIN association. | not researched | No capability claim. |
| S09-026 | Parsing and caching. | not researched | No capability claim. |
| S09-027 | Offline access to previously downloaded information. | not researched | No capability claim. |
| S09-028 | Factory value. | not researched | No capability claim. |
| S09-029 | Current value. | not researched | No capability claim. |
| S09-030 | Recognized feature description. | not researched | No capability claim. |
| S09-031 | Affected module. | not researched | No capability claim. |
| S09-032 | Whether a difference exists. | not researched | No capability claim. |
| S09-033 | Available restoration options. | not researched | No capability claim. |
| S09-034 | Compatibility and confidence information. | not researched | No capability claim. |
## Services menu

| ID | Feature | State | Scope / limitation |
|---|---|---|---|
| S10-001 | Applicable vehicles. | not researched | No capability claim. |
| S10-002 | Applicable modules. | not researched | No capability claim. |
| S10-003 | Supported firmware revisions. | not researched | No capability claim. |
| S10-004 | Required equipment. | not researched | No capability claim. |
| S10-005 | Required ignition state. | not researched | No capability claim. |
| S10-006 | Required operating conditions. | not researched | No capability claim. |
| S10-007 | Safety prerequisites. | not researched | No capability claim. |
| S10-008 | User instructions. | not researched | No capability claim. |
| S10-009 | Progress reporting. | not researched | No capability claim. |
| S10-010 | Expected responses. | not researched | No capability claim. |
| S10-011 | Completion verification. | not researched | No capability claim. |
| S10-012 | Failure handling. | not researched | No capability claim. |
| S10-013 | Recovery guidance. | not researched | No capability claim. |
| S10-014 | Validation evidence. | not researched | No capability claim. |
| S10-015 | Battery management. | not researched | No capability claim. |
| S10-016 | Maintenance resets. | not researched | No capability claim. |
| S10-017 | Powertrain service procedures. | not researched | No capability claim. |
| S10-018 | Transmission service procedures. | not researched | No capability claim. |
| S10-019 | Module initialization. | not researched | No capability claim. |
| S10-020 | Sensor calibration. | not researched | No capability claim. |
| S10-021 | Manufacturer-supported relearn procedures. | not researched | No capability claim. |
| S10-022 | Body electronics. | not researched | No capability claim. |
| S10-023 | Climate control. | not researched | No capability claim. |
| S10-024 | Other documented Ford factory service functions. | not researched | No capability claim. |
## Diagnostics menu

| ID | Feature | State | Scope / limitation |
|---|---|---|---|
| S11-001 | Full vehicle scans. | not researched | No capability claim. |
| S11-002 | Individual module scans. | not researched | No capability claim. |
| S11-003 | Module identification. | not researched | No capability claim. |
| S11-004 | Module part numbers. | not researched | No capability claim. |
| S11-005 | Firmware and calibration identification. | not researched | No capability claim. |
| S11-006 | Current diagnostic trouble codes. | not researched | No capability claim. |
| S11-007 | Historical and pending diagnostic trouble codes. | not researched | No capability claim. |
| S11-008 | Manufacturer-specific fault code definitions. | not researched | No capability claim. |
| S11-009 | Freeze-frame data. | not researched | No capability claim. |
| S11-010 | Live PID data. | not researched | No capability claim. |
| S11-011 | Supported module self-tests. | not researched | No capability claim. |
| S11-012 | Supported on-demand diagnostic tests. | not researched | No capability claim. |
| S11-013 | Network topology visualization. | not researched | No capability claim. |
| S11-014 | Communication fault identification. | not researched | No capability claim. |
| S11-015 | Diagnostic trouble code clearing with appropriate authorization. | not researched | No capability claim. |
| S11-016 | Diagnostic session logging. | not researched | No capability claim. |
| S11-017 | Historical diagnostic comparisons. | not researched | No capability claim. |
| S11-018 | Exportable diagnostic reports. | not researched | No capability claim. |
## Gauges menu

| ID | Feature | State | Scope / limitation |
|---|---|---|---|
| S12-001 | Analog circular gauges. | simulator validated | Host simulation only: four synthetic PIDs; configurable dashboard definitions and display. No physical PID qualification. |
| S12-002 | Digital numeric gauges. | simulator validated | Host simulation only: four synthetic PIDs; configurable dashboard definitions and display. No physical PID qualification. |
| S12-003 | Horizontal and vertical bar gauges. | simulator validated | Host simulation only: four synthetic PIDs; configurable dashboard definitions and display. No physical PID qualification. |
| S12-004 | Line graphs. | simulator validated | Host simulation only: four synthetic PIDs; configurable dashboard definitions and display. No physical PID qualification. |
| S12-005 | Historical trend graphs. | simulator validated | Host simulation only: four synthetic PIDs; configurable dashboard definitions and display. No physical PID qualification. |
| S12-006 | Minimum and maximum indicators. | simulator validated | Host simulation only: four synthetic PIDs; configurable dashboard definitions and display. No physical PID qualification. |
| S12-007 | Warning thresholds. | simulator validated | Host simulation only: four synthetic PIDs; configurable dashboard definitions and display. No physical PID qualification. |
| S12-008 | Peak-value indicators. | simulator validated | Host simulation only: four synthetic PIDs; configurable dashboard definitions and display. No physical PID qualification. |
| S12-009 | Custom gauge titles. | simulator validated | Host simulation only: four synthetic PIDs; configurable dashboard definitions and display. No physical PID qualification. |
| S12-010 | Configurable units. | simulator validated | Host simulation only: four synthetic PIDs; configurable dashboard definitions and display. No physical PID qualification. |
| S12-011 | Configurable colors and themes. | simulator validated | Host simulation only: four synthetic PIDs; configurable dashboard definitions and display. No physical PID qualification. |
| S12-012 | Configurable ranges. | simulator validated | Host simulation only: four synthetic PIDs; configurable dashboard definitions and display. No physical PID qualification. |
| S12-013 | Configurable gauge sizes. | simulator validated | Host simulation only: four synthetic PIDs; configurable dashboard definitions and display. No physical PID qualification. |
| S12-014 | Multiple dashboard pages. | simulator validated | Host simulation only: four synthetic PIDs; configurable dashboard definitions and display. No physical PID qualification. |
| S12-015 | Drag-and-drop layout editing where appropriate. | supported with limitations | Parked-only touch Move left/right controls implemented. Drag-and-drop is not implemented. |
| S12-016 | Automatic vehicle PID discovery. | not researched | No capability claim. |
| S12-017 | Manufacturer-specific parameters where validated. | not researched | No capability claim. |
| S12-018 | Data recording and export. | not researched | No capability claim. |
| S12-019 | Replay of recorded driving data. | not researched | No capability claim. |
| S12-020 | Engine RPM. | simulator validated | Host simulation only: four synthetic PIDs; configurable dashboard definitions and display. No physical PID qualification. |
| S12-021 | Vehicle speed. | simulator validated | Host simulation only: four synthetic PIDs; configurable dashboard definitions and display. No physical PID qualification. |
| S12-022 | Coolant temperature. | simulator validated | Host simulation only: four synthetic PIDs; configurable dashboard definitions and display. No physical PID qualification. |
| S12-023 | Transmission temperature. | not researched | No capability claim. |
| S12-024 | Engine oil temperature. | not researched | No capability claim. |
| S12-025 | Boost pressure. | not researched | No capability claim. |
| S12-026 | Intake air temperature. | not researched | No capability claim. |
| S12-027 | Battery voltage. | simulator validated | Host simulation only: four synthetic PIDs; configurable dashboard definitions and display. No physical PID qualification. |
| S12-028 | Fuel pressure. | not researched | No capability claim. |
| S12-029 | Fuel economy. | not researched | No capability claim. |
| S12-030 | Engine load. | not researched | No capability claim. |
| S12-031 | Throttle position. | not researched | No capability claim. |
| S12-032 | Individual tire pressure where available. | not researched | No capability claim. |
| S12-033 | Other supported vehicle-specific data. | not researched | No capability claim. |
## Data and vehicle compatibility

| ID | Feature | State | Scope / limitation |
|---|---|---|---|
| S13-001 | Manufacturers and supported vehicle families. | not researched | No capability claim. |
| S13-002 | Model years. | not researched | No capability claim. |
| S13-003 | Vehicle platforms. | not researched | No capability claim. |
| S13-004 | Module families. | not researched | No capability claim. |
| S13-005 | Network assignments. | not researched | No capability claim. |
| S13-006 | Diagnostic addresses. | not researched | No capability claim. |
| S13-007 | Module hardware and firmware compatibility. | not researched | No capability claim. |
| S13-008 | PID definitions. | not researched | No capability claim. |
| S13-009 | Configuration definitions. | not researched | No capability claim. |
| S13-010 | Service procedure definitions. | not researched | No capability claim. |
| S13-011 | Diagnostic trouble code definitions. | not researched | No capability claim. |
| S13-012 | Applicability conditions. | not researched | No capability claim. |
| S13-013 | Validation status. | not researched | No capability claim. |
| S13-014 | Source provenance. | not researched | No capability claim. |
| S13-015 | Licensing information. | not researched | No capability claim. |
| S13-016 | Not researched. | not researched | No capability claim. |
| S13-017 | Documented. | not researched | No capability claim. |
| S13-018 | Implemented. | not researched | No capability claim. |
| S13-019 | Simulator validated. | not researched | No capability claim. |
| S13-020 | Hardware validated. | not researched | No capability claim. |
| S13-021 | Supported with limitations. | not researched | No capability claim. |
| S13-022 | Unsupported. | not researched | No capability claim. |
| S13-023 | Blocked. | not researched | No capability claim. |
## Safety and reliability

| ID | Feature | State | Scope / limitation |
|---|---|---|---|
| S14-001 | Read-only operation by default. | implemented | All live operations are unavailable; no vehicle transport linked. |
| S14-002 | Explicit authorization of consequential operations. | simulator validated | One-use scoped preview for simulation only. |
| S14-003 | Vehicle identity verification. | simulator validated | Synthetic profile/revision binding; no real VIN reading. |
| S14-004 | Module identity verification. | not researched | No capability claim. |
| S14-005 | Firmware applicability checks. | implemented | Guard primitive; no qualified real firmware definitions. |
| S14-006 | Battery voltage qualification. | simulator validated | Synthetic voltage policy only. |
| S14-007 | Vehicle stationary-state verification where required. | simulator validated | Synthetic state only; unknown guard values rejected. |
| S14-008 | Ignition-state requirements. | simulator validated | Synthetic ignition only. |
| S14-009 | Configuration integrity validation. | not researched | No capability claim. |
| S14-010 | Mandatory pre-change backups. | simulator validated | Simulation only. |
| S14-011 | Transaction ordering. | not researched | No capability claim. |
| S14-012 | Communication timeout handling. | not researched | No capability claim. |
| S14-013 | Connection stability checks. | simulator validated | Synthetic timeout/malformed/connected states. |
| S14-014 | Read-back verification. | simulator validated | Simulation only. |
| S14-015 | Post-operation verification. | not researched | No capability claim. |
| S14-016 | Appropriate recovery guidance. | not researched | No capability claim. |
## Installation and recovery

| ID | Feature | State | Scope / limitation |
|---|---|---|---|
| S15-001 | Initial installation package. | not researched | No capability claim. |
| S15-002 | Versioned update packages. | not researched | No capability claim. |
| S15-003 | Installation preflight checks. | not researched | No capability claim. |
| S15-004 | Compatibility verification. | not researched | No capability claim. |
| S15-005 | Package integrity verification. | not researched | No capability claim. |
| S15-006 | Installation logs. | not researched | No capability claim. |
| S15-007 | Uninstallation capability. | not researched | No capability claim. |
| S15-008 | Recovery documentation. | not researched | No capability claim. |
| S15-009 | Safe application rollback where technically supported. | not researched | No capability claim. |
| S15-010 | Preservation of existing homebrew applications and factory functionality. | not researched | No capability claim. |
## Engineering quality

| ID | Feature | State | Scope / limitation |
|---|---|---|---|
| S16-001 | Unit tests. | not researched | No capability claim. |
| S16-002 | Protocol tests. | not researched | No capability claim. |
| S16-003 | Parser tests. | not researched | No capability claim. |
| S16-004 | Vehicle profile tests. | not researched | No capability claim. |
| S16-005 | Configuration validation tests. | not researched | No capability claim. |
| S16-006 | Simulator integration tests. | not researched | No capability claim. |
| S16-007 | UI tests. | not researched | No capability claim. |
| S16-008 | Recorded-data replay tests. | not researched | No capability claim. |
| S16-009 | Malformed response tests. | not researched | No capability claim. |
| S16-010 | Timeout and disconnect tests. | not researched | No capability claim. |
| S16-011 | Low-voltage scenario tests. | not researched | No capability claim. |
| S16-012 | Interrupted transaction tests. | not researched | No capability claim. |
| S16-013 | Installation and uninstallation tests. | not researched | No capability claim. |
| S16-014 | Performance tests. | not researched | No capability claim. |
| S16-015 | Memory and resource utilization tests. | not researched | No capability claim. |
| S16-016 | Regression tests. | not researched | No capability claim. |
## Storage, recovery, driving and Radio Enhancements directive

| ID | Feature | State | Scope / limitation |
|---|---|---|---|
| R24-001 | Per-partition storage inventory, budgets and growth protection | simulator validated | Measured host/fixture policy; physical reserves unknown |
| R24-002 | Discovery storage preflight before comprehensive metadata | simulator validated | USB/RAM-only, zero internal cleanup; APIM execution unqualified |
| R24-003 | Bounded USB-first output, disconnect/session protection and completion | simulator validated | Collector fixtures qualify byte/time/identity bounds; real filesystem behavior pending |
| R24-004 | Targeted factory log and crash cleanup | blocked | No platform-qualified exact deletion rules; private logs never archived |
| R24-005 | Gracenote removal and restoration | documented | Recommendation only; actual installed/recoverable capacity and restore path unknown |
| R24-006 | Northeastern/New England map reduction | documented | Candidate NA package set; exact state coverage/license/non-reformat path unqualified |
| R24-007 | Voice and optional package optimization | documented | Preserve languages/accessibility and factory resources; no executable removal |
| R24-008 | Central durable change transactions and integrity history | simulator validated | Native journal-before-dispatch with fsync/HMAC host adapter; QNX adapter unqualified |
| R24-009 | Scoped Undo to actual previous state and conflict detection | simulator validated | Configuration and conditional audio fixtures only; not factory restoration |
| R24-010 | Change History and Recovery native Manager interface | implemented | Native reports and search/module/type/status filters; physical records absent |
| R24-011 | Recovery-first version activation and independent rollback | simulator validated | Private host version-pointer fixture with healthy baseline, authentication and idempotency |
| R24-012 | SyncScan Rescue USB creation, validation and automatic import | simulator validated | Non-mutating audit media only; physical recovery executor absent |
| R24-013 | Independent APIM startup/application/configuration restoration | blocked | Requires exact target, known-good baseline, authenticated executor and independent physical path |
| R24-014 | Verified fresh Park, speed and factory-priority lockout | simulator validated | Shared native/backend checks; no trusted physical signal sources yet |
| R24-015 | Automatic Drive dashboard and Reverse/factory display handoff | simulator validated | Shared view-model and simulator rendering; real factory UI arbitration absent |
| R24-016 | Passive bounded warning notification and dismiss-only driving tap | simulator validated | Observed fixture warnings separate from DTCs; physical signal definitions unqualified |
| R24-017 | Radio Enhancements sixth primary functional area | implemented | Portable view-model plus simulator interface; native QNX renderer remains discovery gated |
| R24-018 | Capability-driven graphic and parametric EQ, presets and previous settings | simulator validated | Three/five-band USB-only fixtures; actual APIM/ACM/DSP/source routes unqualified |
| R24-019 | All-source advanced audio and factory EQ/reset controls | blocked | No authorized matching programmable API or physical baseline established |
| R24-020 | Bounded native/runtime logs and resource/size regressions | simulator validated | Accelerated 12-hour host native probe and bounds; physical long-duration validation pending |
## APIM Digital Twin and Ford Knowledge Base

| ID | Feature | State | Scope / limitation |
|---|---|---|---|
| TWIN-001 | Native APIM Digital Twin planning and stock/homebrew profiles | implemented | Logical partition overlay; no bootable runtime |
| TWIN-002 | Exact authorized package acquisition and provenance | implemented | Pinned open-source only; vendor authorization remains blocked |
| TWIN-003 | Content-addressed cache/quota/references/resume/GC | implemented | Host-only; no proprietary payloads |
| TWIN-004 | Reconstruction discovery and official interrogator metadata | implemented | 24 bounded probes; physical execution pending |
| TWIN-005 | Genuine matching QNX target execution | blocked | No matching licensed runtime/toolchain; generic paused QEMU probe only |
| TWIN-006 | Factory SYNC and FMods execution | blocked | No actual factory/homebrew target binary executed |
| TWIN-007 | APIM-only headless simulation without external ECUs | simulator validated | Actual shared production C engine and isolated host adapters |
| TWIN-008 | Ford Knowledge Base schema/source registry/offline SQLite | implemented | 6 real PIDs plus6 research notes;0qualifiedconfigurationrecipes |
| TWIN-009 | Authorized ingestion/conflicts/applicability/source diffs | implemented | Candidates quarantined; no imported promotion |
| TWIN-010 | Masked multi-module planning and compact qualified bundles | simulator validated | Synthetic combination fixture only; production catalog empty |
| TWIN-011 | Native Knowledge Explorer and comparison | implemented | Read-only research/index; no physical application |
| TWIN-012 | Immutable backend security enforcement | simulator validated | Unknown/prohibited execution denied across direct/backend/import/recovery paths |
