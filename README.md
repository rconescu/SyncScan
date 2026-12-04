# SyncScan

An independent Ford diagnostic, configuration, service and instrumentation
platform for the factory SYNC 3 touchscreen. Comprehensive vehicle support and
long-term FORScan functional parity remain the objectives. No live diagnostic
transport, configuration write or service procedure is qualified yet.

## Open SyncScan Manager

The native Apple Silicon application is installed at
**`/Applications/SyncScan Manager.app`**. Launch it using Spotlight, Finder or the
Dock. It bundles its Python runtime and native core; the Owner does not install
prerequisites or launch scripts.

Current corrective release: **0.7.1 (10)**. Primary navigation is Home,
USB Manager, Vehicles, Knowledge Base and Recovery; Settings is a native window.
The separate **`/Applications/SYNC 3 Simulator.app`** owns simulation and virtual
lab workflows. Manager can launch it but contains no competing simulator.

Insert a spare USB drive and click **Prepare Discovery USB**. Manager handles
storage checks, explicit erasure confirmation if needed, verified package copying
and safe ejection. Returned discovery results import automatically. Manager also
includes vehicle profiles, offline As-Built comparison, reports, history and
development continuation. The standalone Simulator provides the shared-engine
six-menu touchscreen environment and recording replay.
Read [the short vehicle guide](docs/USB-GUIDE.md) before the first physical pass.

The Mac workflow has native graphical and actual non-erasing USB preparation
evidence. **Discovery package 0.5.2 performs only a bounded prerequisite audit;
comprehensive collection is disabled.** Installer operation/version and
post-script host completion remain unqualified. A generic FMods Done message is
not SyncScan safe-removal proof. No SyncScan touchscreen completion is promised
for this refusal; follow the guide's normal-shutdown contingency. An existing
FMods Installer is required even to execute the entry. Manager does not install
or repair a jailbreak/FMods, flash firmware or distribute proprietary
prerequisites. No native CAN or original OBDLink MX commands are sent.

## Engineering references

- [Current status and remaining work](docs/STATUS.md)
- [Machine-readable checkpoint](docs/checkpoint.json)
- [Original master directive](docs/MASTER-DIRECTIVE.md)
- [Manager design, qualification and requirement coverage](docs/MANAGER.md)
- [Architecture](docs/ARCHITECTURE.md), [safety](docs/SAFETY.md),
  [discovery](docs/DISCOVERY.md), [research](docs/RESEARCH.md)
- [Emulation boundaries](docs/EMULATION.md), [tests](docs/TESTING.md),
  [feature inventory](docs/PARITY.md), [roadmap](docs/ROADMAP.md)

Manager and the standalone SYNC 3 Simulator use native SwiftUI shells in
`manager/`. The portable SyncScan target is in `apps/syncscan/`; the headless
simulator is in `apps/simulator/`. Both execute `core/src/application.c` and the
same diagnostic engine. Host lifecycle/ingestion code remains in
`tools/syncscan/`. `python3 tools/build_products.py --install` is an
engineering build/install entry point, not an Owner setup step. `tools/check.sh`
and `tools/qualify.py` run regression qualification. Legacy scripts, collector,
tests and commits remain preserved; the historical manual guide is superseded.
Private vehicle data and generated artifacts remain in ignored `var/`, `dist/`,
`build/` or Application Support, outside Git. Imported data never enables live I/O.

Storage, transaction/recovery and driving policies are specified in
[STORAGE-RECOVERY.md](docs/STORAGE-RECOVERY.md). Radio Enhancements and Storage
Manager execute shared policy in host fixtures; physical controls remain gated.

APIM Digital Twin and Knowledge Explorer provide logical plans, source-attributed
research, a shared inert package cache and APIM-only shared-engine tests.
See [workflow and fidelity](docs/DIGITAL-TWIN.md) and
[Ford Knowledge Base](docs/SFKB.md). Genuine QNX/factory execution remains blocked.
