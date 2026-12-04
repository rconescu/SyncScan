# Matching QNX access and native execution

The Apple Silicon GNU/QNX compiler is built. A **2,572-byte ARM32 EABI5
ET_EXEC** now links against observed exports from the retained 23188 updater
libc, requests `/usr/lib/ldqnx.so.2`, and has `DT_NEEDED libc.so.3`.
See [qnx-link-qualification.json](qnx-link-qualification.json).
This is an inert, nonstandard-entry experiment without normal CRT/libc startup.
It is **not executed, deployable or a replacement for the full application**.
No proprietary implementation is copied into its source or published binaries.

## Separate requirements

| Objective | Available evidence | Still required |
|---|---|---|
| Compile/link an ordinary native C application | Native GNU11.2 compiler, actual runtime export inspection, experimental link | Authorized matching ARMv7 QNX6.5 C/POSIX headers, crt1/crti/crtn, compiler support/startup files and libc/libm development interface; correct target variant and service-pack confirmation |
| Execute our application on the existing radio | Owner has an existing SYNC installation; Ford Interrogator returned usable data | Actual compatible native build, reviewed temporary entry mechanism, existing FMods liveness, graphics/input/factory priority and safety qualification. Owning the radio is not proof of each interface |
| Boot an independent QNX reference VM | QEMU Cortex-A15/GIC/serial components; a community project reports a generic virt BSP boot | Lawful kernel/runtime and startup/libstartup/serial BSP components, image builder and virtual-execution permission; QNX generic-timer PPI wiring must be checked |
| Run original Ford HMI off-device | Retained23188 package, Qt/Screen objects and updater runtime statically inspected | Off-device Ford/QNX rights, usable normal-radio boot/service environment, compatible graphics/drivers/IPC; a QNX SDK alone does not supply all of these |
| Native touchscreen SyncScan | Production C/SDL frontend runs on host/ARM Linux | Matching Screen/EGL headers/runtime, own-window touch delivery, loading/lifecycle and factory-priority integration. The inspected SDL backends only deliver keyboard events |

C++ is unnecessary for the current C/SDL frontend. If used later, libstdc++ ABI,
exception/unwind/TLS support and licensing need independent checks; the newer GNU
compiler is not proof that the old radio's C++ library is compatible.

## Vendor action prepared in the installed Simulator

Open **QNX Virtual Lab → Get QNX Access → Suggested access request**. The panel
copies a specific request; it sends nothing. Create/verify a
[myQNX account](https://www.qnx.com/account/login.html) and ask about the
[legacy products](https://www.qnx.com/download/group.html?programid=64559).
Request ARM-capable **SDP6.5.0** and confirmation of the applicable SP1/Cortex-A15
patches, Screen development components, and a licensed Cortex-A15 QEMU virt or
OMAP5 BSP/reference image. A supported isolated x86 Linux host can be managed on
this Apple Silicon Mac; the Owner need not configure it manually.

QNX6.6 is an alternative ABI/runtime investigation, not a drop-in sysroot.
[QNX Everywhere/SDP8](https://www.qnx.com/getqnx) is a separate optional learning
lab; it does not grant legacy ARM32 or Ford execution rights. Legacy products
are end of life. No-cost personal/evaluation access is requested, not promised;
no purchase or license acceptance has been performed for the Owner.

## Community alternatives actually reviewed

The [community GCC instructions](https://gist.github.com/bigunclemax/7f431fad223232b9c9e59ce0fbef4760)
pin reviewed GNU sources but link `qnx_6.5_sysroot_24.05.zip` on third-party storage.
The page does not establish the QNX headers/runtime's redistribution or use
rights. That archive was **not downloaded**. Existing known local SDK locations
and retained package resources are considered before any acquisition; the empty
compiler bootstrap include directory is not an SDK.

[luka-dev/qnx65-armv7-toolchain](https://github.com/luka-dev/qnx65-armv7-toolchain/tree/baa45224f18ae6b13c2e9c77c6663bb8181eb6a1)
reports QNX6.5 ARM execution on QEMU virt through U-Boot, with a generic-timer
PPI27 correction. Its README/source build instructions were reviewed; its
vendored SDP, startup binaries, runtime and container were **not acquired or
executed**. The repository has no top-level license, and its QEMU boot notes say
the originating BSP is not included. Public availability does not settle rights.
This is a concrete reference-lab avenue once provenance/permission is established,
not a reason to reimplement Neutrino or call a Linux guest QNX.

Prepared community-maintainer request (not sent):

> Could you identify the original QNX product/BSP revision and applicable license
> or entitlement for the published sysroot, CRT, startup/libstartup and serial
> components? Is authorized personal application development/virtual execution
> supported, and can the corresponding licensed source/build instructions be
> supplied separately from proprietary binaries? Our ARM32 C frontend uses
> `/usr/lib/ldqnx.so.2`/`libc.so.3`; compiler source is already built. We need the
> normal startup interface and Screen development path, not a jailbreak or a
> replacement factory library.

## Runtime findings and precise limits

The updater contains `procnto-smp-instr`, `libc.so.3`, `screen`, PPS and OMAP
storage/serial drivers. Its kernel has a **6.5.0 string**, not an established exact
build/service-pack identity. Legacy QNX documents the runtime linker as part of
libc with an `ldqnx.so.2` alias; see the official
[shared-library guide](https://get.qnx.com/developers/docs/6.6.0.update/com.qnx.doc.neutrino.building/topic/config_Shared_libraries.html).
Normal-radio alias/startup behavior is still unverified. Static names and a
successful link do not establish TLS initialization, callable ABI, BSP behavior,
normal HMI operation or execution permission. Never boot the updater just because
it was retained for inspection, and never expose physical storage to it.

No full Ford scan needs repeating to resolve SDK or vendor authorization.
