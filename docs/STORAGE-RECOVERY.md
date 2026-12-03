# Storage, transactions, recovery and driving policy — 0.4.0

This incorporates the Owner's 2026-12-03 storage/recovery/driving/radio directive
into the three-product architecture. All original objectives remain. No physical
vehicle modification or recovery qualification occurred in this campaign.
[STORAGE-RESEARCH.md](STORAGE-RESEARCH.md) records sources and unresolved hardware
questions. This specification describes executable host/shared logic and its limits.

## Shared ownership and enforceable boundaries

`core/src/assurance.c` and `core/include/syncscan/assurance.h` own checked partition
budget arithmetic, operating-state decisions, transaction transitions, scoped Undo
eligibility, bounded warning state and audio limits. `application.c` calls these
policies before configuration, synthetic service and audio dispatch; GUI controls
cannot grant exceptions. Both portable native products and the simulator use
this same engine. No physical transport or filesystem mutation adapter exists.
Python `assurance.py` implements the host persistence/filesystem boundary;
`recovery.py` implements isolated version-pointer deployment and Rescue packaging.
`assurance_simulation.py` supplies authored partitions and fault injection, not a
second safety/transaction implementation. SwiftUI presents native Manager reports
and drives preparation through the existing device-identity coordinator.

Physical defaults contain no inferred vehicle identity, measured capacity or Park
state. Target policies must be associated with measured mount/device identity,
filesystem behavior, ABI, hardware/firmware and an evidence-qualified operation.
`data/storage.json` has **no qualified physical reserve or deletion profiles**.
All physical modification routes remain unavailable, regardless of imported names,
version strings, apparent free capacity, simulator success or ownership of tools.

## Partition accounting and bounded storage

Never sum free capacity from different partitions or nested package-image mounts.
A shared checked-uint64 budget includes new expanded files, extraction scratch,
rollback snapshot, journal, filesystem overhead, runtime writes, minimum free
capacity, recovery reserve and compressed staging when internal. Existing files
already occupy measured used space; there is no credit for a proposed deletion.
Every affected writable partition must pass; excess USB space cannot cover a full
internal images partition. Unknown layout/policy, overflow, read-only media or
insufficient peak capacity blocks modification. External staging removes only
the compressed internal-staging term, not extraction or recovery obligations.

Release ceilings and policies are versioned in `data/storage.json`. They are
regression bounds, not measured embedded suitability or Ford recommendations:

- Native state: at most 32 KiB; receive ring: 64 sanitized sensor samples.
- Normal host/runtime diagnostic logs: three files, 32 KiB each. Explicit verbose
  mode expires within 300 seconds. Native process stderr and continuation output
  use the same bounded rotation principles; general APIM logs are never collected.
- Transaction ledger: at most 256 records, 16 KiB initial record, 32 transitions
  each, 3 MiB compact data and 4 MiB serialized envelope. Block new work at capacity;
  never evict unresolved recovery. Host Manager activity has a separate 4096-entry
  bounded informational history; it is not the recovery ledger.
- Simulator trace: 4096 sanitized events; backups: 256; audio presets: eight.
- Discovery: at most 1 MiB output, 32 KiB/probe, 180 seconds, 4+1-second probe
  termination bounds, 2 MiB USB reserve and 64 KiB private RAM-staging ceiling.

`tools/resource_budget.py` measures 12 simulated hours in the native engine,
state allocation, CPU/wall time, process RSS and portable binary sizes. Its receipt
is copied into qualification evidence. Mac app sizes are measured after packaging.
These measurements exclude radio drivers, QNX graphics and real workloads. There
is **no deployable QNX release footprint yet**. Physical installation remains
blocked until its complete installed/extraction/runtime/recovery budget is measured.

Shallow owned-directory metadata inventory is bounded to 128 entries by default,
never recursively scans a factory tree or reads contents, and never treats
apparent size as recoverable space. Cleanup accepts only exact named, hash/identity-
verified, single-link, inactive regular owned temporary files. Symlinks, unknown
files and unresolved recovery resources are protected. Host fixtures measure
before/after capacity, which may differ from apparent bytes or be negative.
Target active-file/ownership determination is still unqualified.

## Discovery sequence and housekeeping authorization

Manager asks for explicit authorization to create/remove only this collection's
own USB/RAM scratch. Both the native JSON boundary and direct Manager API require
that authorization. Formatting retains its separate exact-drive erase consent
and native administrator authorization. Existing result protection still applies.

