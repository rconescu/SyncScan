# SyncScan Ford Knowledge Base

SFKB is a repository-owned, offline research and qualification system. Its
versioned definitions live in `data/sfkb/definitions.json`, source registry in
`sources.json`, published schema in `schema.json`, reference-only notes in `research_notes.json`, and separate synthetic
fixtures in `fixtures.json`. `tools/syncscan/knowledge.py` validates/imports data,
creates compact SQLite indexes and performs offline masked comparison/planning
through the production C security and bitfield engine. Manager exposes the
research report; no imported record registers a production executor.

## Current evidence

There are **113 unique normalized PID definitions** and **11 separate research
notes**. Coverage is 22 F-150, 19 Explorer, 24 Lincoln MKZ, 24 Lincoln Navigator,
and 24 Ford Focus PID records (65 Ford / 48 Lincoln). These are read metadata
for tires, battery, engine speed/load, temperatures, fuel level/trim, pressure and
related passive quantities, with explicit source request/response identifiers.
They are not 113 hardware-qualified or executable vehicle functions. There are
**0 real configuration-field recipes**, **0 conflicts**, and **0 simulator-,
hardware- or production-qualified real records**. Twenty-two sources are
registered. The 11 reference notes separately cover APIM layout, F-150
window/seat/temperature features, Explorer climate/cluster/display/lighting and
Lincoln factory audio capabilities. One synthetic multi-module fixture remains
separate from all real coverage counts. Missing hardware/firmware/platform
applicability remains unknown.

`curation.json` records the exact upstream commits, source/license hashes,
selected signal IDs and normalization entry point. The five reviewed OBDb inputs
are selectively adapted, not copied wholesale. Duplicate upstream IDs,
debug-only signals, unavailable response IDs and unsupported map/expression
formats are excluded. Curated source lists are reproducible from their pinned
public URLs using `normalize_obdb`; runtime use does not require the internet.

The five selected OBDb repositories explicitly license their data CC-BY-SA-4.0.
Upstream commits and input hashes are pinned in the source registry. Attribution,
share-alike and modification notices are retained in `data/sfkb/ATTRIBUTION.md`.
The organization requests contact before a product launch; release review must
address that request. No email was sent. The consp APIM decoder is GPL-3.0, not
MIT; no code or tables are reused. Other supplied community sheets, forum posts,
CyanLabs/alternate databases and the Ford VIN service remain references-only.
Automated access does not confer a right to redistribute their content.

## Definitions and qualification

Every definition includes manufacturer/model/platform/year ranges, explicit
hardware/firmware applicability and equipment, module identities, bit widths,
masks, values or numeric bounds, checksum profile, ordered multi-module fields,
dependencies/conflicts, security classification, recovery classification,
provenance/revision/attribution/license, confidence and evidence. Extensible kinds
include configuration, combinations, PIDs, DTCs, services, modules and capabilities.
Unknown fields cannot become executable by changing a JSON classification.

States are discovered, parsed, normalized, corroborated, conflicting, simulator
validated, hardware validated, production qualified, unsupported and prohibited.
Importers reject claimed hardware/production qualification and normalize all
accepted candidates to unreviewed local data. They return a reviewable diff and
content-change hash, never modify authoritative source files or promote a
candidate. Corroboration and promotion require later explicit reviewed evidence;
no external importer can perform them. Conflicts retain both claims. Shared
addresses/masks with potentially overlapping applicability are compared; analysis
has a hard work bound rather than permitting an untrusted catalog to exhaust CPU.

The current immutable `PRODUCTION_QUALIFIED_IDS` registration is empty. A runtime
state string, license grant, simulated result or Owner approval cannot create an
executor. Published records therefore remain informational, including read-only
PID metadata; they confer no transport authority. The native security policy
rejects prohibited/unknown security classes. The host bridge also queries the
immutable native operation registry without dispatching commands; registered
fixture operations are permitted only in simulation, and imported operation
names never gain physical authority. Planning requires an actual Boolean
`simulated=True`; truthy strings or integer values are rejected. All physical mutation routes remain
unavailable. Native Park/stationary guards and transaction/recovery authorization
remain independently required wherever actual executors eventually exist.

## Ingestion and comparison

