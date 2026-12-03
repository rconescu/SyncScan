# Managed cache efficiency and preservation

`tools/syncscan/cache_maintenance.py` supplies read-only `audit(home)` and
explicitly authorized `deduplicate(home, authorized=True)` operations. Manager
can present the forecast and measured result. Neither action executes retained
software, changes the quota, touches private vehicle profiles or changes package
references. The source archives and extracted APPS images remain available.

## Controlled deduplication

Only SHA-256-named `.elf` files in the generated flat retained-ELF inspection
layouts are eligible. Both old `ford-…-analysis/elf` and newer
`ford-reference-<hash>/analysis/elf` layouts are recognized. Unknown paths,
symlinks, special files, foreign-owned files and inodes with aliases outside the
eligible cache scope are protected. Immutable CAS archives, images, manifests,
SQLite references, partial downloads and NativeLab runs are never deduplicated
or removed by this operation.

Every selected file is hashed against its content filename before any mutation.
Identical verified content on the same filesystem is shared using read-only
hardlinks. A temporary hardlink is checked and atomically replaces only the
redundant retained filename. Parent directories are flushed. Original names,
contents and analysis references remain valid. Content hashes are checked again
after replacement. An interrupted operation reports partial completion; the
previous target survives a failed atomic replace, and repeating maintenance is
idempotent. The retained source image can reconstruct independent files later.

Maintenance takes the existing per-UID NativeLab lock followed by the cache lock.
It fails without changes when either is active; it never stops a running guest
or polls indefinitely for access. Tests use isolated lock paths and do not
interfere with actual qualification. Traversal is bounded to 60,000 entries and
20 levels; retained verification is limited to 4,096 candidates, 256 MiB per file
and 1 GiB total initial content. No archive extraction is performed. Protected-path reports are capped and may
be truncated; report strings are not execution authority.

The ordinary inert ELF parser accepts regular hardlinks, so retained-file
reanalysis remains available. The generic extractor-oriented `dependency_plan`
still rejects hardlinked trees; maintenance does not weaken that boundary or
feed a retained shared tree into it. CAS staging restrictions also remain intact.
PackageCache accounting must count unique `(device,inode)` identities to avoid
charging a shared retained object once per filename.

## Measurements and limits

The first read-only audit found 1,146 retained ELF files across the two actual
reference environments and 398 duplicate content-name groups. Names alone gave
an **unverified forecast** of 131,448,939 redundant bytes. Full cache metadata
accounted for 7,382,764,104 apparent bytes; NativeLab run files accounted for
683,923,139 bytes. These initial values precede actual maintenance and new
qualification runs. The execution receipt records the verified before/after
measurements; an active guest must defer mutation rather than turn this forecast
into a reported saving.

Reports distinguish apparent pathname totals, unique-inode apparent totals and
`st_blocks` allocation estimates. APFS shared extents can make allocation
estimates overstate exclusive physical storage. The module therefore does not
claim a measured APFS free-space increase based on `st_blocks` alone. Hardlink
identity and reduced unique-inode bytes are directly verified. No APFS clone or
hardlink is introduced into a provider inbox that another application may modify.

Both original SYNC reference packages, images and their provenance/evidence are
protected. Unknown partials are retained: a filename or old timestamp is not
sufficient evidence that deletion is authorized. Existing PackageCache and
NativeLab ownership/retention policies remain separate. Navigation downloads and
automatic quota increases are not used to resolve capacity pressure.

## Regression coverage

`tests/test_cache_maintenance.py` uses authored inert bytes only. Twelve tests
cover forecasts, authorization, SHA mismatch, source preservation, symlink and
external-alias protection, active locks, interrupted atomic replacement,
idempotence, entry/depth/size limits, repository exclusions and private-vehicle
isolation. These are host filesystem tests; no physical APIM behavior is claimed.
