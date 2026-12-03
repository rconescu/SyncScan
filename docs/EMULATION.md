# Simulation, runtime emulation and hardware qualification

## A — application and vehicle simulator

Implemented on the Mac: deterministic ticks, synthetic modules/topology, OBD PID
payloads decoded by shared C, configuration snapshots/transactions, diagnostic
fixtures, live-value gauges and five primary touch menus. Scenarios cover parked,
driving, low voltage, ignition off, disconnection, timeout, malformed responses,
interrupted writes and read-back mismatch. Sanitized event recording/replay accepts
only scenario changes and bounded ticks; no arbitrary command events are allowed.

The offline receive-replay CLI also accepts sanitized standard sensor payloads;
see [testing](TESTING.md). It is not raw-CAN framing or a live recording adapter.

Fidelity limits: 800 × 480 is provisional; module topology/settings are authored
fixtures, not discoveries from either Owner vehicle. No raw CAN trace ingestion,
factory graphics stack, timing certification, audio/phone/camera arbitration or
executed service routine is reproduced. Saved gauge pages support analog, numeric,
bar and line displays, unit conversion, titles, colors, ranges, thresholds,
widths/order and sampled min/peak indicators. The editor uses touch move controls;
drag-and-drop and actual vehicle PID discovery remain open.

## B — matching QNX runtime

Host inspection found QEMU 10.1.2 for ARM with `sabrelite`, `virt`, `vexpress-a9`
and `vexpress-a15` candidates. `python3 tools/syncscan.py emulation` writes the
current executable/machine receipt to `var/emulation.json`. No licensed matching
QNX SDK/compiler or runtime image has been supplied. A portable production application now builds and runs on the Mac. No QNX
application binary has been built or run. `cmake/qnx.cmake` deliberately requires a licensed compiler via CC;
it does not download a toolchain or substitute Linux ARM binaries.

After discovery, select matching OS release, ABI and C library. Acquire the
corresponding SDK/runtime through legitimate QNX access. A licensed Linux build
VM/container may be needed on Apple Silicon if the SDK has no macOS host tools.
Use TCG for 32-bit ARM guests; do not assume Apple virtualization can execute an
arbitrary older ARM image. Verify a minimal core-test binary before graphics.
A lawful newer x86 QNX guest can exercise portability but cannot establish target
binary compatibility. Images stay outside Git and are never redistributed.

## C — full or partial APIM emulation

No Ford APIM board model has been implemented. i.MX6 is a research candidate, not
an identified Owner processor. Even if discovered, a SABRE Lite model is not an
APIM: boot layout, memory map, proprietary VIP/CIP peripherals, display pipeline,
storage layout and vehicle gateways need separate evidence. FlexCAN availability
does not provide Ford IPC services. We did not attempt to boot an unknown image.

Next independent work after evidence: map discovered devices to QEMU components,
document registers/interrupts from lawful hardware documentation, isolate portable
services and implement a narrowly scoped peripheral only with an executable test
and lawful dependencies. Do not delay Environment A for an unattainable board.

## Hardware-in-the-loop alternative

A future optional bench uses a compatible spare APIM/display/harness, fused current-
limited stable supply, correct ignition/wake signaling, separately isolated CAN
interfaces with listen-only support and a known-good recovery method. Exact pinout,
voltage/current requirements, bus termination and equipment choices depend on the
discovered hardware. No purchase is necessary for the first USB pass and none is
recommended as compatible before that evidence. Physical configuration tests need
an approved module-specific procedure; Bluetooth firmware programming is excluded.


## Consolidation implementation and measured boundary

The standalone `/Applications/SYNC 3 Simulator.app`, Manager's integrated view,
CMake `syncscan_simulator` and `syncscan_app --simulate` execute the same C99
application engine. Tests compare complete native snapshots. Virtual module
routing uses independent logical HS/MS buses, real shared ISO-TP/PID/safety code,
profile-specific capabilities and bounded records. A synthetic indicator-check
procedure demonstrates shared progress and prerequisite failure; no real service
executor exists. All original replay, transaction and dashboard tests are retained.

`probe_virtual_can()` uses QMP to instantiate a generic ARM virt/Cortex-A15 board
with CTU CAN hardware and two internal buses, with the CPU paused, no disk image,
no host CAN adapter, no default networking and no GUI. It checks actual object
and device state, then quits the owned process. The installed QEMU 10.1.2 SABRE
Lite device tree did not expose FlexCAN in a separate inspection; newer upstream
documentation is not treated as the installed feature set. Manager offers a
bounded **Inspect Emulator Environments** action and preserves its report.

| Fidelity level | Current evidence |
|---|---|
| 1. Application simulation | Working shared production code; C/Python/browser tests, authored ECU/module/PID/configuration data |
| 2. Matching QNX runtime | Not executed; exact target ABI and lawful matching SDK/image unavailable |
| 3. Partial APIM hardware | Not implemented; generic isolated CAN controller instantiation is supporting research only |
| 4. Full APIM hardware | No APIM board model, proprietary peripherals, factory graphics or matching firmware |
| 5. Physical qualification | First FMods metadata/graphical USB pass remains pending |

The next hardware-in-the-loop sequence is: non-mutating USB inventory and normal
factory-function checks; matching licensed minimal core binary; display lifecycle
and factory preemption on a controlled bench; independently qualified native
receive and original-MX identity/SPP; one documented bounded read on a known
module. Live writes/services/programming require a later separate procedure.
Do not connect the generic QEMU buses to the truck. No bench purchase, harness
pinout or power specification is inferred before actual APIM identification.

## 0.5.0 runtime investigation

The renewed SabreLite QMP probe instantiated four Cortex-A9 cores, generic i.MX6,
USB, SDHC, I2C and interrupt models in paused QEMU 10.1.2. Guest CPU did not run.
The local tree lacks FlexCAN support advertised by newer upstream documentation.
No matching licensed QNX image/qcc exists. Neither a generic board nor a QNX 8
quickstart establishes the older APIM ABI. See DIGITAL-TWIN-RESEARCH.md and
DIGITAL-TWIN.md; no license acceptance or proprietary download occurred.