Authorized local adapters support bounded structured JSON, a documented CSV
column subset, authorized Google Sheets CSV exports, single-sheet minimal XLSX,
explicit SFKB XML, and selected OBDb JSON. The OBDb adapter requires a reviewed
CC-BY-SA source/vehicle association and an explicit bounded selection of signal
IDs. It refuses missing or duplicate selections rather than substituting another
PID. Only explicit ordinary service-22 read identities with known response IDs
and supported scalar formats are normalized. Security/private identifiers,
debug-only entries, arbitrary expressions and enum maps are rejected. Imports
still become owner-local unreviewed candidates; the source license does not
promote physical authority.

Scalar metadata retains signedness, null boundaries, scale/offset, units, bit
width/offset and source/debug year constraints. Debug filters are preserved as
upstream evidence; their exclusion/disjoint semantics are never converted to a
positive compatibility grant. Contradictory decoding of the same response field
with potentially overlapping applicability is an explicit conflict. Separate
bits, vehicles and documented nonoverlapping scopes remain distinct. Reference
notes include their factual claim in semantic deduplication, avoiding accidental
collapse of unrelated factory capabilities into one record. XLSX formulas, macros, embedded objects, external links,
ZIP traversal/symlinks, duplicate names and excessive expansion are rejected;
XML DTDs/entities/deep trees, duplicate JSON keys, nonfinite values, malformed
hex/masks, oversized records and symlinked files are rejected. Imported text is
never executed. No scraper, private API token or authenticated export bypass is
implemented. A source URL in the registry does not authorize unattended scraping.

Ford factory XML snapshots reuse the existing VIN-associated As-Built parser;
VINs are not retained in the SFKB snapshot result. Owner-exported ABT and strict
snapshot JSON are also supported. ABT supports explicit hexadecimal blocks and
semicolon comments, never guesses wildcard values or repairs checksums. The
optional APIM additive checksum is an independently implemented file-format
check, not physical qualification or a write authorizer. Other checksum variants
remain unqualified. Snapshot content stays local; no VIN harvesting occurs.

Bitwise comparison reports changed bits and candidate correlations, never causal
feature conclusions. Offline combination planning requires exact synthetic
applicability, complete original blocks, nonoverlapping masks, no unresolved
conflicts/dependencies, and qualified fixture recovery. Each ordered change uses
`ss_masked_field` from the production C core to preserve unrelated bits. Plans are
always explicitly nonexecutable. They do not perform writes or bypass the durable
transaction engine. Real multi-module execution remains blocked pending complete
hardware/protocol/order/reset/verification/recovery qualification.

## Offline databases and updates

SQLite generation indexes titles and module/address lookup, retains provenance,
checks integrity, fsyncs a temporary file and atomically replaces the destination.
Research indexes are capped at 16 MiB; deployment indexes at 256 KiB. The current
124-record research index measures 286,720 bytes, and the intentionally empty
deployment index 32,768 bytes. Repository SFKB data totals 392,853 bytes. The Mac research catalog remains
unqualified for APIM deployment. Deployment
selection requires a profile, licensed redistribution, exact applicability,
hardware/production evidence and immutable production registration. **The current
deployment catalog is empty**, intentionally; a generated empty index is not a
qualified radio database. Raw forum pages, complete sheets and unrelated research
are never bundled for the APIM. Extensive research remains on the Mac.

A SHA-256/size/profile/schema manifest accompanies each index. `verify_database`
checks against a previously trusted manifest using a private immutable read-only
copy. A hash supplied by an untrusted source is not authentication. Update/rollback
planning verifies both indexes and matching target profile, preserves the previous
version, and remains nonexecutable until a qualified target adapter, storage budget
and centralized transaction authorization exist. No physical database update or
rollback is claimed. Incremental delivery currently means reviewed definition
hash/diff planning; binary delta application is not implemented.

## Qualification and remaining physical work

`tests/test_sfkb.py` covers schema and promotion rejection, direct native security,
masked preservation, conflicts, missing applicability, recovery/dependency gates,
authorization, parser attacks, SQLite integrity/budgets and snapshot comparison.
Synthetic tests are not physical Ford evidence. F-150 and Explorer hardware,
firmware, diagnostic transport and every candidate definition need independently
obtained reference discovery and staged hardware qualification before activation.
