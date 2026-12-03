# Current development status — 2026-12-03

Release **0.6.0** advances actual ARM guest execution, native production-core
execution, authorized factory-package acquisition and inert analysis. Baseline
`f082517` (including `f19bf0b` and `a15cbb2`) independently matched origin before
this campaign. Existing history, discovery, security, driving, storage and
recovery protections are preserved. No physical vehicle operation is qualified.

## Products and evidence

| Product | Current implementation |
| --- | --- |
| SyncScan Manager | Native Apple Silicon SwiftUI/AppKit, Disk Arbitration, event-driven USB/provider monitoring, bundled CPython automation and C99 engine. Ordinary operation needs no HTTP server. Installed in `/Applications/SyncScan Manager.app`. |
| SYNC 3 Simulator | Independent native SwiftUI/WebKit shell; Application Simulator, QNX Virtual Lab and APIM Digital Twin modes. Loopback Python/JavaScript presentation is used only for application simulation. Installed in `/Applications/SYNC 3 Simulator.app`. |
| SyncScan | `apps/syncscan/main.c`, shared C99 `core`, portable/QNX platform contracts. Builds and executes on macOS **and actual ARM Linux**. No genuine QNX target compile or execution yet. |

[ARCHITECTURE.md](ARCHITECTURE.md) lists source/build targets;
[EMULATION.md](EMULATION.md) records execution/resource evidence;
[NATIVE-LAB-RESEARCH.md](NATIVE-LAB-RESEARCH.md) records acquisition and analysis.
All original Ford/Lincoln, FORScan parity, iPhone Hotspot and original OBDLink MX
objectives remain in effect. No MX+ substitution is made.

## Native execution campaign

The on-demand lab acquired pinned official Alpine ARMv7 and Zig artifacts, booted
an actual Cortex-A15 QEMU guest and executed the **production SyncScan target**.
Ten acceptance stages demonstrated ARM arithmetic, verified 16 MiB guest memory,
serial, restricted networking, real ext4/FAT virtual storage, USB hotplug,
installation/update/uninstallation, interrupted activation/repeated recovery,
ENOSPC refusal, snapshots, baseline restoration and orderly process shutdown.
APIM-only production execution exchanged zero external ECU requests. The
unchanged production discovery package correctly refused Linux; this is not QNX
collection qualification. Shared immutable bases and COW overlays avoid repeated
full images. Default: 256 MiB guest RAM/one CPU, 180-second execution deadline,
1 MiB serial ceiling, 4 GiB lab quota and 8 GiB shared cache quota.

Actual source-bound receipt: [native-verification.json](native-verification.json),
with the original under private Manager storage and `var/qa/native-lab-060.json`. The authenticated
private Manager receipt is independent of Codex and rejects edited success flags.
The measured run took 42.356 seconds, guest 20.377 seconds, sampled QEMU peak
RSS 500,383,744 bytes, serial 712 bytes and stored run 79,981,966 bytes.
Pipeline child CPU consumption was 11.892 seconds. These are
host/reference measurements, not physical APIM budgets or worst-case guarantees.

Official Syn3 Updater 3.0.3 completed **Download Only** after explicit Owner
approval. Core SYNC 3.4.20282 (`5U5T-14G381-EK`, 889,838,273 bytes) was verified,
archived outside Git, safely extracted and analyzed. Embedded payload hashes
matched. A QNX6 filesystem was parsed read-only: 78,597 namespace entries,
578 ARM32 little-endian ELF objects, 234 QNX loader references and 182 dependency
names (55 missing from this application image, possibly supplied elsewhere).
Boot strings identify a **TI OMAP5432/Cortex-A15 reference**, correcting the earlier
unsubstantiated i.MX6 assumption. Exact kernel/ABI/physical APIM remain unqualified.
The application image is 1,610,612,736 bytes; inspection uses approximately 2.754 GB.
Certificates/CMS are inspected but signer trust is not established.

