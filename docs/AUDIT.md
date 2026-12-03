# Implementation audit — architectural consolidation

Baseline independently verified: `2859fa8` on `codex/discovery-foundation`;
working tree clean, previous source-bound qualification hashes match, installed
Manager engine matches repository source. No discovery handoff was present.

| Question | Finding at baseline |
|---|---|
| Native Manager? | Yes. `manager/Sources/SyncScanManager` is SwiftUI/AppKit; lifecycle, selection, progress, native dialogs and window management are Swift. `ManagerShared` uses Disk Arbitration and native Process/JSON IPC. |
| Python role? | Bundled isolated CPython executes `tools/manager_worker.py`: SQLite profiles/history/plans, diskutil inventory/guards, package generation, archival/import, As-Built comparison, replay and handoff. It is substantial backend orchestration, not the GUI. |
| Browser/server dependency? | Ordinary Manager operation has neither HTTP nor a browser GUI. Emulator screen launches a loopback Python server with JavaScript/HTML/CSS in WKWebView. That is the simulator rendering layer only. |
| Shared code? | C99 protocol, PID/DTC/ISO-TP/ELM, safety and transport code is real and called by ctypes. Simulator application state, synthetic responses and transaction lifecycle are mostly Python; this is a material sharing gap. |
| Separate SYNC application? | None at baseline. A portable library and QNX toolchain stub exist, but no application entry point, application target or target rendering/platform interface. |
| Simulator independence? | Existing CLI/web simulator can run separately; no dedicated native simulator app/product package or shared production application state yet. |
| Bundled dependencies? | Pinned Apple Silicon CPython, standard-library dependencies/license notices, C dylib, worker sources, definitions, web assets and embedded native login helper. No pip packages needed at runtime. |
| Host dependencies? | macOS frameworks, diskutil/ioreg/sync, optional administrator authorization; supported Codex CLI is external and only used on explicit continuation. Engineering build requires Xcode/Swift/clang, host Python, and CMake/Node for full checks. QEMU is optional; QNX compiler/image is absent. |
| Reproducibility? | All independently authored baseline sources/build scripts are committed. The build downloads hash-pinned third-party CPython runtime/licensing artifacts; it is not an offline or bit-for-bit reproducible build, and does not rebuild Apple SDKs/CPython from their source. No Owner Python installation is required by the app. |
| Installed app? | `/Applications/SyncScan Manager.app`; ad-hoc signature/dependency checks pass in the baseline receipt. Not notarized or a qualified QNX binary. |
| Git ownership/synchronization? | Canonical origin is `git@github.com:rconescu/SyncScan.git`. Live read access succeeded; only `main` at initial `bce1f2c` was advertised. `3339586`, `8a3d888` and `2859fa8` were local only. No private vehicle data, OS image or compiled binary is tracked. |

## Consolidation decision

Preserve the working native Manager and host utilities. Add a portable C99
application/state engine and versioned definition/compatibility contracts, a
distinct `apps/syncscan` executable and platform interfaces. Route the simulator
through that same engine and a virtual vehicle transport; retain the tested web
rendering and Python archival/storage layers. Add independently buildable GUI
and headless simulator products. Native QNX rendering/ABI and live adapters
remain discovery-gated, with physical operations denied independently of data.

The completed architecture, build/qualification evidence and remaining scope
are recorded in ARCHITECTURE.md, STATUS.md and checkpoint.json. This audit records
the actual starting point; it does not claim the baseline already had those targets.
