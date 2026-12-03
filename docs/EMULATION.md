# Three complementary environments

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
QNX SDK/compiler or runtime image has been supplied. No target binary has been
built or run. `cmake/qnx.cmake` deliberately requires a licensed compiler via CC;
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