The launcher first verifies USB capacity, bounded read-only RAM capacity and
a maximum of four retained own notification folders before staging. It refuses
new collection rather than deleting a potentially active dialog or accumulating
unbounded RAM files. Bootstrap refusal writes only a fixed bounded USB failure
record. It pins collection, package and profile IDs in its private RAM folder.
The collector checks the original USB mount/source, rechecks all three IDs,
requires available USB capacity and verifies write accessibility. Before normal
hardware/interface probes it records bounded `df` measurements for fixed internal
paths and filtered filesystem metadata. It repeats capacity measurements without
removing any internal file, then decides whether remaining read-only metadata can
proceed. Missing/unknown/full internal measurements or insufficient private RAM
produce a reduced identity/storage pass with explicit skipped-probe outcomes.
The RAM bootstrap minimum is a bounded collector prerequisite, not a universal
safe free-space threshold for internal installation or normal Ford operation.

Factory logs, dumps, private databases, pairing records and settings are neither
copied nor deleted. The internal cleanup allowlist is empty; the storage receipt
says skipped/unqualified, zero deleted files and zero recovered bytes. Before/after
free-space changes are recorded separately from cleanup savings. The next pass
must establish exact partition/platform rules before optional deletion is offered.

Probe streams go directly to USB through a byte-limited consumer. USB capacity,
mount/source and session IDs are rechecked before each phase/probe and after
probes. An owned collector watchdog enforces the duration ceiling. Failure never
redirects data to persistent internal storage. Checksums cover the storage receipt
and all required result files. The previous positive-completion gate remains:
owned collection children stop, output/checksums finalize, sync succeeds, launcher
and collector exit, and only then does the RAM notifier permit removal. Unknown
or failed USB identity produces failure, never safe-removal success. A maliciously
cloned volume or compromised APIM is outside this non-attested identity model.

Schema 2 / package 0.4.0 adds storage evidence while preserving 0.2.0 and legacy
0.1.0 imports. Manager archives raw results without executing them, normalizes
per-partition before/after observations and exposes them in Storage & Recovery.
Missing filesystem/write/protection facts remain unknown. Symlinks, extra trees,
large files and excessive entries fail bounded parsing; originals remain protected.

## Transaction and Undo contract

The native application requires a trusted journal-sink acknowledgement **before**
changing a simulated configuration, audio setting or synthetic service state.
The callback then records verified/indeterminate outcomes. Failed durable intent
prevents dispatch. Safety is checked again after durable preparation. Production
QNX persistence must implement and qualify this adapter; a caller-supplied receipt
or arbitrary imported data is never a substitute.

The host ledger uses atomic fsync writes and a local HMAC-protected envelope. It
records UUID, time/clock confidence, target/module/hardware/firmware, description,
exact previous and intended scoped values, resources/dependencies, operating
state, authorization, reversibility, recovery reference, state transitions and
health observations. States are preparing, validated, authorized, executing,
verifying, completed, failed, indeterminate, recovering, restored and reconciled.
Reconciled means observed state accepted without another write; it does **not**
mean restoration or establish a known-good boot baseline. HMAC protects locally
authored records on this host; no target trust key is provisioned.

Failures are not retried. Unknown outcomes need operation-specific readback.
Configuration, audio and synthetic-service readback have distinct adapters.
Successful command return cannot alone complete a transaction. Isolated deployment
also checks identity, startup, reboot, communication, readback and new-fault
observations; these are deterministic injected host outcomes, not real module
health. Unresolved records block further mutations and remain recoverable at restart.

Undo restores recorded previous scoped values, not factory defaults. It checks
current target, firmware, dependencies, current scoped values, intervening changes
and previous Undo receipts. Unrelated later changes are preserved. It creates its
own transaction related to the original, and never runs automatically on returning
to Park. Configuration Undo and conditionally reversible fixture audio Undo are
implemented; real service, package and physical Undo are unavailable. Operations
are classified reversible, conditionally reversible, external-recovery-required,
irreversible or unknown. No misleading physical Undo is enabled.

Change History is available from Home, Configuration and Radio Enhancements.
It shows searchable events, original/intended values, status, verification and
advanced records. Manager adds module/operation/outcome filters and transaction
reports. Synthetic histories stay visibly synthetic and local.

## Recovery-first deployment and SyncScan Rescue

Host fixtures use isolated version files, atomic activation metadata, preserved
last-known-good content and integrity-checked authenticated recovery manifests.
A nonempty rollback baseline must have a completed healthy installation receipt;
file integrity alone is insufficient. Restoration verifies target/firmware,
authentication, original transaction, current-state conflicts and baseline hash/
health before changing the pointer. Recovery creates its own durable record.
Repeated insertion verifies the restored state and returns already-restored;
interrupted restoration is reconciled before another deterministic attempt.
Unknown or unrelated requests are refused. All file effects are confined to
private host fixture directories. This is not an installed APIM startup manager.

