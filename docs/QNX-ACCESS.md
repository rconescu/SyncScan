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

The retained SYNC 3.4.23188 updater metadata identifies TI OMAP5432/Cortex-A15, QNX 6.5-family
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

It would allow lawful headers/CRT, SDK/BSP acquisition and a full application cross-build attempt.
The community GNU compiler is a separate viable source-build route; vendor qcc
is not inherently required to generate QNX ARM objects. See ARCHITECTURE.md.
It would not supply an OMAP5432/APIM QEMU machine, authenticate factory libraries,
resolve every hardware service or grant off-device Ford execution rights. Current
QEMU lacks that board. A qualified generic QNX lab remains useful for the shared
production core while board-specific work continues.

The current ARM/Linux execution and read-only Ford package analysis require no
physical vehicle action and continue independently. No QNX/Ford image has been
booted, and no security, firmware or bootloader bypass has been attempted.

## Additional existing runtime infrastructure

The official [Apps and Media1.1 getting-started guide](https://support7.qnx.com/download/download/26833/Getting_Started.pdf)
describes OMAP5, SABRE and VMware reference environments, Qt applications and
System Launch and Monitor. [QNX CAR2.1 image documentation](https://support7.qnx.com/download/download/26203/Building_and_Customizing_Target_Images.pdf)
explains the division between boot IFS, partition images, Qt/HMI resources and
board support. These are established tools, not components SyncScan should
reimplement. Request availability/rights for a compatible legacy reference image,
Screen/Qt development components and OMAP5 BSP in addition to base headers/CRT.
The public manuals are not an SDK/runtime entitlement. A VMware x86 reference
can test genuine QNX APIs but cannot execute the acquired ARM Ford HMI binaries.

Nested23188 inspection now confirms that the acquired updater contains QNX
kernel/runtime objects; absence of every runtime binary is no longer the blocker.
Their normal-radio applicability, compatible board startup and off-device use
rights remain unresolved. Never boot the updater merely because it was acquired
for static inspection or let its installation script see any physical device.

## Demonstrated compiler result

The private native arm64 macOS GNU11.2 compiler now generates ARM32 little-endian
EABI5 C/C++ objects and links a freestanding shared object. The unmodified
SyncScan QNX platform descriptor compiles using GCC's own ISO integer header;
no target SDK or Linux system headers were substituted. Two hash-verified Ford
ELFs share the examined machine/header fields, while flags and floating-point
attributes are explicitly retained rather than called universally compatible.
See [toolchain qualification](toolchain-qualification.json). A real CMake target
configuration reached this compiler and stopped on missing authorized QNX
headers/CRT/sysroot. Full SyncScan linking, Screen input and QNX execution have
not passed. The gist's libstdc++ compatibility options do not qualify a C++ runtime
that this compiler-only bootstrap has not built or supplied.
