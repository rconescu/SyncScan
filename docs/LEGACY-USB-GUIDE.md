# Historical workflow — superseded

Preserved for engineering provenance only. Use SyncScan Manager and USB-GUIDE.md.
The manual preparation and timed completion instructions below are no longer the Owner workflow.

# SyncScan metadata discovery USB — 0.1.0

This is the first discovery pass, not an application installation. It has been
host-tested with controlled QNX-command fixtures; it has NOT run on your APIM.
It sends zero vehicle/adapter commands and makes no persistent APIM changes.

## Prerequisites and preparation on the Mac

1. Use a spare, empty USB drive already formatted **FAT32 (MS-DOS FAT)**, with
   at least 32 MB free. exFAT is described by FMods, but FAT32 is the conservative
   first-pass choice. Formatting erases a drive: use Disk Utility only if needed,
   and carefully select the spare USB, never your Mac's internal disk.
2. Verify that the existing jailbreak includes **FMods Installer/Daemon**. A
   jailbreak alone does not establish that it is installed. This package does
   not install or repair the jailbreak, daemon, Tools or Custom Apps Loader.
3. In Finder, open `SyncScan-discovery-0.1.0.zip`. Copy its contents directly to
   the USB root. The USB must contain `DONTINDX.MSA`, `SyncMyMod/autoinstall.sh`,
   `SHA256SUMS.txt`, and `SYNC-SCAN-READ-ME.txt`. Do not nest these inside another
   folder. Do not combine this with Ford updates or another FMods package.
4. Optional host integrity check, in Terminal after opening the extracted folder:
   `shasum -a 256 -c SHA256SUMS.txt`.

## Vehicle execution

1. Park safely, select Park, set the parking brake, and keep the vehicle stationary.
   Run the engine outdoors in a well-ventilated location to keep power stable;
   never run it in an enclosed garage. No vehicle coding or service procedure is
   performed. Do not do this while driving or with a weak battery.
2. Allow SYNC to finish starting. Plug the USB into the vehicle's working SYNC
   data USB port. FMods Installer should discover `SyncMyMod/autoinstall.sh`.
   Do not enter an update/reformat menu or accept a firmware installation.
3. Wait **three minutes**, then wait for any USB activity light to stop before
   removing the drive. Normal probes have four-second timeouts plus a one-second
   termination grace; 17 probes plus USB overhead are expected to finish within
   this wait, but target timing is unvalidated. SyncScan does not launch popups,
   take over the display, signal factory services or request a reboot. The
   existing Installer may show its own screen or restart SYNC; that behavior is
   outside this collector and must be verified on the installed daemon.
4. The definitive completion indication is on the USB after returning to the Mac:
   `SyncMyMod/SyncScan-results/run-001/COMPLETE.txt`. A `STARTED.txt` without
   `COMPLETE.txt` is a partial run. Keep it for inspection; never label it complete.

**OBDLink MX:** leave it disconnected for this first pass. Do not pair it to SYNC
yet. The utility inventories Bluetooth-related metadata without discovery,
pairing, RFCOMM opening, network scanning, adapter commands or CAN traffic.
The iPhone may remain paired normally; a hotspot connection is not required.

## Return and automatically analyze

The repository includes `Start USB Import.command`. Double-click it on the Mac
before reinserting the USB. It runs a visible foreground watcher and imports
complete valid results from `/Volumes` into `var/discovery/imports/<content-id>/`.
It writes `analysis.json`, constrained `target-facts.json`, and a content-addressed
`sources/` archive of the complete validated bundle; Ctrl-C stops it.
The watcher installs no background service. Keep the original USB results until
review is complete. Raw files are not executed or uploaded.

Alternatively, run the explicit import (replace `USBNAME` with the actual name):

```sh
cd /Users/richardconescu/git/SyncScan
python3 tools/syncscan.py ingest "/Volumes/USBNAME/SyncMyMod/SyncScan-results/run-001"
```

Tell Codex the resulting analysis path in the next session. Physical return is
the external dependency; a chat cannot watch a USB indefinitely after it stops.

## Limits and recovery

- Known output: OS/build/architecture, bounded resource/CPU metadata, names of
  executables/libraries/device nodes/IPC registrations, filesystem usage for
  fixed system paths, named integration paths and utility availability.
- APIM part numbers, CIP/VIP versions, USB layout, graphics resolution, SPP,
  internet/TLS and diagnostic access may remain unknown. No probing by guessed
  IPC messages, diagnostic requests or arbitrary device reads is attempted.
- Phone databases, logs, VIN, hardware serials, Wi-Fi settings, credentials,
  process arguments and process environments are excluded by design. Fixed
  inventory commands may still reveal generic hardware/software metadata.
- Checksums detect corruption, not a maliciously replaced collector. The ZIP
  SHA-256 is checked on the Mac; returned QNX results use POSIX cksum and receive
  host SHA-256 identities after validation. The collector does not authenticate
  the target or claim the reported firmware is genuine.
- If no results appear, verify FMods Installer is actually installed, the USB
  filesystem/port is supported, and the folder is at the root. Do not install
  unrelated mods, reformat SYNC, remount partitions or alter the bootloader.
- A run is single-use. Repeated execution on the same drive returns without
  overwriting it. Use a fresh extracted package on an empty spare USB for a retry;
  preserve previous results first. Never merge two vehicles' run folders.
- Removing the USB stops further useful collection; partial output is rejected
  by ingestion. Nothing is installed, so there is no APIM uninstall or rollback.
  Remove only the package/results from the spare USB when no longer needed.
  Normal ignition shutdown is sufficient after collection; no master reset is
  requested. If factory operation is affected, stop testing and document what
  happened before attempting any modification.
