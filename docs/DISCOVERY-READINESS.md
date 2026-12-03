# Final pre-discovery qualification — 0.7.0 / collector 0.5.1

Manager is the Owner entry point. A physical USB has not been prepared or erased
in development. The corrected package is available through **USB Preparation**;
first physical APIM/FMods execution and touchscreen behavior remain unqualified.
See [USB-GUIDE.md](USB-GUIDE.md) for the exact Owner procedure.

## Audit and corrected defects

The genuine 20282 and 21020 application images were reused for inert metadata
inspection only. Their application version fields were not recognized by the old
collector. The strict filter now retains only the documented-shaped application
part number and SYNC version, excluding unrelated/private lines. Their inventories
also establish `/apps/usr/lib`, `/apps/usr/sbin` and `/fordhmi/lib`; fixed mounted
variants are now included in the existing bounded name probes. No library is copied.
The executable metadata read increases from20 to64 bytes, within the unchanged
32KiB probe limit, to retain ELF flags/EABI observations. It does not qualify
calling conventions, loader execution, graphics or hardware compatibility.

The actual FAT32 image rehearsal exposed macOS `._run-001` AppleDouble metadata
blocking automatic import. Only bounded regular sidecars with the AppleDouble
magic/version and an existing sibling are ignored. They are neither deleted nor
archived. All required discovery data is still checksummed; unknown/orphan files,
links, corruption and oversized data remain rejected/protected.

Korn-shell testing exposed an inherited-trap timer surviving collection exit.
Background sleepers now reset inherited traps and exec the external utility;
guarded waits prevent Korn errexit from skipping the cancellation trap. Owners
terminate and reap the sleepers. A dedicated test checks recorded sleeper PIDs
before accepting final notification. A failing popup command now falls back to
the existing RAM installer surface. Reinserted old collections can no longer
replace a newer private vehicle environment or global development checkpoint.

## Execution contract and evidence levels

The [FMods manual](https://syncdb.fmods.net/manuals/getting-started) documents
FAT32 or exFAT, an existing Installer daemon and Tools, and the root
`SyncMyMod/autoinstall.sh` convention. Manager deliberately retains its narrower
MBR/FAT32 first-pass policy; other layouts require explicit formatting approval.
This is a conservative supported layout, not proof that exFAT or GPT cannot work.
A jailbreak alone does not prove the daemon or Tools is present. No bootstrap,
firmware update, startup modification or proprietary binary is included.

The pinned [Enhanced Camera Control installer](https://github.com/Trist0ne/enhanced-camera-control/blob/f5e56a6a5dc488b05cf1366237ddac5bf644e7c4/installer/autoinstall.sh)
demonstrates plain text and `PROGRESS` updates through `/fs/tmpfs/status` and
`instutility`. The pinned [Quake installer](https://github.com/bigunclemax/ford_s3_quake_mod/blob/9749c9fbff4cd2f68e9d0e7adc6841f4e9da6e20/SyncMyMod/autoinstall.sh)
demonstrates `utserviceutility popup <file>`. These establish documented contracts,
not physical compatibility. The two Ford APPS namespaces contain neither helper;
absence there does not establish absence in boot IFS or installed homebrew.
No camera/audio/system modification code from those installers is used.

QNX documents [sh as a public-domain Korn shell](https://www.qnx.com/developers/docs/6.5.0SP1.update/com.qnx.doc.neutrino_utilities/s/sh.html)
and [head -c](https://www.qnx.com/developers/docs/6.5.0SP1.update/com.qnx.doc.neutrino_utilities/h/head.html).
Both reference images contain head,df,od,awk,cksum metadata entries; sh,sync and
notification helpers were not found in those APPS namespaces. Boot/runtime
availability must still be measured. Host sh/Korn execution and native Mac disk
images are separately labeled; neither is QNX or actual FMods execution.

## Screen and completion

With compatible Tools, the primary installer surface reports18 work stages,
completed activity count and elapsed time: startup, compatibility/storage,
system/hardware/software inventory, native CAN and Bluetooth name investigation,
verification and finalization. The popup-only fallback provides starting/final
notices; continuous progress on that fallback has not been established. Physical
rendering, persistence and coexistence with factory interfaces remain unqualified.

The normal first pass finishes **with limitations**. No CAN requests, adapter
commands, configuration reads from private stores or mutations are enabled.
Safe-removal text is generated in RAM after probe/timer/GUI collection processes
stop, checksums and manifests finalize, sync succeeds and collector plus launcher
exit. Failed or incomplete collection cannot use that successful path.

If feedback is absent or stalls, use the bounded **abort procedure** in USB-GUIDE.
Its one/five-minute limits authorize ending an attempt, never declaring success.
No reboot, reset or firmware/reformat menu is part of discovery.

## Import and automated continuation

Verified return data is archived before association with its locally prepared
vehicle/package/collection triple. Manager updates the private current environment,
keeps historical/factory evidence separate, reconciles exact identifiers against
indexed local reference packages, builds/refreshes the logical Twin, and creates
ranked build/ABI, graphics/notification, package, storage/recovery, native vehicle
state, original-MX and audio tasks. A reference identity match is not an installed
content-hash match or execution qualification. No download or physical operation
is authorized by imported data. Missing hardware/configuration facts stay unknown.

The private plan is included in the existing durable repository handoff and Twin
report. **Continue Development** is the one supported explicit Codex CLI action;
there is no active-session injection or unattended new agent. Imports and plans
survive restart without Codex or the USB remaining connected.

## Physical qualification stages

| Stage | Evidence/action | Gate before proceeding |
|---|---|---|
| 1 Initial APIM discovery | Current OS/CPU/header, storage, package fields, fixed library/device/IPC/process names and Tools markers | Read-only metadata only; original MX disconnected |
| 2 Targeted supplement | Only critical facts missing from the archived first pass | Review actual failures; no blind repeat or address scanning |
| 3 Native startup/display/input/notifications | Minimal isolated production app and factory-priority tests | Exact ABI, licensed toolchain, reversible deployment, storage budget and independent recovery procedure |
| 4 Native read-only communication and state | Known endpoint reception, trusted Park/speed semantics, then bounded documented reads | Separately authorized procedure; names/CANShadow are insufficient |
| 5 Original MX | Bluetooth Classic/SPP, original adapter identity and one documented read | Explicit pairing instructions, phone coexistence and disconnect qualification |
| 6 Diagnostics/gauges | Qualified passive telemetry or bounded supported polling | Fresh state, transport limits, factory interface priority and no active scans while driving |
| 7 Install/update/uninstall and Rescue | Known-good baseline, target trust, interruption/rollback and independent rescue | Explicit separate authorization and physically qualified recovery path; audit-only Rescue is not restoration |

Stages3–7 are not automatically enabled by successful discovery. Combine only
compatible read-only checks after their interfaces and prerequisites are established.
Exact APIM assembly, complete ABI/runtime behavior, live signal semantics and
current configuration may need targeted evidence; an ordinary pass does not read
private databases or request modules merely to fill these gaps. Legacy QNX
entitlement, APIM emulation and off-device Ford execution rights are independent
of personal discovery and remain unresolved.
