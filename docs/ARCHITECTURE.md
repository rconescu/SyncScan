# Product architecture and shared ownership

## Evidence-based reassessment (December 2026)

Retain the three products and the shared production engine. Reuse existing
compiler, graphics, firmware-inspection and configuration infrastructure instead
of replacing the working Manager or building another operating-system emulator.
The decisions below supersede historical claims that qcc is the only compiler
path, that the outer APPS filesystem is a complete library inventory, or that an
AppLink emulator is equivalent to executing Ford's factory HMI.

| Component / investigated source | Decision and demonstrated boundary |
|---|---|
| Native C99 engine, protocol/safety/offline/transaction code | Retain. Production code runs in host and ARM Linux tests; no live transport is qualified. Keep platform-specific executors gated. |
| Console target and browser application simulation | Retain as regression/debug interfaces. Adapt the same engine to an upstream SDL2 native frontend; the browser is not the radio renderer and does not execute Ford software. |
| Native graphics/input | Integrate upstream SDL2 2.32.10 (Zlib), using its existing QNX Screen backend rather than creating a graphics framework. Current renderer is demonstrated on macOS and headless ARM Linux. Own-window Screen input/display arbitration still needs target headers, runtime and physical qualification. |
| [SYNC GCC recipe](https://gist.github.com/bigunclemax/7f431fad223232b9c9e59ce0fbef4760), [compiler fork](https://github.com/bigunclemax/gcc/tree/a07570b654eb6e70adaf5af813b73799d94c9df8) | Integrate pinned GNU binutils2.42 and the QNX GCC11.2 port for native Apple Silicon compiler hosting. This is a genuine QNX target compiler route, separate from Linux-musl/Zig. A compiler does not supply QNX headers, CRT, runtime licenses or application execution. The recipe's third-party sysroot was not downloaded because its distribution rights are unestablished. |
| [Quake II wrapper](https://github.com/bigunclemax/ford_s3_quake_mod), [engine](https://github.com/bigunclemax/ford_s3_quake) and its [input library](https://github.com/bigunclemax/ford_s3_inputlib) | Adapt integration findings, not unlicensed wrapper code/art or a game engine. Native EGL/GLES/QNX Screen execution is a concrete precedent. Current engine uses an SDL3-shaped input shim and libhiddi; this does not establish touchscreen support. Engine GPL, SDK/component notices and wrapper rights differ. No untrusted installer or game was executed. |
| [Upstream SDL2 QNX backend](https://github.com/libsdl-org/SDL/blob/release-2.32.10/src/video/qnx/video.c), SYNC-specific SDL fork | Prefer upstream's ordinary application Screen context. The older vehicle fork requests window-manager context/Z-order privileges and is not a safe default for factory interface priority. Do not assume either has been qualified on this radio. |
| [QNX legacy platforms](https://www.qnx.com/download/group.html?programid=64559), [6.6 documentation](https://www.qnx.com/developers/docs/6.6.0.update/), historical OMAP5432/SABRE Lite BSPs | Retain a vendor-authorized SDK/runtime path in parallel. EOL status is confirmed. QNX8 is not a legacy ARM32 entitlement. OMAP5432 reference strings are not an identification of the Owner's board; SABRE Lite is not an APIM model. |
| Existing QNX6 filesystem / ELF inspection | Retain bounds and hash checks. Integrate MIT [qnx-ifs](https://github.com/binwalk-ng/qnx-ifs) 0.2.0 for nested IFS parsing; no custom duplicate parser. Only flat non-executable ELF data and inventories are retained privately; symlinks/devices/startup scripts are not installed or executed. |
| [Ford OSS disclosures](https://corporate.ford.com/about/ford-open-source/) | Use package-specific notices and source offers. The inspected official 23MB disclosures archive contains six model-year PDFs, not a complete QNX SDK or bootable APIM source tree. Three large source archives were indexed with bounded range reads, not indiscriminately downloaded. OSS disclosure is not blanket proprietary runtime permission. |
| Native SwiftUI Manager, Disk Arbitration, strict Ford import | Retain. No rewrite to Avalonia or Python GUI. Our event-driven disk identity/erase protections and damaged-response quarantine remain stronger requirements than upstream examples. Consumer navigation remains Home, USB Manager, My Vehicles, Backups and native Settings. |
| [Syn3 Updater v3](https://github.com/cyanlabs/Syn3Updater/tree/7425ae26d109d8e1fce238a02597ae3fbe6cbc0e) / [native releases](https://cyanlabs.net/applications/syn3updater/) | Retain supported external Download Only/import integration and independent authorized providers. Current .NET10/Avalonia source has arm64 Mac support, GPL3, API authorization and Generator Key requirements. Reuse observed package/Ford XML conventions, not embedded credentials. Do not copy its rounded mount-to-eMMC inference or silently strip corrupt hardware values. GPL does not authorize hosted API access. |
| [FMods ecosystem](https://syncdb.fmods.net/) / [community](https://www.fmods.net/community/) | Retain separate, conservative homebrew entry test and documented installer contracts. Ford Interrogator remains the proven collection path. A previously jailbroken radio is not proof of a live Installer daemon. Private paid/all-rights-reserved applications and CustomAppsLoader-dependent examples are not freely reusable frameworks. No repair or persistent installation is authorized. |
| [SmartDeviceLink Core](https://github.com/smartdevicelink/sdl_core), [Generic HMI](https://github.com/smartdevicelink/generic_hmi), [Manticore](https://github.com/smartdevicelink/manticore) | Keep as a possible separate AppLink integration test tool. BSD3 Core/Generic HMI can test mobile RPC/HMI contracts; neither executes factory Ford screens or grants module access. Manticore provisions cloud services and adds Nomad/Consul/HAProxy; do not adopt it for a local offline radio simulator. Simple DirectMedia Layer (SDL2) is a different project. |
| Historical Ford AppLink Emulator and Technology Development Kit | Official Ford announcements establish their existence. Current authorized download/entitlement has not been demonstrated; do not fetch unofficial SDK mirrors. An AppLink emulator is not full APIM emulation. A TDK/bench APIM is an optional hardware-in-the-loop path, not a substitute claimed as software emulation; no equipment purchase or wiring experiment is authorized. |
| [APIM As-Built decoder](https://github.com/consp/apim-asbuilt-decode/tree/32ac8742d10e8cc587224b87ebd629d288c2e2ee) | Integrate ten explicitly selected GPL3 field definitions with attribution/full license. Parse literal definitions using AST without importing source code. Preserve exact bitmasks/unrelated bits; unknown hardware/firmware/recovery means no physical executable promotion. Security/chime/camera/remote-start fields are excluded. |
| QEMU ARM Linux and APIM Digital Twin | Retain demonstrated guest execution and recorded profile/storage context. Do not replace these with factory-looking web artwork. A twin inventory is not a booted APIM. Existing QEMU lacks an OMAP5432/PASA APIM machine; generic Cortex-A15 execution alone cannot boot the Ford board environment. |

The implementation decisions are tracked in `data/parity.json`'s single completion
matrix. Source pins, licenses, input hashes, build receipts and static reports
remain distinct from physical acceptance. No third-party service receives vehicle
data. Compiler/parser builds run with a private HOME, bounded jobs/output/storage
and a macOS sandbox denying networking and private Manager records.


The full master directive and turnkey requirements remain the product scope.
[AUDIT.md](AUDIT.md) records the independently verified 2859fa8 baseline.
Consolidation retains the working Manager, collectors, parsers and touchscreen UI.

## Three buildable products

| Product | Source and executable | Technology / boundaries |
|---|---|---|
| A: SyncScan Manager | `manager/Sources/SyncScanManager`, `ManagerShared`, `SyncScanAgent`; installed `/Applications/SyncScan Manager.app` | SwiftUI/AppKit native GUI, lifecycle, dialogs, Disk Arbitration events, SMAppService helper and typed worker orchestration. Bundled Python performs disk policy, SQLite state, packaging, ingestion, reports, XML and development handoff. No HTTP server for ordinary Manager use. |
| B: SYNC 3 Simulator | `manager/Sources/SyncScanSimulator`, `apps/simulator/main.c`, `simulator/web`, `tools/syncscan/model.py`; native app and `syncscan_simulator` headless executable | Independent SwiftUI/WebKit shell, shared SimulatorSession lifecycle, bundled Python loopback presentation/storage and C99 production engine. Manager launches the standalone product; it has no competing simulator. The native SDL frontend also calls the same production engine. |
| C: SyncScan | `apps/syncscan/main.c`, `apps/syncscan/native`, `core`, `platforms/portable`, `platforms/native`, `platforms/qnx`; `syncscan_app` / `syncscan_native` | Portable C99 application entry point, six-menu view model, platform render/release contract and shared diagnostic/application engine. Host console and SDL touchscreen builds execute shared production logic. QNX Screen compilation/runtime integration and live providers remain unqualified. |

Manager exposes **Build Portable SyncScan and Simulator** and **Open Standalone
Simulator**. These are native actions; the Owner does not use a build command.
Engineering targets are CMake `syncscan_app`, `syncscan_simulator`, `syncscan`
and `application_tests`, and Swift Package products `SyncScanManager`,
`SyncScanSimulator` and `SyncScanAgent`. `tools/build_products.py --install` builds
portable products and packages/installs both native Mac apps. Each Mac product
can also be built with `tools/build_manager.py --product manager|simulator`.
A full QNX application build requires authorized matching headers/CRT/runtime and either qcc or the verified GNU QNX port;
`cmake/qnx.cmake` rejects a host compiler mislabeled QNX. A compiler macro check
also requires `__QNXNTO__`. A successful Mac build never establishes a QNX result.

## Shared production engine

```text
Manager (SwiftUI) ── JSON worker ── preparation / archives / definitions / handoff
                         │                      │
                         │ launch               │ measured context, data only
                         ▼                      ▼
Simulator native shell / web presentation ── Python persistence boundary
                                                  │ ctypes
                                                  ▼
                shared C99 application / protocol / safety / transport engine
                      ▲                          │
Portable SyncScan entry + platform renderer       ├─ virtual HS/MS ECU provider
                      │                          ├─ native APIM: unavailable
                 QNX adapter contract            └─ original MX: unavailable
```

| Concern | Authority and sharing |
|---|---|
| Menus, scenario state, PID sampling, virtual modules/DTCs | `core/src/application.c`; both C executables and Python simulator call the same functions. Tests compare complete native snapshots across those paths. |
| Transport/protocols/safety | Existing C99 ISO-TP, PID, DTC, UDS classification, ELM parsing, read allowlist and budget remain shared. Live modes fail before any provider dispatch. |
| Configuration transactions | C owns range/applicability validation, backup/revision gating, one-use native ticket, expiration, apply/result state and reconciliation barrier. Python owns the durable pre-send intent, archive digests, opaque UI tokens and history. Target persistence is not yet qualified. |
| Virtual hardware | `platforms/simulation/virtual_vehicle.c` routes definition-selected modules on separate logical HS-CAN/MS-CAN networks. Synthetic ECU responses pass through ISO-TP and production transport/decoder. This is not electrical CAN or accurate APIM timing. |
| Services | A named synthetic indicator-check state machine runs through shared safety and three completed activities. Real service definitions remain unavailable; none is mapped to that synthetic executor. |
| Vehicle/module/PID/configuration definitions | Versioned `data/knowledge.json` and `data/application.json`, validated by `tools/generate_catalog.py`, compile into one native catalog. No handwritten parallel C table. Ford, Explorer and a capability-restricted Lincoln fixture demonstrate definition-driven differences. No real Ford definitions/addresses are asserted. |
| Compatibility | `data/compatibility.json`, C requirement evaluator, and host `compatibility.py` select candidate ABI adapters and expose missing/unqualified capabilities. Imported strings cannot grant transmit permission. Physical vehicle/module/firmware schema lives in `data/schemas`; no physical reference environment is populated yet. |
| As-Built | Host Python retains the strict XML/security/provenance boundary. Raw block validation and byte comparison now call shared C functions. No target XML/TLS implementation or restoration is claimed. |
| Recording/replay | C validates/bounds a 64-sample sensor-response ring; host capture and event replay use the same engine/protocol code. Full raw CAN, VIN and arbitrary request recordings are rejected. Persistent export/history remains host Python. |
| Presentation/storage | SwiftUI is the Manager GUI. JavaScript/CSS are simulator presentation and dashboard editing; Python retains JSON/SQLite, replay-envelope validation and OS-independent host automation. QNX-specific rendering, storage and hardware adapters will be selected from evidence. |

## Compatibility and definition rules

The F-150 is the first physical reference, not engine business logic. A profile's
manufacturer/family/year, module set, network routes, PID set and configuration
mask are data. All native physical operations remain unavailable until vehicle,
module/firmware, interface, operation and runtime evidence is present. Unknown
identity/voltage/capability is not treated as supported. A different profile may
hide configuration options or yield unavailable PIDs without engine code changes.
The initial compiled catalog is deliberately bounded (16 entries per definition
category); wider real coverage needs reviewed definition packs and applicability
matching, not falsely treating the authored fixtures as production vehicle data.

QNX 6.5 armle and armle-v7 are separate ABI candidates, not interchangeable ARM
binaries. Version strings alone do not qualify graphics, native receive/diagnostic
routing, Bluetooth SPP, storage or TLS. Native library/utility names are clues.
Runtime contracts allow separate adapters for graphics, factory display release,
CIP/VIP, storage, native transport and original-MX Bluetooth Classic. None is
implemented by guessing an IPC message or borrowing MX+ specifications.

## Preserved decisions and remaining boundaries

- C99 keeps the application/diagnostic engine independent of modern host runtimes.
  No Python or browser is imposed on the radio; only the host simulator uses them.
- The target platform must release/preempt its display for factory camera/emergency
  behavior. A callback contract is present; physical arbitration is not qualified.
- Transactions do not retry unknown results. A host JSON journal is not a claim of
  power-loss-safe APIM writes; physical storage and executors remain absent.
- Release0.7 supersedes radio-side iPhone Hotspot retrieval. Manager owns online
  retrieval and produces authenticated offline USB data. Historical source and
  requirements remain preserved; no radio client had been implemented. Factory
  phone/Wi-Fi functionality is unaffected. See OFFLINE-ARCHITECTURE.md.
- Installation is separate from application logic. FMods discovery is available;
  native application install/update/rollback remain compatibility-gated. Stock
  deployment research is in RESEARCH.md and does not authorize signature bypasses.
- Full FORScan parity, broad real definitions, native graphics, actual scans/PIDs,
  freeze frames, self-tests, selective restoration and real service executors remain
  tracked objectives. This milestone establishes their shared application host.

## Storage/recovery/driving extension

The shared native assurance engine and host durability adapters are detailed in
[STORAGE-RECOVERY.md](STORAGE-RECOVERY.md), with evidence and platform limits.
Manager retains storage/recovery reports inside My Vehicles/Backups; Radio Enhancements is the sixth native
view-model area. No physical mutation adapter was added.

## Release0.7 production extension

Offline SSPK070 authentication, runtime lifecycle, diagnostic protocol and original-MX
state machines are shared C99 production components. See OFFLINE-DEPLOYMENT.md,
PROTOCOLS.md and OBDLINK.md for exact limits. Manager Qualification Center coordinates
actual ARM/Linux execution and keeps source-bound host, guest, factory and physical
evidence separate. The radio has no internet client or online startup service.

### Precise native input gap

Source inspection of both SDL2.32.10's QNX backend and the inspected SYNC-specific
fork found that their Screen event pumps dispatch **keyboard events only**.
Neither may be described as a ready touchscreen adapter. The native frontend's
SDL finger-event path executes in host/ARM tests, but the missing Screen
multi-touch-to-SDL delivery must be added and compiled against authorized target
headers before a QNX build can claim touch input. QNX's
[6.5SP1 property documentation](https://www.qnx.com/developers/docs/6.5.0SP1.update/com.qnx.doc.screen/topic/screen_8h_1Screen_Property_Types.html)
provides contact ID and source-position properties. A future adapter must scope
events to its own window, validate coordinates/contact lifetimes, handle lost
focus and release ownership for factory interfaces. These are necessary adapter
gaps, not grounds for inventing a new graphical framework or granting window-
manager privileges. No untested Screen event injection is enabled on the radio.

Qt5/QML and its QNX platform plugin are present in the retained Ford images.
They are an alternative existing renderer, but the proprietary AL2 HMI bridge,
CustomAppsLoader access, C++ runtime ABI and redistribution terms are separate
requirements. The current implementation retains a small C/SDL renderer and
reuses upstream software rendering; it does not rebuild Ford's Qt infrastructure
or imply a callable factory-menu integration from library names alone.

### Current homebrew integration evidence

Pinned Quake wrapper source (`9749c9f`) uses a QtQuick2.6 launcher with touch
MouseAreas, a launch-control file and a separate native game process. Its shell
installer registers QML under CustomAppsLoader, edits persistent startup and
uses FMods utilities. Those persistent installation steps are **not** a suitable
first ephemeral SyncScan qualification package and were never executed. The
game's USB-HID input support is separate from factory-touch delivery to an SDL
window. Wrapper licensing remains distinct from the GPL engine and MIT SDK
components; no unlicensed wrapper or assets are incorporated.

The current official CAN Reader listing was attempted through public web access
and a normal browser. Catalog requests returned403 and the rendered listing
showed0applications. No source/build/license evidence or package was obtained,
so its rendering, CAN permissions and integration mechanism remain unverified.
Do not attribute a Qt framework or a qualified CAN path to it without evidence.
SDL2 remains the demonstrated host/ARM frontend, with the QNX Screen touch and
factory-priority gaps explicitly open.
