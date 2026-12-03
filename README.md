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

Insert a spare USB drive and click **Prepare Discovery USB**. Manager handles
storage checks, explicit erasure confirmation if needed, verified package copying
and safe ejection. Returned discovery results import automatically. The app also
includes vehicle profiles, the six-menu touchscreen simulator, offline As-Built
comparison, recording replay, reports, history and development continuation.
Read [the short vehicle guide](docs/USB-GUIDE.md) before the first physical pass.

The Mac workflow is locally tested. SYNC touchscreen feedback uses documented
FMods interfaces and **still needs qualification on the actual APIM**. An existing
FMods Installer is required. The app does not install a jailbreak, flash firmware
or distribute proprietary prerequisites. The first pass inventories metadata;
it does not send native CAN or original OBDLink MX commands.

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

Release 0.5.0 adds native APIM Digital Twin and Knowledge Explorer workflows,
a shared inert package cache, bounded reconstruction inventory and APIM-only
shared-engine tests. See [workflow and fidelity](docs/DIGITAL-TWIN.md) and
[Ford Knowledge Base](docs/SFKB.md). Genuine QNX/factory execution remains blocked.