Manager can create and verify **SyncScan Rescue audit USB** with the normal safe
USB coordinator. Its independent FMods entry point has no SyncScan graphical
application dependency. It only exports a fixed unqualified-restoration receipt
to USB; it cannot disable startup, restore factory files, clear storage or execute
USB-supplied commands. Manager automatically validates/archives that receipt,
retains originals and protects incomplete/unimported sessions. This bounded
non-mutating package exercises the media lifecycle; **actual emergency APIM
restoration is not operational**. GUI-unavailable completion signaling and FMods
execution still need physical qualification. There is no timer-based success.

Before target installation is enabled, qualify independent FMods execution, exact
paths/ABI, known-good baseline, backup/manifest authentication, reserve capacity,
version activation, bounded startup/factory-health watchdog and safe-mode bypass.
Prefer isolated version deployment over replacing factory files. No bootloader,
firmware or protected component changes are introduced. If QNX/USB/FMods cannot
run or eMMC/hardware is damaged, USB Rescue cannot execute; authorized Ford service
or qualified hardware repair/replacement is the deeper recovery path.

## Driving, warnings and radio capabilities

Shared motion enforcement requires an automatic transmission, positively verified
Park, exactly stationary speed, ignition, coherent trusted signals, a monotonic
freshness window and no higher-priority factory interface. Unknown, stale,
contradictory or unavailable gear locks controls. Zero speed or a parking brake
alone never authorizes operations. No manual-transmission exception exists.
The 1500 ms fixture freshness window (hard maximum 2000 ms) is not a measured
Ford signal interval. Actual signal provenance and operational thresholds await
safe hardware qualification.

Configuration/restoration/Undo, active diagnostics, routines, audio, storage,
installation, dashboard editing and developer dispatch use this policy; voltage,
identity, applicability, backup and operation-specific conditions still apply.
Changing gear invalidates pending tickets; every synthetic service work step
rechecks conditions and stops new work on change. A real routine must provide a
qualified safe continuation/abort policy before it can exist. No queued operation
resumes automatically after Park.

Drive selects the saved gauge presentation; Reverse and higher-priority factory
navigation/phone/parking/climate/emergency surfaces require display release.
Only qualified nonintrusive telemetry may remain while driving. The simulator
models this arbitration; actual factory integration is not implemented. Unknown
or stale telemetry is visibly unavailable. Physical diagnostic reads remain disabled.

Warnings are bounded observed-state events, separate from DTCs and conclusions.
The engine deduplicates persistent states, rate limits ordinary notices, prioritizes
higher-severity notices and retains eight events. Driving taps dismiss only the
SyncScan notice: they cannot scan, clear faults, reset modules or suppress factory
warnings. No physical warning signal definition is yet qualified.

Radio Enhancements is the sixth major area. Audio capability descriptors constrain
band count, source, gain, frequency, Q and protection. Fixtures expose three fixed
frequency graphic bands or five parametric bands, USB-only; other source paths
remain unavailable. Controls use 0.01-unit representation, summed-positive-gain
headroom compensation and preserved factory protection/priority. This conservative
mathematical bound is not a speaker/acoustic qualification. All applications and
previous-setting restorations pass shared motion/transaction checks. Eight named
custom presets are bounded; factory-profile selection, flat response, previous
settings and verified factory reset are distinct concepts. No verified physical
factory preset/reset or all-source equalizer is claimed.

## Qualification matrix and next hardware work

| Area | Current executable evidence | Physical dependency |
|---|---|---|
| Storage/cleanup | C budgets, bounded host metadata/cleanup/log tests, reduced/full collector fixtures | Exact partition layout, filesystem/active-file behavior; deletion allowlist remains empty |
| Transactions/Undo | Durable intent callbacks, HMAC/restart/capacity tests, scoped configuration/audio Undo | Qualified QNX persistence and module-specific postconditions |
| Recovery | Isolated version-pointer failures, authentication/conflicts/idempotency, Rescue audit-media preparation/import | Independent FMods execution with GUI unavailable, known-good signed baseline and safe startup path |
| Driving/warnings | Native direct-call lockout, backend/UI tests, Drive dashboard, Reverse yield, dismiss-only warning | Trustworthy gear/speed/ignition and warning definitions; factory arbitration |
| Audio | Capability-bound three/five-band shared-engine fixtures, presets/history/Undo | APIM/ACM/DSP/amplifier identities, authorized interfaces, source-specific routing and bench testing |
| Resources | Native 12-hour accelerated probe, bounded log/journal tests, packaged size receipts | QNX RSS/CPU/storage measurements and long-duration hardware coexistence |

The Owner's next physical step remains the revised metadata discovery pass through
Manager, not cleanup, audio adjustment or recovery testing. No additional physical
vehicle operation is authorized by passing these host tests.
