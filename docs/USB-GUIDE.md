# Discovery with SyncScan Manager

Open **SyncScan Manager** from Applications, Spotlight or the Dock. No archive,
Terminal command, prerequisite download or separate importer is needed.

1. Insert a spare USB drive. Open **USB Preparation**, select the vehicle and,
   if several drives are present, select the intended drive by name and capacity.
2. Click **Prepare Discovery USB**. Authorize only this collection’s own bounded
   USB/RAM scratch housekeeping. No internal cleanup is qualified or performed.
   Manager reuses compatible FAT32 storage.
   If erasure is required, a single confirmation names the exact disk, volumes
   and capacity. Approve only the spare drive you intend to erase. macOS may
   additionally request its administrator authorization.
3. Wait for **Ready for the vehicle**. That state requires copied-file verification,
   flushed writes and successful safe ejection. If preparation fails, the drive
   is not reported ready. Existing unarchived, incomplete or corrupt discovery
   data blocks erasure and replacement; Manager preserves it for review.
4. Park outdoors, set the parking brake, keep the engine running for stable power
   and let SYNC finish starting. Leave the original OBDLink MX disconnected for
   this metadata pass. Insert the prepared drive into the SYNC data USB port.
5. Follow the touchscreen progress. This first pass should finish **with
   limitations**, because native vehicle and MX diagnostic access are not yet
   qualified. Remove the USB only after the final message explicitly permits it.
6. Return the drive to the Mac with Manager open. Results are automatically
   validated, archived, associated with the prepared vehicle and shown in Reports.
   The original USB files remain intact. No file selection or import script is
   needed. Settings optionally enables the native background import login item.
7. Reports shows the findings and next milestone. **Continue Development** starts
   an explicit supported Codex CLI run against the durable repository handoff;
   it asks before starting potentially competing development. Import itself
   does not depend on Codex running.

## First physical qualification is still required

The Mac application has been tested locally. Its graphical collector uses the
FMods `instutility` status surface and `utserviceutility popup`; those mechanisms
are documented in homebrew source, **not yet validated on this APIM**. The FMods
Installer/daemon must already be able to execute `SyncMyMod/autoinstall.sh`.
Jailbreak status alone does not prove that. Missing Tools/daemon cannot be fixed
by merely copying their names onto USB. No Ford/QNX/FMods binary is redistributed,
no firmware is flashed and no jailbreak is repeated.

If no SyncScan feedback appears within **one minute**, or collection has not
shown its final message within **five minutes**, abort this attempt. These are
conservative abort limits, never evidence of completion or safe removal. Also
abort if an error appears or SYNC unexpectedly restarts. Leave the USB connected,
turn the parked vehicle off normally, open the driver's door to end retained
accessory operation, and let SYNC fully shut down before retrieving the drive.
Return it to Manager rather than repeating the attempt. It archives
available failure data and displays the limitation. If no collector ever ran,
there may be no failure files to import; note the observed screen behavior in
Manager's diagnostic report for the next qualification step. Do not enter a
Ford update/reformat menu to run this package.

Successful removal confirmation is generated from RAM only after checksums and
the completion receipt have been written, `sync` succeeds, owned background
collection has stopped, and both the collector and USB launcher have exited.
The final dialog does not retain a USB path or descriptor. A timeout can only
produce a failure warning, never a completion state. Native dialog persistence,
FMods daemon behavior, resource use and normal radio/phone/camera interaction
still require the physical pass.

## Data and recovery

Manager stores archives, reports, profiles and activity under
`~/Library/Application Support/SyncScan Manager`. Use **Reports**, **Activity**
and **Settings** to inspect them; you do not need to locate files yourself.
Corrupt or incomplete sessions are preserved separately, never marked qualified,
and remain protected against reuse. Reinsert after an interrupted import: content
identities prevent duplicate records, and a committed import's development
handoff is recovered at restart. Unknown or mismatched vehicle associations remain
unassigned instead of guessing from filenames.

Metadata includes OS/release/architecture, fixed resource inventory, device,
library, executable and IPC names, and allowlisted homebrew version strings.
No vehicle or adapter requests, CAN transmissions, Bluetooth pairing, private
phone databases, credentials, general logs or process arguments are collected.
The imported findings may identify a later native-interface or original-MX
Bluetooth Classic/SPP pass; that pass is not yet executable and is shown as
awaiting qualification. MX+ is not a substitute for the original MX requirement.

## Storage-aware 0.4.0 pass

The collector verifies the originating USB and collection identity, write access
and capacity before bounded read-only storage inventory. It records per-partition
before/after measurements, skips internal cleanup and reduces collection when
RAM/internal storage cannot be established safely. Output streams directly to
USB with size/time limits; USB loss cannot redirect logs to internal storage.
Do not use Rescue audit media for the first discovery pass: actual APIM recovery
is unavailable. Factory cleanup, Gracenote/maps/voice removal and audio changes
remain disabled until separately qualified and authorized.
