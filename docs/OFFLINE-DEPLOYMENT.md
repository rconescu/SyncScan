# Authenticated offline deployment

The production parser lives in `core/src/offline.c`, with its public contract in
`core/include/syncscan/offline.h`. Manager-side construction, private input and
reference activation live in `tools/syncscan/offline_deployment.py`. The format
is independently implemented in C99 and Python; no SDK, HTTP client, archive
extractor or downloaded code is needed for C verification.

## SSPK070 schema 1

All integer fields are little endian. Digests and authentication tags are raw
32-byte values, not hexadecimal text. Header size is exactly 128 bytes.

| Offset | Bytes | Field |
| --- | --- | --- |
| 0 | 8 | `SSPK070` followed by one NUL byte |
| 8 | 2 | Schema, exactly 1 |
| 10 | 2 | Category 1–8 |
| 12 | 4 | Record count 1–32 |
| 16 | 4 | Incoming generation, exactly current generation + 1 |
| 20 | 32 | Exact vehicle identity digest |
| 52 | 32 | Exact hardware/environment identity digest |
| 84 | 32 | Exact trusted current baseline digest |
| 116 | 8 | Total payload-data bytes, at most 32 MiB |
| 124 | 4 | Flags: 0 for the initial generation; 1 for later incremental changes |

After the header, each record has a 104-byte descriptor immediately followed by
its payload: 64 bytes of NUL-padded ASCII name, 8 bytes of data length and 32 bytes
of SHA-256. The final 32 bytes are HMAC-SHA256 over every preceding byte. The next
baseline digest is SHA-256 of the entire authenticated container, including its
tag. An authenticated reference Undo creates a new trusted state head and advances
the generation instead of allowing a stale package to replay.

Names must start with an ASCII letter or digit and contain only letters, digits,
dots, underscores or hyphens. Paths, separators, `..`, controls, non-ASCII names,
missing terminators, nonzero padding and case-insensitive duplicate names are
rejected. There are no executable hooks, scripts, symlinks, archive traversal or
caller-controlled extraction destinations in the format. Files remain data until
a separate, qualified lifecycle adapter permits their use. Unknown categories,
unknown flags, wrong identities, altered hashes, wrong keys, trailing bytes and
unsupported schemas fail closed.

Categories are independently versioned data updates:

1. Application.
2. Vehicle profile.
3. Factory As-Built.
4. Knowledge database.
5. Diagnostic definitions.
6. Service definitions.
7. Gauge definitions.
8. Recovery package.

An incremental category update retains unaffected categories and unaffected file
references. It need not reinstall the application. The whole state generation
and baseline are bound to prevent applying a delta to the wrong previous state.
Storage and operation-specific compatibility remain additional prerequisites.

## Trust boundary

The 32-byte HMAC key is independently provisioned and is never included in the
container. `private_key(path, create=True)` creates/reuses a private 0600 key in
an owned private directory outside Git. A key extracted from a package cannot
become trusted. HMAC authentication is not a Ford signature, a vendor license,
a claim of physical compatibility or an enrollment mechanism. Physical APIM
trust provisioning is not qualified, and the Manager plan says so explicitly.
Authentication does not encrypt payloads; VIN-associated payloads remain private
Manager/authorized-media data and must not enter the repository.

The C API is a read callback, not an extraction callback. It reads in 4 KiB
chunks, uses bounded stack storage, verifies each file hash and the complete
HMAC, requires EOF, and clears the result on failure. It exposes no payload to
a mutation callback before authentication. The reference CLI adapter can first
snapshot a bounded input and verify it before extracting from the same immutable
bytes; this prevents a changed media file between verification and extraction.
MAC comparisons are constant time. The hash/HMAC code is an independent C99
implementation of SHA-256 and HMAC, checked against standard vectors from
[FIPS 180-4](https://csrc.nist.gov/pubs/fips/180-4/upd1/final),
[RFC 2104](https://www.rfc-editor.org/rfc/rfc2104) and
[RFC 4231](https://www.rfc-editor.org/rfc/rfc4231).

## Manager APIs

- `create_bundle(files, key=..., vehicle=..., hardware=..., category=...,
  generation=..., base_digest=...)` returns bounded authenticated bytes. File
  inputs are bytes or no-follow regular-file paths.
- `verify_bundle(source, ...)` returns metadata only after full verification.
- `factory_files(home, profile)` accepts only a retained, source-hash-verified
  factory archive pinned to that profile's private VIN. It emits private original
  XML and provenance with a vehicle digest. Factory originality, current vehicle
  state, checksum qualification and restoration permission are separate facts.
- `plan(home, profile, category)` is the native Manager's physical planning report.
  All physical packages remain blocked pending independently qualified target ABI,
  hardware identity, trust provisioning, partition budgets and recovery path.

No Owner factory data was fabricated or committed. The factory-payload regression
uses an authored synthetic VIN and XML. No package or imported definition can
register a physical diagnostic executor or override the existing permanent
security and fresh-Park policies.

## Transactional reference activation

`activate`, `recover` and `undo` require the literal `simulation=True`, operate
only within an owned private home/temporary reference directory, and reject
repository, radio, USB and protected-system roots. They never execute a payload
or issue vehicle commands. This is a host/reference filesystem adapter, not an
APIM installer or physical rescue qualification.

Before staging begins, an integrity-checked durable journal records the old and
intended state. Files are flushed into an owned staging directory, hashes are
read back, and immutable content objects are published. The last-known-good
pointer is committed before atomic activation of the new authenticated current
pointer. Completion requires pointer/file read-back. Interrupted outcomes remain
indeterminate and block new updates until explicit reconciliation/recovery.

Recovery accepts only the exact recorded before/intended target state. It checks
the previous files before restoring a pointer, resumes an interrupted restoration
using the same recovery transaction, and becomes idempotent once restored. A
corrupt new installation may restore verified previous data; corrupt recovery
data blocks restoration. Unexpected staging files are preserved for review.

Scoped Undo restores the selected activation's actual previous file references,
preserves later unrelated category/files, and refuses intervening changes to the
affected files. Undo has its own durable transaction and a new generation.
Objects and unresolved recovery records are never silently deleted. Reference
limits are 128 MiB by default, 8 MiB reserved staging/journal/recovery capacity,
64 journal records and 4 MiB journal bytes; exhaustion blocks new mutations.
These are conservative reference limits, not measured physical APIM budgets.

## Evidence and remaining limits

`core/tests/test_offline.c` tests NIST/RFC vectors, all eight categories,
byte-at-a-time streaming, every truncation boundary, malformed names, wrong
identities, bounds, replay, corrupted MACs and hashes. Checks remain active in
Release builds. `tests/test_offline_deployment.py` verifies Python/C parity,
private factory association, independent update retention, five interruption
points, interrupted restoration, repeated recovery, Undo conflicts, active-file
protection, symlinks, unowned directories and insufficient storage. The parent
qualification campaign records actual ARM execution separately.

Physical QNX activation, key enrollment, startup registration, trusted physical
vehicle identity/state, power-loss durability and the independent rescue path
remain unqualified. The parser and reference adapter do not weaken those gates.
