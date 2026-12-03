# Current development status — 2026-12-03

Architecture consolidation establishes three products, preserves the existing
`codex/discovery-foundation` history and turnkey USB workflow, and retains all
original FORScan-parity objectives. Baseline `2859fa8` was independently verified;
audit `7a22956`, shared-engine milestone `9337462` and native packaging milestone
`e76168d` were pushed to origin. The final branding/visual-validation milestone
is identified by the commit containing this status and checkpoint.

## Products and installed artifacts

- **SyncScan Manager 0.3.1** is built and installed at
  `/Applications/SyncScan Manager.app`. SwiftUI/AppKit is the native interface,
  application lifecycle and removable-volume event layer. Bundled Python handles
  disk policy, SQLite, packaging, import/archives, reports, XML and handoff. No
  Python installation or ordinary-operation HTTP server is required by the Owner.
- **SYNC 3 Simulator 0.3.1** is independently built and installed at
  `/Applications/SYNC 3 Simulator.app`, with an independent headless C executable.
  Its native shell shares SimulatorSession/WKWebView with Manager; host Python
  owns storage/presentation boundaries and C99 owns production application state.
- **SyncScan** has a distinct `apps/syncscan` source tree and working portable
  `syncscan_app` executable. It supplies five-menu state, platform render/release
  interfaces and the same diagnostic/application engine. This is a console/view-
  model application skeleton, not a completed QNX touchscreen application.
  QNX graphics/input, target storage and live vehicle adapters remain unqualified.

Canonical source/build locations are in [ARCHITECTURE.md](ARCHITECTURE.md).
`tools/build_products.py --install` is the engineering reproduction entry point;
Manager's native **Build Portable SyncScan and Simulator** action is the Owner UI.
The repository owns all independently authored code. Builds use Apple SDKs and
hash-pinned third-party CPython runtime/license artifacts, not committed binaries.

## Shared logic and fidelity

The C engine owns menu/scenario state, definition-selected virtual ECUs and
HS/MS routes, production ISO-TP/PID/DTC/safety handling, configuration validation,
backup/revision/ticket gates, transaction result/reconciliation state, a synthetic
service procedure and bounded sensor-response records. GUI, headless simulator
and the portable application are compared using complete native snapshots.
Python keeps durable host intents/history, safe XML boundaries, replay envelopes,
archives and versioned data automation. No independent Python PID/scenario/
transaction executor is used for the new core transitions.

Ford/Explorer and a restricted Lincoln fixture demonstrate data-selected modules,
PIDs and configuration masks. They are authored fixtures, not qualified vehicle
support. Machine-readable vehicle/module/firmware and QNX compatibility contracts
are present. Version strings/library names never enable execution.

A paused generic QEMU ARM/CTU dual-CAN model was instantiated and checked through
QMP with no OS image, guest execution, networking or host CAN connection. This is
supporting peripheral research. Matching QNX execution, partial APIM hardware,
full APIM hardware and physical qualification remain separate unachieved levels.
Original OBDLink MX Bluetooth Classic/SPP remains required and unqualified; MX+
is never substituted. Stock deployment research found an AppLink/SDL candidate
subject to Ford permissions; no native third-party signing/distribution channel
has been established. See RESEARCH.md and EMULATION.md.

## Qualification

Source-bound `verification.json` and `manager-verification.json` record passing
120 Python tests, 6 CTest targets, 6 sanitizer targets, 15 browser checks and 4
Swift tests. Both native bundles pass signature/component checks. Packaged C
products pass shared-engine equivalence and isolated bundled-worker tests.
Disk Arbitration tests use disposable images; no Owner USB has been formatted.
The native-packaging commit also passed GitHub Linux/macOS CI, including Swift
tests (run 47099418500).
Later synchronization/CI receipts are recorded as they complete, not inferred.

**Native visual validation passed after the Owner unlocked the Mac.** Manager
0.3.1 was opened from Applications: its original pickup artwork is visible in the
sidebar, bundled verification passes, the build action produces the two portable
products, and work without measured stages uses an indeterminate indicator.
The standalone simulator was launched from Manager, rendered the shared engine,
restarted successfully and displayed gauges. The three-stage synthetic service
was advanced and verified through its native window; the integrated simulator
also rendered and stopped. These are Mac application checks. No QNX binary,
vehicle diagnostic path or actual radio notification is qualified.

Original front-view pickup artwork in `assets/syncscan-truck.svg` supplies both
application/Dock icons, the optional helper icon, Manager vehicle branding and
the simulator logo/favicon. The watermarked reference is not bundled or traced.

## Discovery and next physical action

The Manager collector/package stays at schema 2 / version 0.2.0 and is unchanged
from `2859fa8`. Preparation, result protection, manifests, completed-work progress,
RAM-only gated final notification and automatic import tests pass. The first pass
remains non-mutating system/interface metadata; the original MX stays unplugged.
No physical discovery results or licensed matching QNX SDK/image are present.

With the installed Manager open, insert a spare USB and click
**Prepare Discovery USB**. Approve
erasure only if it identifies the intended spare drive. Follow USB-GUIDE.md in
the parked vehicle, then return the drive with Manager open for automatic import.
The on-radio FMods daemon, graphical progress/final dialog, launcher/storage
release and factory-function coexistence still require that physical pass.
No timed wait or USB light is proof of completion. No re-jailbreak/firmware action
is introduced to bootstrap missing homebrew.

Imported facts remain untrusted private data in Application Support and ignored
`var/manager` handoffs. They update compatibility and the next source-bound native/
MX qualification task without Codex being open. Live scans, native graphics,
selective restoration, real service procedures, target installation/update and
full FORScan parity remain tracked future work, not claimed completed features.