Exact SYNC 3.4.21020 core (`5U5T-14G381-ER`, 888,275,167 bytes) was subsequently
acquired and verified through the same official Download Only workflow. Navigation,
voice and Gracenote payloads were excluded. This historical software reference
is separate from each vehicle's current discovery inventory. Its 1,610,612,736-byte
QNX6 image yielded 570 ARM32 ELF objects and 54 dependency names missing from
that application image. Combined cache use is 7,382,743,624 bytes under 8 GiB.
No Ford executable, RW Data Cleaner, bootloader or actual FMods component has been run.

Genuine QNX boot/test/SyncScan execution, factory software/graphics and actual
FMods execution remain **blocked**. No full ARM-capable licensed SDP 6.5SP1/6.6
SDK/runtime/BSP entitlement exists; QEMU has no OMAP5432/APIM machine, and
separate off-device factory execution rights are unestablished. Personal APIM
discovery would resolve hardware facts, not these independent licensing/board
blockers. [QNX-ACCESS.md](QNX-ACCESS.md) and the native **Get QNX Access** panel
explain account setup, the free newer QNX 8 learning path and the distinct legacy
vendor request. No account, license agreement or vendor message was submitted.

## Knowledge and private vehicle onboarding

SFKB contains **113 unique normalized PID definitions**, 11 research notes and
22 sources: F-150 22, Explorer 19, Lincoln MKZ 24, Navigator 24 and Focus 24. Zero real
write recipes, conflicts or simulator/hardware/production-qualified real definitions.
The research SQLite is 286,720 bytes/124 records; compact qualified-only SQLite
32,768 bytes/zero definitions. Permitted OBDb scalar adaptations retain CC-BY-SA
attribution. Unlicensed community tables remain references, not copied databases.
Permanent native security/Park policies cannot be overridden by definitions.

Generic Manager onboarding sends an explicitly authorized VIN only to official
NHTSA/Ford destinations and stores originals privately outside Git, mode 0700/0600.
Actual NHTSA decode completed cleanly; selected manufacturer fields were normalized.
The official Motorcraft entry requires account sign-in: **zero factory As-Built
blocks retrieved**. No actual-factory checksum/current-comparison validation is
claimed. [FACTORY-DATA.md](FACTORY-DATA.md) records the supported continuation.
Manufacturer data, factory baseline, older photographic observations, Owner-reported
homebrew and measured current configuration remain distinct. Historical references
are available to Twin comparison without populating unverified QNX/hardware facts.
No VIN, MAC address or private configuration is tracked in Git.

## Discovery and next checkpoint

Storage-protected Manager discovery 0.5/schema 2 remains compatible and ready for
its first physical pass: 24 probes, 18 stages, 1 MiB USB output, 32 KiB/probe,
180 seconds and 64 KiB private RAM. No persistent APIM writes, broad cleanup,
private databases, pairing records, process arguments/environment or binary dumps.
First pass leaves the original OBDLink MX disconnected. FMods status/completion
feedback remains documented and fixture-tested, **not hardware validated**.

Host/sanitizer/browser, installed-native and remote CI receipts are maintained in
`verification.json`, `manager-verification.json` and `checkpoint.json`. They
separate host, ARM/Linux guest, QNX, factory and physical results. No Owner disk
was erased, vehicle modified or downloaded Ford installer executed.

The corrected source passed **356 Python tests, 9 CTest suites, 9 sanitizer suites,
20 browser checks and 11 Swift tests**. Both installed bundles passed component,
signature, worker and shared-engine qualification. Manager is 67,528,527 bytes;
Simulator is 63,578,119 bytes. The current C application state remains 5,832 bytes.
Implementation commits `3d3df2c` and `48327c9` are pushed.
[Linux host, macOS host/Swift and actual ARM guest CI all passed](https://github.com/rconescu/SyncScan/actions/runs/47174347291). The native visual pass checked release 0.6, all three modes, saved
manufacturer/factory/historical boundaries, knowledge counts and APIM-only startup.
