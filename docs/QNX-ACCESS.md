# Getting QNX access

No QNX entitlement is currently held or supplied for this project. This is
independent of vehicle access. Manager and the standalone Simulator expose the
same **Get QNX Access** panel under QNX Virtual Lab, with links and a copyable
vendor request. No account, contract or message is submitted automatically.

## The practical first path

1. Open [myQNX](https://www.qnx.com/account/login.html), register using your chosen
   email and complete the vendor's verification.
2. For non-commercial learning and independent native-core testing, request the
   [QNX Everywhere / SDP 8.0 license](https://www.qnx.com/getqnx). Review the terms,
   then accept and deploy the entitlement in your account. See QNX's
   [official steps](https://qnx.github.io/codelabs/get-non-commercial-qnx-license/index.html).
3. Tell SyncScan that entitlement is available. Do not send passwords or license
   keys in chat. The development process can then establish the supported isolated
   build host, acquire authorized components and test genuine QNX execution.

QNX 8 is a newer reference lab, not proof that older Ford ARM binaries will run.
The free path must not be represented as a license for SDP 6.5/6.6, Ford firmware,
commercial distribution or deployment to a vehicle.

## The Ford-compatible legacy path

The acquired SYNC 3.4.20282 package identifies TI OMAP5432/Cortex-A15, QNX 6.5-family
markers and ARM32 ELF binaries with `/usr/lib/ldqnx.so.2`. Personal APIM hardware
has not been identified. A generic i.MX6/SabreLite BSP is not this Ford board.

Through QNX's [legacy product center](https://www.qnx.com/download/group.html?programid=64559),
request confirmation of availability and permitted use for:

- Full ARM-capable **QNX SDP 6.5.0 plus SP1**, or **SDP 6.6**; an x86-only kit cannot
  build the ARM target.
- **TI OMAP5432 EVM BSP**, including the applicable Cortex-A15 kernel/libc patch.
- Required runtime, toolchain, BSP and any graphics/media development rights.
- Supported x86 Linux host and compiler/ABI variants. The old SDK is not a native
  Apple Silicon macOS package; SyncScan should manage its isolated host.

Both legacy SDK families are end of life. Public BSP links currently reject
unauthenticated downloads. Registration may expose BSP downloads but does not
establish SDK or runtime licensing. The vendor must confirm evaluation,
non-commercial or other appropriate access; free legacy access is not promised.
The panel provides a complete suggested request without including private VINs
or credentials. Nothing has been sent to QNX on the Owner's behalf.

## What the entitlement would and would not unblock

It would allow lawful SDK/BSP acquisition and an actual QNX cross-build attempt.
It would not supply an OMAP5432/APIM QEMU machine, authenticate factory libraries,
resolve every hardware service or grant off-device Ford execution rights. Current
QEMU lacks that board. A qualified generic QNX lab remains useful for the shared
production core while board-specific work continues.

The current ARM/Linux execution and read-only Ford package analysis require no
physical vehicle action and continue independently. No QNX/Ford image has been
booted, and no security, firmware or bootloader bypass has been attempted.
