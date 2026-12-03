# Safety and privacy contract

Live vehicle I/O remains unavailable through version 0.4.0. Both live mode values are
rejected by the C safety and transport boundaries, regardless of authorization
fields. The HTTP server contains simulation actions only and binds to loopback.
It requires the exact Host/Origin, JSON and a custom header for mutation. It has
no Bluetooth/CAN transport. Internet-delivered inputs cannot issue vehicle commands.

Discovery is metadata-only, not an active diagnostic scan. No device nodes are
opened; no unsolicited messages, address scans, pairing, security access, session
changes, routines, DTC clearing, module resets, configuration writes or programming
occur. No firmware, bootloader, VIP, startup script, root partition, homebrew
application or persistent service is modified. No private databases or generic
system logs are read. Process names are collected without arguments/environment.

The legacy script only creates its fixed results directory inside its own USB package.
Manager discovery additionally stages its own scripts and notification text in
its private volatile `/fs/tmpfs/syncscan-<collection-id>` folder, and uses the
documented `/fs/tmpfs/status` graphical surface. These limited RAM writes do not
authorize persistent APIM modifications.
The production script refuses a non-QNX OS and a non-`/fs/usbN/SyncMyMod` path.
It does not prove mount provenance against an actively compromised APIM; that
requires an authenticated trust chain beyond the discovery package's scope.
It refuses repeat runs to preserve prior output. Unsupported commands and errors
are retained, never converted into successful qualification.

Simulator consequential operations enforce connection stability, explicit scoped
authorization, matching identity/revision, fixture firmware applicability, known
voltage, stationary vehicle, ignition and a verified pre-change backup. Failed or
ambiguous simulated writes are not retried. Read-back reconciliation records what
was observed and does not resend commands. Consequential service routines and
firmware programming have no executable implementation.

Future physical procedures require documented module applicability, stable power,
timeouts, operator authorization, an actual pre-change snapshot, read-back and
postcondition checks, and module-specific failure/recovery instructions. Defaults
remain read-only. A configuration difference is not grounds for restoration.
Unknown speed, voltage or identity must fail closed. Authorization and state
checks must be enforced at the transport dispatch boundary, not solely in the UI.

Immobilizer bypass, security circumvention, emissions/safety defeat and arbitrary
remote control are excluded. Firmware programming is separate and may never use
the original Bluetooth MX. Factory radio, phone, camera, climate, navigation and
emergency behavior must preempt the future app; no integration mechanism is
approved until that is measured on the installed build.

Do not upload returned data automatically. Keep raw discovery and VIN-associated
factory files local and outside Git. The ingestion format rejects extra files,
symlinks, special files, oversized output, duplicate entries, path traversal,
corruption and incomplete runs. POSIX cksum detects accidental corruption, not
authenticity; host SHA-256 identities do not prove a claimed target's identity.

Manager disk, archival, authorization and completion invariants are documented in
[MANAGER.md](MANAGER.md). Corrupt/incomplete data is archived as unverified and
never promoted to a valid discovery session or live capability.

Shared Park/freshness, partition budgets, durable transaction gates, scoped Undo,
warning dismissal and radio capability safeguards are specified in
[STORAGE-RECOVERY.md](STORAGE-RECOVERY.md). Discovery internal cleanup remains
empty/unqualified. Rescue media is audit-only; no physical restoration executor
is provided. No simulated or host receipt authorizes actual vehicle modifications.

## Permanent knowledge and security boundary

The immutable shared C security policy rejects unregistered/prohibited operations,
including raw imported configuration, combinations, services, Undo and recovery.
Unknown security fields are unavailable. Owner-authorized key programming is a
future separate qualification path, never a bypass. See DIGITAL-TWIN.md and SFKB.md.
