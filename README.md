> Emulator engineering update: Simulator build27 fixes the custom-board loader and USB backend. The internal OMAP-addressed reference now boots free Linux and executes unchanged own ARM/QNX ELF files through an independent compatibility runtime. Genuine QNX/Ford execution remains unavailable; the installed display has no simulation fallback. See [execution evidence](docs/omap5-functional-qualification.json). Both native applications are build27; the Manager update carries the corrected shared-engine boundary.

# SyncScan

An independent Ford diagnostic, configuration, service and instrumentation
platform for the factory SYNC 3 touchscreen. Comprehensive vehicle support and
long-term FORScan functional parity remain the objectives. No live diagnostic
transport, configuration write or service procedure is qualified yet.

Current scan workflow: **USB Manager → Scan vehicle** prepares Ford’s original
Interrogator utility for the reported SYNC3.4.23188 release. It uses exFAT and
requires an exact-device confirmation before erasure. Returned scan files import
automatically. Custom FMods execution and physical radio compatibility remain
unverified. See [USB-GUIDE.md](docs/USB-GUIDE.md) for current instructions.

## Open SyncScan Manager

Launch **`/Applications/SyncScan Manager.app`** through Spotlight, Finder or the
Dock. Current release: **0.8.0 build 26**. The native SwiftUI application bundles
its Python runtime and shared native engine. No prerequisite installation,
Terminal commands or archive extraction are required for ordinary use.

Navigation is **Home, USB Manager, My Vehicles, Backups**, with native Settings.
Select your vehicle and USB, then choose **Prepare Scan USB**. Manager downloads
and verifies the original Ford utility before offering any erase authorization.
Compatible exFAT is reused; other filesystems require an exact-device confirmation.
Returned scan XML imports automatically into private archives and a vehicle report.
Factory settings and current radio settings remain separate; unavailable vehicle
installation, configuration writes and recovery executors are hidden.

The separate **`/Applications/SYNC 3 Simulator.app`** is a minimal native radio
window with an actual guest-display surface and power/USB controls. No compatible
boot environment is available yet: it shows a blank display and a truthful boot
error. Application/vehicle simulations and ARM Linux tests remain internal
engineering tools, never fallback product modes. Genuine QNX and factory screens
have not executed.
SYNC3.4.23188 is the sole retained active application-software reference; proprietary
packages remain outside Git. Radio hardware and actual FMods operation are still
unverified. The separate advanced homebrew entry test is0.5.3; comprehensive custom
collection remains disabled and no jailbreak repair is included.

Read [the current vehicle guide](docs/USB-GUIDE.md) before inserting prepared media
into a vehicle. Mac-side preparation is not physical radio compatibility proof.

## Engineering references

- [Current status and remaining work](docs/STATUS.md)
- [Machine-readable checkpoint](docs/checkpoint.json)
- [Original master directive](docs/MASTER-DIRECTIVE.md)
- [Manager design, qualification and requirement coverage](docs/MANAGER.md)
- [Architecture](docs/ARCHITECTURE.md), [safety](docs/SAFETY.md),
  [discovery](docs/DISCOVERY.md), [research](docs/RESEARCH.md)
- [Emulation boundaries](docs/EMULATION.md), [tests](docs/TESTING.md),
  [feature inventory](docs/PARITY.md), [roadmap](docs/ROADMAP.md)

Manager uses SwiftUI/AppKit and bundled host tools. The lightweight native radio
window uses `manager/Sources/RadioEmulation/` with RFB/QMP guest I/O; it has no
WebKit, Python, synthetic screens or engineering dashboards. Internal harnesses
remain in `manager/Sources/SyncScanEngineeringHarness/`, `apps/simulator/` and
`tools/development/`. The actual target in `apps/syncscan/` and internal tests use
the shared C99 engine. Independent QNX startup and complete executable links are
research targets; runtime execution and native QNX graphics remain unqualified. Host lifecycle/ingestion code remains in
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
