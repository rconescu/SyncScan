# Product architecture and shared ownership

The full master directive and turnkey requirements remain the product scope.
[AUDIT.md](AUDIT.md) records the independently verified 2859fa8 baseline.
Consolidation retains the working Manager, collectors, parsers and touchscreen UI.

## Three buildable products

| Product | Source and executable | Technology / boundaries |
|---|---|---|
| A: SyncScan Manager | `manager/Sources/SyncScanManager`, `ManagerShared`, `SyncScanAgent`; installed `/Applications/SyncScan Manager.app` | SwiftUI/AppKit native GUI, lifecycle, dialogs, Disk Arbitration events, SMAppService helper and typed worker orchestration. Bundled Python performs disk policy, SQLite state, packaging, ingestion, reports, XML and development handoff. No HTTP server for ordinary Manager use. |
| B: SYNC 3 Simulator | `manager/Sources/SyncScanSimulator`, `apps/simulator/main.c`, `simulator/web`, `tools/syncscan/model.py`; native app and `syncscan_simulator` headless executable | Independent SwiftUI/WebKit shell, shared SimulatorSession lifecycle, bundled Python loopback presentation/storage and C99 production engine. Both integrated and standalone GUI use the same web assets, engine and host bridge. |
| C: SyncScan | `apps/syncscan/main.c`, `core`, `platforms/portable`, `platforms/qnx`; `syncscan_app` | Portable C99 application entry point, six-menu view model, platform render/release contract and shared diagnostic/application engine. Host console/view-model skeleton is buildable now. QNX graphics/input and live providers are absent and unqualified. |

Manager exposes **Build Portable SyncScan and Simulator** and **Open Standalone
Simulator**. These are native actions; the Owner does not use a build command.
Engineering targets are CMake `syncscan_app`, `syncscan_simulator`, `syncscan`
and `application_tests`, and Swift Package products `SyncScanManager`,
`SyncScanSimulator` and `SyncScanAgent`. `tools/build_products.py --install` builds
portable products and packages/installs both native Mac apps. Each Mac product
can also be built with `tools/build_manager.py --product manager|simulator`.
A real QNX build requires the licensed matching SDK/qcc and measured ABI variant;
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
Manager now includes Storage & Recovery; Radio Enhancements is the sixth native
view-model area. No physical mutation adapter was added.

## Release0.7 production extension

Offline SSPK070 authentication, runtime lifecycle, diagnostic protocol and original-MX
state machines are shared C99 production components. See OFFLINE-DEPLOYMENT.md,
PROTOCOLS.md and OBDLINK.md for exact limits. Manager Qualification Center coordinates
actual ARM/Linux execution and keeps source-bound host, guest, factory and physical
evidence separate. The radio has no internet client or online startup service.
