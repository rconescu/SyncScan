# Independent startup and native executable link update

The SDK is not the only implementation route. SyncScan now has independently
written ARM entry/C99 startup in platforms/qnx/startup.S and startup.c. It decodes
the initial argument/environment/auxiliary vectors, calls the actual exported
_init_libc interface, invokes preinit/init arrays, registers reverse-order fini
handling and calls real exit. Invalid input vectors trap rather than loop forever.
No vendor CRT or Free Pascal implementation was copied. Public interface research
was corroborated against retained runtime exports. This remains an interoperability
hypothesis until runtime execution, not a claim of a qualified CRT.

The ordinary _start entry now links a 3,952-byte constructor-dependent console
and a 56,908-byte production-engine entry executable. Both resolve actual libc
imports and request /usr/lib/ldqnx.so.2; the production program uses the unmodified
shared C99 core with no live provider, fabricated vehicle identity or physical
writes. The ELF contains a QNX stack note:128KiB reservation/4KiB preallocation,
which is a research budget, not a physical APIM limit. Native graphics and
filesystem/lifecycle ABI remain unqualified. Outputs stay private, non-executable
on the host and absent from deployment media.
[Source-bound link receipt](qnx-executable-qualification.json).

The source entry is also compiled under host and ARM Linux for production-logic
checks; Linux CRT execution is not evidence that the independent QNX startup ran.
No genuine QNX kernel, factory application, Screen service or FMods component was
executed. Current gap: a lawful usable runtime/board environment, runtime ABI
acceptance and native graphics/input integration, rather than another compiler
or source-only CRT declaration. No vendor acquisition route is proposed.

---

Earlier component-level findings remain below. References to startup being
unavailable describe the earlier baseline; the new implementation is linked but
not runtime-qualified.

# Zero-cost native development and runtime status

**Current policy:** additional tooling budget $0. No vendor registration,
correspondence, SDK purchase or commercial agreement is part of the workflow.
The previous vendor request is retired; its history remains in Git. Public
availability alone does not establish permission to use SDK/runtime files.

## Actual builds

The existing source-built Apple Silicon GNU11.2/QNX compiler remains primary.
Its GPL source and GNU runtime-exception integer/varargs headers are reused.
No duplicate Docker toolchain, proprietary SDK, navigation package or background
service is installed.

The new tools/qualify_qnx_engine.py compiles the unmodified production C99 engine,
generated catalog and virtual provider into an ARM32 little-endian EABI5 shared
library. The independently authored ISO C99 interface subset in
platforms/qnx/analysis-include contains no proprietary declarations, structure
layouts or implementations. Its mandatory analysis guard rejects use as a
production SDK. Tests also compare the declarations with an actual host library.

All imports must resolve against exports observed in the retained 23188 updater
libc. No dummy functions or unresolved-symbol suppression are used. Original
runtime bytes remain unchanged; the private link view restores section bookkeeping
only. Dynamic ARM relocation inspection records loader risks, including
R_ARM_REL32, without applying them or claiming loader support. The output is
private, not executed or included in USB media. See
[qnx-engine-link-qualification.json](qnx-engine-link-qualification.json).

The earlier 2,572-byte custom-entry executable remains an inert experiment,
without normal CRT/libc initialization. A shared library needs no process CRT;
this advances engine linking, not ordinary process startup. **Neither has run
under QNX.** SDL/Screen, filesystem ABI, touchscreen and factory priority remain
unqualified.

## Community environment: individual component findings

Reviewed [luka-dev/qnx65-armv7-toolchain](https://github.com/luka-dev/qnx65-armv7-toolchain/tree/baa45224f18ae6b13c2e9c77c6663bb8181eb6a1)
at baa45224f18ae6b13c2e9c77c6663bb8181eb6a1. Its Dockerfile copies an existing SDP;
rebuilding GNU compilers does not independently supply the target system. The
README reports genuine QNX execution; these are upstream claims, not SyncScan
execution evidence. Metadata and selected source/license notices were inspected,
not the complete SDK, container or runtime binaries.

| Component | Finding | Decision |
|---|---|---|
| GNU compiler/binutils | Open-source upstream; native compiler already built | Retain; no duplicate x86 container |
| sys/startup.h | Explicit Apache-2.0 source notice | Permissive header, not a grant for dependencies/CRT/kernel |
| stdio.h | QNXtpLicenseC plus Plauger restrictions | Do not adopt; independent ISO C subset covers engine analysis |
| ARM CRT in OpenQNX | crt1/crti/crtn explicitly require a written license | Do not copy/build these sources |
| Vendored runtime/kernel | No applicable free-use grant established | Do not download/run as replacement runtime |
| Boot pieces | Prebuilt startup/libstartup/serial/U-Boot, originating BSP omitted | Reference only until provenance and usable source established |
| Timer correction | Virtual timer PPI11/GIC27, not SGI1 | Future acceptance must test clock progression and sleep, not just counters |
| C++ runtime | GCC8 differs from old Dinkum/libstdc++ ABI | Current C/SDL frontend does not need a replacement C++ runtime |

A missing root LICENSE does not invalidate an explicit per-file grant. Apache
permission for one header does not license the other SDK files. QNX's
[source-license index](https://www.qnx.com/legal/licensing/other/source/index.html)
applies licenses to files expressly marked for them. The actual inspected CRT
and stdio notices do not select OCL just because OCL also exists online.
Hashes and paths: [community-toolchain-review.json](community-toolchain-review.json).

The additional [MIT QEMU BSP](https://github.com/joexue/qemu-virt/tree/01437f23c75260fc2fcbb24fbc08608947c88f40)
is AArch64 and still requires an external SDP and virtualization drivers. It
supplies no free ARM32 Neutrino6.5 runtime. The OpenQNX mirror's actual ARM CRT,
stdio and CPU initialization notices likewise are not an unrestricted whole SDK.
No proprietary image is adopted under an inferred license.

## Graphics and homebrew reuse

The GPL Quake engine, zlib SDL fork and MIT input shim remain useful references.
The inspected wrapper uses a Qt Quick launcher and a separate native process;
installation registers persistent CustomAppsLoader/startup changes. These are
not copied into a temporary first qualification package. The input shim concerns
USB HID devices, not proof of factory touchscreen delivery. The inspected SDL
QNX event pumps deliver keyboard events; own-window touch and factory priority
still need qualification. SyncScan retains SDL's real C renderer on macOS and
ARM Linux. No Quake/FMods executable has been run by this campaign.

## Precise gaps under the zero-cost policy

1. Normal ARM32 QNX process CRT/startup and a lawfully usable hosted development
   interface. The ISO C subset is not POSIX structures, TLS or Screen types.
2. A lawfully usable QNX kernel/runtime, matching generic virt startup/BSP,
   image builder and serial service. No complete route was established in the
   inspected free resources. No vendor acquisition route is proposed.
3. Normal-radio services and established rights for off-device Ford execution.
   The updater is separate; inert inspection/linking does not authorize boot.
4. OMAP5 peripherals, storage, graphics, touch and CIP/VIP for authentic APIM
   execution. Generic virt execution would not close these hardware gaps.
5. F-150 homebrew daemon liveness, own-window input and factory priority. The
   Ford scan does not establish them; Explorer remains non-jailbroken.

No repeat full Ford scan or physical modification is requested. Preserve the
returned USB. Continue from compiler/engine/OMAP receipts; do not ship the inert
library or custom-entry executable as a radio application.
