# Compatibility matrix

| Item | Current evidence | Supported claim |
|---|---|---|
| Apple Silicon macOS | Host compiler, CMake, Python and QEMU inspected | Host tooling and simulator tested on this Mac |
| 2016 Ford F-150 | Owner-reported reference vehicle; synthetic UI fixture | No physical diagnostic/configuration/service support qualified |
| 2017 Ford Explorer Sport | Owner-reported secondary reference | No physical support qualified |
| Other Ford vehicles | Extensible platform objective | No model-year compatibility assumed |
| Original OBDLink MX Bluetooth | Manufacturer protocol/profile research | Actual adapter identity, APIM SPP and network access unqualified |
| OBDLink MX+ | Different product, outside Owner environment | Never substituted for original MX |
| Native APIM | CANShadow/message-channel source lead | Presence, passive reception and diagnostic TX are distinct unknowns |
| QNX / APIM firmware | Exact installed versions unknown | No target build or runtime compatibility claim |
| FMods USB convention | Official docs and real installer inspected | Collector entry point verified from sources; installed-daemon execution untested |
| iPhone phone + Personal Hotspot | Owner-reported capability | Target phone concurrency, hotspot, DNS/HTTPS/TLS not tested |
| Factory As-Built | Offline strict XML subset with authored fixtures | Byte parsing/comparison only; no checksum/feature/write qualification |

Future knowledge entries must record manufacturer/family/year/platform,
module identity/firmware range, physical network/address, operation, definition
version, source/license and validation evidence. Never promote an entire vehicle
because one PID or one module works. Replacement modules/retrofits need their own
applicability facts. Simulator validation remains visibly separate from hardware.


## Machine-readable contracts

`data/compatibility.json` records supported/partial/unsupported/untested statuses
with explicit scope, candidate QNX ABI families, required runtime capabilities
and separate deployment strategies. `data/application.json` binds authored
profiles to modules, network routes, PIDs and configuration masks. The restricted
Lincoln fixture demonstrates absence of operations without engine changes.
`data/schemas/vehicle-profile.schema.json` defines the physical vehicle/platform/
powertrain/equipment/module-firmware applicability contract. No physical vehicle
profile or native runtime has been qualified by those authored data files.

Manager adds a C-backed compatibility assessment to each development handoff.
Version/library observations select investigation candidates; they do not grant
execution rights. The actual first reference environment will remain private in
Application Support/var until measured and reviewed. Native CAN and original MX
Bluetooth Classic/SPP remain independent; no MX+ claim is substituted.
