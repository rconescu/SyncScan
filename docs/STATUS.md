# Current development status — 2026-12-03

Release **0.7.0** implements an offline production architecture. The clean starting
baseline `2fefcdc` and implementation `3d3df2c`/`48327c9` independently matched
origin. Existing commits, three-product architecture, discovery workflow, storage,
recovery, Park/stationary and permanent security policies are preserved.
Final corrected-source qualification is in progress; no physical vehicle capability
is qualified and no vehicle was modified.

## Production and Manager responsibilities

Manager owns VIN/factory retrieval, providers, downloads, knowledge updates,
replication, deployment and recovery preparation. The radio consumes authenticated
USB data and has no ordinary internet dependency. No radio HTTP, Hotspot, DNS or
tethering implementation existed to deactivate; historical requirements remain
preserved and are superseded by [OFFLINE-ARCHITECTURE.md](OFFLINE-ARCHITECTURE.md).
A nonzero radio internet build flag is rejected. Factory Wi-Fi, phone, CarPlay and
Android Auto are unaffected; original-MX diagnostic Bluetooth remains separate.

Manager is native SwiftUI/AppKit with bundled Python/C99. The standalone Simulator
uses SwiftUI/WebKit, host loopback presentation and the same production engine.
The native target is `apps/syncscan/main.c`, shared `core`, and explicit portable
and QNX platform contracts. Both Mac products remain installed in `/Applications`.
The real target executes under ARM Linux. No genuine QNX, factory SYNC, physical
FMods, native APIM rendering or physical transport execution is claimed.

## Implemented engineering

- **Offline deployment:** shared C99 streaming SHA-256/HMAC verifier and SSPK070
  format, independent trust key, exact vehicle/hardware/base/generation binding,
  eight update categories, bounded payloads and integrity/schema/replay rejection.
  Private reference activation journals intent before mutation and supports
  category-only incremental updates, last-known-good restoration and scoped Undo.
  Physical trust provisioning, installation and recovery remain blocked.
- **Application lifecycle:** shared startup/registration/render/release/notification
  hooks, six-menu touch mapping, factory interface priority and bounded preference
  records. Missing native hooks remain unavailable. Saved preferences cannot restore
  authorization, signal freshness or queued consequential operations.
- **Protocols:** Classical CAN11/29-bit codecs, ISO-TP TX/flow control plus existing
  RX, strict OBD/UDS response and DTC/PID/freeze-frame/identity parsing, bounded
  timing/scheduling and fixed endpoint inventory. New client handoff checks Park
  again. No physical dispatcher, arbitrary scan or security/routine request added.
- **Original MX:** C99 prompt/identity/framing/initialization/preset/readback/rate/
  failure state machine, exercised through actual OS pseudo-terminals. MX+ and
  MX Wi-Fi are rejected; physical modes remain unavailable. Bluetooth establishment
  is a distinct unqualified adapter.
- **Factory provider:** private content-addressed/HMAC archives, pinned VIN,
  provenance, explicit checksum profile, stale/clock detection, XML/ABT imports,
  offline comparison and factory bundle data. Configuration exports cannot become
  factory baselines merely because their VIN matches. Actual Owner factory data
  remains account-gated: zero blocks retrieved.
- **Configuration/services:** normalized boolean/enum/numeric field planning,
  masked unrelated-bit preservation, dependencies/conflicts, identity/firmware
  binding, scoped Undo and postcondition/readback checks. Declarative service
  contracts do not infer executable factory operations from procedure names.
- **Qualification Center:** native Manager entry with source-bound host/ARM stages,
  reference resources and explicit QNX/factory/physical blockers. Viewing reports
  does not start a VM. All eight offline package categories have native plans.

Exact APIs, limits and provenance are in [PROTOCOLS.md](PROTOCOLS.md),
[OBDLINK.md](OBDLINK.md), [OFFLINE-DEPLOYMENT.md](OFFLINE-DEPLOYMENT.md),
[FACTORY-DATA.md](FACTORY-DATA.md) and [SFKB.md](SFKB.md).

## Genuine reference analysis and knowledge

The existing exact3.4.20282 and3.4.21020 packages were reused without downloading,
re-extracting or executing proprietary software. Static comparison found569 common
ELF paths,399 byte-identical objects,513 unchanged observed import/export surfaces
and unchanged dependency lists for all569 common paths. Other surfaces differ;
ARM floating-point calling conventions and runtime/service compatibility remain
unqualified. [binary-compatibility.json](binary-compatibility.json) is a sanitized,
source-bound aggregate; detailed symbols remain private. Observed symbols do not
establish operational access.

SFKB now has **297 normalized definitions**:294 read-only PID records and3
manufacturer service-availability references. Separately:18 research notes,
23 sources, zero real configuration write recipes, conflicts or hardware-qualified
records. Research SQLite is708,608 bytes; compact qualified-only SQLite remains
32,768 bytes/zero definitions. Rights and qualification gates remain enforced.
Simulator telemetry carries only a knowledge summary; full research loads on demand.

## Resource and qualification evidence

An initial actual ARM/Linux run completed600.007 seconds,41,024 production ticks,
410 six-menu cycles and zero errors. CPU was36.763 seconds; sampled application
RSS126,976→135,168 bytes; descriptors3→3. The final run additionally measures
threads/children/diagnostic exchange rate and tests watchdog cleanup and corrupt/
wrong-vehicle package rejection. These conservative reference thresholds do not
assert physical APIM limits. Real protocol/MX/runtime/package C suites execute
under the guest's network-syscall guard with its default route/DNS removed.

Cache maintenance verified and shared398 duplicate retained ELF objects, reducing
unique apparent data by131,448,939 bytes. Archives, images, references, VM runs and
private vehicle data were preserved; the8GiB quota was not increased. Allocation
figures are estimates and do not assert exclusive APFS physical block recovery.

Source-bound receipts/checkpoint will record final host/sanitizer/browser/Swift,
ARM and Linux/macOS CI results. The first complete host pass had436 Python tests,
13 native suites,13 sanitizer suites,20 browser checks and11 Swift tests; further
negative-path qualification tests are included in the final run.

## Remaining gates

No licensed matching legacy ARM QNX SDK/runtime/BSP or OMAP5432/APIM emulator is
available. Off-device factory execution rights remain unestablished. Personal APIM
discovery cannot solve those independent authorization/board problems.

Discovery remains ready through Manager, with its existing bounded storage preflight
and USB-first output; no unidentified cleanup or module mutation is enabled. The
first physical pass keeps the original MX disconnected. QNX ABI, graphics,
notification, FMods, storage, gear/speed provenance, audio and live transports still
need actual hardware evidence. Account creation is not a prerequisite for that pass
or for continued independent engineering. No credentials or private VIN data are in Git.
