# APIM Digital Twin and package lifecycle

Release 0.5.0 preserves the three products and shared C99 engine. Native Manager
adds APIM Digital Twin, package/provider/cache reports, official interrogator
metadata import and Knowledge Explorer. The standalone native Simulator adds
full-vehicle and APIM-only scopes, each with stock or homebrew behavior models.
`tools/build_products.py --portable` builds both host-native C executables; the
radio source target remains `apps/syncscan`, with QNX adapters in `platforms/qnx`.
A macOS build does not qualify the QNX ABI, renderer, transport or physical radio.

## Replication and fidelity

`tools/syncscan/digital_twin.py` consumes allowlisted discovery metadata, creates
content-derived versioned replication manifests and logical partition overlays,
and resolves exact observed package versions through independently replaceable
providers. Discovery import automatically creates the associated stock plan.
Homebrew plans are separate. Unknown identity, ABI, package revisions, capacities,
configuration and dependencies remain explicit gaps. Official interrogator XML is
parsed with strict limits; raw XML, VIN, ESN, serials and certificates are not
archived. USB discovery archives remain preserved under the existing bounded
metadata contract. Only a preparation/profile/package triple establishes vehicle
association; a filename or unassigned collection cannot establish it.

Each profile has ten independent fidelity rows: application simulation, shared
production code, target ABI, genuine QNX, partial APIM hardware, factory application,
factory graphical environment, homebrew execution, APIM subsystem qualification
and physical qualification. The first two pass bounded APIM-only host contract
checks. All subsequent rows remain unexecuted. Edited manifest flags cannot promote
fidelity or deployment authority. Plans are not bootable disks or QNX filesystems.
The bounded copy-on-write virtual file model shares immutable bases and isolates
per-profile deltas/tombstones; its metadata maps are not mounted filesystems.
The overlay contains references/partition metadata and no factory image,
host device sharing or downloaded executable. No factory file is replaced.

APIM-only tests run no external module provider, CAN traffic, diagnostic scan or
PID stream. They exercise actual native motion/storage/audio/security logic and
isolated host installation/recovery adapters. Stock denies homebrew installation;
homebrew enables only that isolated contract fixture. Both remain synthetic.
The full-vehicle simulator retains virtual ECU and diagnostic regression coverage.

## Providers, acquisition and cache

Repository policy `data/providers.json` is the network/entitlement boundary.
Ford, CyanLabs and QNX access is explicitly blocked pending appropriate authorized
interfaces/entitlements. No token is extracted, license accepted or proprietary
payload acquired. Exact unavailable versions never select newer/older revisions.
Imported local files remain untrusted and cannot expand provider permissions.
Source-only FMods research contains two pinned MIT artifacts for an inert
acquisition probe; these are not radio runtime dependencies or FMods Installer.
See DIGITAL-TWIN-RESEARCH.md for current v3 API, licensing and QNX source evidence.

`tools/syncscan/packages.py` resolves dependency graphs, checks exact trusted
SHA-256/length, resumes bounded downloads with origin/range/validator checks,
monitors host capacity and atomically publishes shared immutable content-addressed
objects. Downloading never executes an installer. Archive inspection is metadata
only; traversal, links, special files and excessive entries/expansion are refused.
An independently pinned RSA/SHA256 verification helper is tested, but no vendor
signature trust store is provisioned: acquisition reports issuer signatures as
unverified. HTTPS or an MD5 does not establish publisher authentication.

Cache is private Application Support storage outside Git, shared across profile
references with environment/build/recovery purposes. Default quota is 8 GiB;
64 MiB host minimum plus 4 MiB recovery and journal budget are reserved in forecast.
These are Mac cache policies, not APIM partition thresholds. GC preserves every
reference and recovery reference cannot be released through generic eviction.
Hash-named abandoned partials older than 30 days are safely cleaned on restart.
New file copies and profile overlays are forecast; no speculative extracted size
or storage saving is presented as measured. Identical immutable objects are reused.
There is no complete image extraction, filesystem cloning or guest execution yet.

## Knowledge and security

SFKB authoritative JSON, provenance and license notices live in `data/sfkb`;
`tools/syncscan/knowledge.py` generates bounded indexed SQLite snapshots. Mac bundles
include the offline research index. Compact radio databases select only compiled,
exactly applicable production-qualified definitions; currently there are **zero**.
See SFKB.md for ingestion, conflict, masked combination and update/rollback policy.

`core/src/security.c` owns the immutable simulation executor and safe fixture field
registries. Unknown or prohibited operations cannot be enabled by imported data,
GUI controls, combinations, plugins, Undo, recovery or developer calls. Legitimate
key programming remains unavailable pending separately authorized procedures.
The policy prohibits security/immobilizer/authentication bypass, unauthorized key
or anti-theft changes, odometer manipulation, safety defeat and emissions defeat.
Park/stationary/freshness and storage/recovery prerequisites remain additional gates.
Host journal dispatch also verifies the immutable operation/target binding. Pure
masked comparison/planning has no transmit or physical mutation adapter.

## First physical pass and continuation

1. In Manager, choose the reference vehicle profile and prepare Discovery USB.
2. Keep the original OBDLink MX disconnected. With the vehicle safely parked,
   insert the USB and observe qualified-status caveats for the FMods screen path.
3. Remove it only after the explicit safe-removal completion message. Return it
   to the Mac; Manager verifies/archive-imports and builds the stock replication
   plan and durable repository handoff automatically.
4. Review exact missing components in APIM Digital Twin. API/license or runtime
   blockers never authorize a substitute. No installation or vehicle writes occur.

Repeat independently for the 2017 Explorer Sport after the F-150 evidence review.
Neither vehicle's results qualify the other. Older metadata passes are offered a
bounded reconstruction-inventory follow-up; active adapter passes remain blocked.
When software cannot model a peripheral, retain an explicit hardware-in-the-loop
qualification task. Genuine runtime execution requires licensed matching runtime,
BSP/toolchain and measured ABI. USB recovery remains audit-only until independently
qualified; QNX, USB, FMods and healthy hardware are prerequisites, not guarantees.
