# Architectural consolidation in progress — 2026-12-03

Baseline 2859fa8 and audit 7a22956 have been synchronized to origin. New source
establishes the portable SyncScan target, independent headless/GUI simulator
products, shared C99 application engine and explicit virtual HS/MS routing.
120 Python tests, six CTest targets, 15 browser checks and four Swift tests
passed at the consolidation source check. Final installed-product qualification
remains pending. Swift
Manager/agent/simulator sources build. Installed Manager is still the preceding
0.2.0 build until the final packaging/installation check. Physical discovery
remains ready through that installed app and has not been performed.

The prior installed deliverable and qualification record follow for continuity.

# Current development status — 2026-12-03

SyncScan Manager 0.2.0 is implemented and installed at
`/Applications/SyncScan Manager.app` on Apple Silicon. The same
`codex/discovery-foundation` branch and all earlier commits/tests are preserved.
This completes the independently executable Mac companion implementation;
**the requested end-to-end vehicle experience is not physically accepted yet**.
No real APIM, original MX or vehicle diagnostic transport has been exercised.

## Delivered

- Native SwiftUI app with Home, USB Preparation, Vehicles, Emulator, Installation,
  Updates, Backups, Reports, Activity and Settings.
- Bundled pinned Python and built native C core, retained runtime license notices,
  signed bundle, component integrity checks and validated local-build repair.
- Native event-based USB monitoring; optional login helper off by default.
- Exact-device USB plans, internal/system/virtual disk protection, result protection,
  FAT32/MBR reuse or explicit erase confirmation plus native OS authorization,
  staged verified copying, flushed writes and safe-eject readiness.
- Schema-2 metadata collector with 18 bounded probes, objective 15-stage progress,
  documented FMods notification integration and RAM-only gated final dialog.
  Legacy collector and strict schema-1 ingestion remain preserved.
- Automatic validated archival/import, trustworthy vehicle association, duplicate
  detection, failure quarantine, restart recovery and machine-readable development
  handoffs. Corrupt/unarchived data cannot be overwritten to prepare another pass.
- Embedded five-menu simulator with configurable dashboards, both reference
  profiles, offline replay and backup journal; measured target context is distinct
  from synthetic behavior. Offline As-Built comparison is accessible in the app.
- Evidence-based next-pass recommendations. Original OBDLink MX Bluetooth Classic/
  SPP qualification remains explicit; MX+ is not substituted.

## Verification

Read `docs/verification.json` and `docs/manager-verification.json` for actual
source-bound test/build/signature outputs. 103 Python tests, 3 native C suites,
3 sanitizer suites, 13 browser checks and 4 Swift tests passed. The prior 71 Python tests and native
suites are preserved; additional Manager coverage exercises authorization, storage,
identity swaps, multiple drives, copy/ejection failures, complete/partial/failed
collection paths, integrity-gated notification, full fixture preparation/import/
reuse, archive corruption, interrupted import, duplicate and restart recovery.
Native Swift tests cover dependency integrity and actual Disk Arbitration events
using disposable mounted images. A separate disposable FAT32/MBR format passed.
No Owner USB was formatted. Host fixtures do not establish physical qualification.

The installed app was launched and its Home/USB screens, embedded simulator and
bundled Python/native-core verification were exercised. The optional login item
remains disabled; no extra Codex development run was launched during testing.

## Exact next Owner action

Open **SyncScan Manager**, insert a spare USB drive and click **Prepare Discovery
USB** for the desired vehicle. Approve erasure only if the app identifies the
intended spare disk and says it is necessary. Follow the in-app instructions and
[the vehicle guide](USB-GUIDE.md). Leave the original MX disconnected for pass one.
Return the drive with Manager open for automatic import. No extraction, commands,
manual dependency installation or separate import action is required.

The first APIM pass must qualify the existing FMods Installer execution path,
instutility/popup display, final dialog persistence, launcher/daemon storage
behavior and normal radio/phone/camera coexistence. Existing jailbreak status
alone does not establish the Installer prerequisite. Missing or incompatible
homebrew cannot yet be repaired with a licensed/version-qualified automatic
bootstrap; Manager does not silently flash or re-jailbreak to work around that.
A blank screen or unexpected restart is never proof of completion: follow the
normal vehicle shutdown/retrieval recovery in the guide.

## Continuing the original product

Imported data updates ignored `var/manager` handoffs and the application reports;
Reports exposes a supported explicit Codex CLI continuation action. No active
chat injection is assumed. Measured OS/ABI, interface/library and Bluetooth facts
must guide the next bounded native receive/SPP qualification procedure and lawful
matching QNX runtime choice. No matching runtime image/compiler or actual APIM
board emulator is supplied; the application simulator is not either of those.

Native SYNC installation/update/rollback and definition/service package types are
represented in the lifecycle catalog with qualification blockers. They are not
executable vehicle deployment tools yet. Live As-Built retrieval through iPhone
internet sharing, module scans, restoration, native gauges, service routines and
long-term FORScan parity remain original objectives, not claimed completed work.
The portable C safety core, strict factory XML comparison, deterministic replay,
310-row parity inventory and comprehensive synthetic UI are preserved.

See [Manager coverage and architecture](MANAGER.md), [safety](SAFETY.md),
[the roadmap](ROADMAP.md) and the structured checkpoint for remaining work.
