# Vehicle scan USB

## Primary scan: Ford GB5T-14G386-AD

Open **SyncScan Manager → USB Manager**, select the vehicle and intended drive,
then **Prepare Scan USB**. Documented applicability is SYNC 3.4.20282–3.4.23188.
No jailbreak is required. Manager obtains the original 47,192-byte utility from
Ford's public distribution URL, checks pinned SHA-256 and published MD5, builds
standard Ford media, verifies installed files, flushes and ejects. Proprietary
payloads are downloaded privately, never included in Git or the application bundle.
Ford scans use MBR/exFAT, following Ford’s current SYNC 3 instructions. Existing exFAT is reused; FAT32 requires explicit formatting approval. Erasure always needs a separate, initially
unchecked, exact-device confirmation. The utility is small; navigation packages
are not downloaded. Ford and FMods root entry points are never combined. Earlier
Manager packages and successfully archived results move to inactive USB history.
Unknown installation files and unimported results are protected.

The root contains `autoinstall.lst`, `DONTINDX.MSA`, a private scan-association
receipt, and `SyncMyRide/GB5T-14G386-AD_1606255780000.TAR.GZ`. The entry list follows
CyanLabs' public TOOL generator (`SYNCGen3.0_ALL_PRODUCT`, `Options=AutoInstall`).
Ford's unmodified utility uses small internal cache/temp files, including its own
interrogator cache and decoding description. It is not a zero-internal-write scan.
It contains no SYNC application update, reformatter, cleaner or jailbreak repair.

Park outdoors, apply the parking brake, keep the engine running and allow SYNC
to start. Insert USB and follow the radio's completion message. If no message
appears within one minute, or an error appears, stop the attempt: leave USB
connected, shut the parked vehicle down normally, open the driver door and confirm
SYNC is fully off before retrieving USB. This is an abort limit, never completion
proof. Do not perform a Master Reset or substitute other utilities automatically.
Return USB with Manager open. No physical compatibility is claimed before a
successful radio receipt.

Returned `SyncMyRide/Sync_*.xml` files are bounded, parsed without DTD/entity
execution, associated with the prepared vehicle and checked against its saved VIN
where present. The original is hashed and privately archived, then normalized into
radio/package/storage reports and the Digital Twin. Repeated imports do not replace
newer results. Current APIM DE00–DE06 data has **no As-Built checksums** and is not
factory Motorcraft data or restoration authority. Duplicate partition aliases are
retained as observations but excluded from installation capacity decisions. QNX,
processor/ABI, live homebrew state, CAN signals and notification execution still
require supplementary evidence. A private durable handoff is written automatically;
no active Codex session manipulation is used. The existing explicit continuation
action is available under Development → Continue Development With Scan Results.

Ford specifies exFAT for SYNC 3 in its [current USB update instructions](https://www.ford.ie/support/how-tos/sync/troubleshooting/how-do-i-troubleshoot-usb-installed-sync-software-update-issues).

Sources: [utility guide](https://community.cyanlabs.net/t/apim-interrogator-utility-create-interrogator-log/1856),
[package record](https://cyanlabs.net/fhub/sync3/sw-db/?ivsu=GB5T-14G386-AD).

## Separate homebrew entry test: 0.5.3

Available only through **Development → Homebrew Entry Test**. It requires an
already operational FMods Installer and does not install or repair any prerequisite.
Its minimal `SyncMyMod/autoinstall.sh` writes fixed bounded STARTED evidence before
optional checks. Missing utilities produce a failure report where USB remains
writable. Metadata commands have output/time bounds. No comprehensive collector,
cleanup, persistent installation or vehicle request runs. No unknown USB code is
sourced. The documented `/fs/tmpfs/status` surface is attempted only if an existing
regular file is present; no renderer is launched. Display remains unverified.
Use the normal shutdown contingency above; a script exit or generic FMods Done
message does not establish safe removal. Entry reports import separately and do
not become a qualified hardware inventory.

The failed physical 0.5.2 media was archived before replacement. It deliberately
had no notification path and could exit before STARTED due to early dependency /
capacity checks. Missing Installer after the SYNC update is a plausible independent
cause, not a confirmed diagnosis. FMods' FAQ documents daemon loss after updates,
while jailbreak/Tools may survive. Any maintenance is a separate reviewed operation.

The retained 0.5.1 collector and 0.5.2 prerequisite gate remain in source and tests;
they are not activated by the new entry test. No later vehicle stage is authorized
by a successful scan.

## Recovering a returned scan

Do not reprepare a USB merely because import reports a problem. Manager privately
preserves candidate files before interpretation. Genuine unavailable responses may
contain XML-forbidden controls or the literal `Blank`: entire affected responses
are classified unavailable, while intact software/storage information is retained.
Malformed markup, entities, linked files and unsupported values remain rejected.
A saved scan with a vehicle mismatch can be reassociated only after choosing the
correct vehicle and passing the saved identity check. Individual bad files do not
stop other valid files. Transient reads receive three bounded native retries.

If the original scan lacks hardware identification, **Collect Missing Radio
Information** selects the documented alternate Ford AC utility for a spare USB.
This is a separately reviewed information scan, not an application update, cleanup,
Master Reset or homebrew repair. The returned original USB must remain unchanged
during recovery. AD remains the standard path for other vehicles. AC compatibility
is documented fallback guidance, not a successful physical receipt on this radio.
No follow-up is required to recover information already present in the first scan.

Fallback source: [publisher's compatibility guidance](https://community.cyanlabs.net/t/apim-interrogator-utility-create-interrogator-log/1856/1),
[AC package record](https://cyanlabs.net/fhub/sync3/sw-db/?ivsu=GB5T-14G386-AC).
