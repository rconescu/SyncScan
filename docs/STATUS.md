# Current development status — 2026-12-03

Release **0.4.0** extends the preserved three products with storage protection,
durable history/recovery, driving policy and Radio Enhancements. Baseline
`aa2de8c64a67535570e7867c79c118a7e2292b29` independently matched origin before work.
Implementation `ef11518` is committed/pushed and passed [Linux/macOS CI](https://github.com/rconescu/SyncScan/actions/runs/47128772016).
No vehicle operation or Owner USB erase was performed. Original FORScan parity,
iPhone Hotspot and original OBDLink MX objectives remain unchanged.

## Products and architecture

- Manager: native SwiftUI/AppKit, Disk Arbitration and typed bundled Python
  utilities; ordinary operation has no HTTP server. Storage & Recovery adds
  measured inventory, policy/budgets, optimization plans, history filters,
  audio reports and Rescue media workflow.
- Independent Simulator: native SwiftUI/WebKit shell with JavaScript rendering,
  Python persistence and the same production C99 engine; GUI/headless targets.
- SyncScan: buildable portable C99 target with six primary areas including Radio
  Enhancements. Native QNX renderer, physical storage/transport adapters and ABI
  qualification remain pending measured hardware and lawful matching SDK.

Source/build ownership is in ARCHITECTURE.md. Shared `assurance.c` implements
partition budget arithmetic, vehicle-state guards, transition/Undo policy,
warning bounds and audio limits. Native configuration/audio/synthetic-service
execution requires durable pre-change journal acknowledgement. Host adapters use
bounded HMAC/fsync records and isolated version-pointer recovery fixtures.

## Implemented host/simulation behavior

Per-partition install planning accounts for extraction/replacement/rollback,
journal, filesystem/runtime overhead and reserves. Unknown physical profiles deny
modifications. Logs/recordings/presets/journals are bounded; unresolved recovery
is preserved and blocks new mutations. Undo restores previous scoped state,
checks dependencies/intervening changes and creates its own transaction.

Fresh coherent Park plus stationary speed is required at native dispatch, with
ignition, factory priority and operation-specific guards. Unknown/stale/contradictory
gear locks controls. Drive selects Gauges; Reverse and factory priorities yield
the display. Warnings remain observed states, separate from DTCs; a driving tap
only dismisses the SyncScan notice. No physical signals are qualified.

Radio fixtures provide three graphic or five parametric USB-only bands, bounded
headroom/gain/frequency/Q, custom presets and conditional previous-setting Undo.
APIM/ACM/DSP/amplifier interfaces and AM/FM/Bluetooth/CarPlay/Android Auto routes
are unqualified. This is not an all-source factory audio implementation.

## Discovery and recovery limits

Manager package **0.4.0/schema 2** adds storage preflight, bounded USB-first output,
per-partition before/after reports and reduced collection when storage/RAM facts
cannot be established. It pins USB source/mount and all three session IDs. Output
is capped at 1 MiB, each probe at 32 KiB, duration at 180 seconds; private RAM
staging must fit 64 KiB. No internal cleanup is qualified or performed. Previous
0.2.0/schema 2 and legacy imports remain supported.

Rescue audit media uses guarded prepare/verify/flush/eject and automatic receipt
archival independently of the SyncScan GUI. It exports restoration-unavailable
evidence only. Actual startup repair, APIM file/config restoration and automatic
physical rollback are disabled pending exact compatibility, authenticated baseline
and independent executor qualification. USB cannot repair failed eMMC or run if
QNX/USB/FMods cannot start. See STORAGE-RECOVERY.md and STORAGE-RESEARCH.md.

CyanLabs documents RWData cleaning, Gracenote/voice utilities and regional maps;
none is silently installed or removed. Download size is not measured reclaimed
space. Exact New England/NY coverage, smallest licensed regional package set and
safe non-reformat replacement remain unqualified. No proprietary payload acquired.

## Qualification and next action

Current source-bound host receipt passes **173 Python tests, 7 CTest targets,
7 sanitizer targets and 18 browser checks**. Eight Swift tests passed including
bounded native logs and disposable Disk Arbitration images. Both native apps were rebuilt, installed, signature/component checked and
visually validated. Native audio confirmation, cancellation, separate Undo,
Drive dashboard, Reverse priority and simulator restart passed. Manager was left
on Home; optional login importing remains disabled. No vehicle was modified.

Measured Mac bundles: Manager 64,772,023 bytes; Simulator 62,057,935 bytes. Native
state is 5,824 bytes; dynamic portable target plus core is 88,672 bytes. The
accelerated 43,200-tick engine probe used 0.021887 CPU seconds and 1,687,552-byte
child peak RSS on this Mac. These exclude QNX graphics/drivers and do not establish
embedded suitability. Release ceilings, actual package metrics and source hashes
are recorded in qualification receipts; physical installation is still blocked.

When home, open Manager, insert a spare USB and choose **Prepare Discovery USB**.
Authorize only the defined own-scratch housekeeping and, if necessary, exact-drive
erasure. Follow USB-GUIDE.md outdoors in the parked vehicle; original MX remains
unplugged for the metadata pass. Return the USB with Manager running for automatic
import. This first pass must qualify FMods touchscreen/progress/final removal and
storage behavior before any deeper physical procedure is considered.
