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
