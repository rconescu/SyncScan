# SFKB data rights and provenance

`definitions.json` contains 294 selected adaptations of **OBDb contributors'**
signal metadata, licensed under **Creative Commons Attribution-ShareAlike 4.0**.
The adapted OBDb records remain under that license. The full license is in
[LICENSE-CC-BY-SA-4.0.txt](LICENSE-CC-BY-SA-4.0.txt) and at
https://creativecommons.org/licenses/by-sa/4.0/ .

Sources and pinned revisions:

- https://github.com/OBDb/Ford-F-150/tree/de9a3142ade0280101e6137307f3eba7f03ef28b
- https://github.com/OBDb/Ford-Explorer/tree/bdd4b81b2990d938ff89c851472d2fa1b1fc709b
- https://github.com/OBDb/Lincoln-MKZ/tree/ec91139c36dce36c8f5baa58fb6fd3f5331d8038
- https://github.com/OBDb/Lincoln-Navigator/tree/01d4f950abf59c1f1d4e1a8f8f217c329cc9339d
- https://github.com/OBDb/Ford-Focus/tree/35b5981c0f69244ab71edde01f2e1ac540a75412

`curation.json` lists the exact selected signal IDs and upstream content/license
hashes. No upstream debug-only, private/security or odometer identifiers are
selected. Signed and null-range metadata, as well as source/debug applicability
constraints, are preserved without claiming physical support.

Changes: selected read-only signal metadata across five model repositories, independently normalized
identifiers, scaling and units into SFKB schema 1, and added explicit missing
hardware/firmware qualification, provenance and nonexecution gates. This is not
an endorsement by OBDb or evidence that either reference vehicle supports them.
OBDb requests product-launch contact; a release review must address that request
before product distribution. No contact message was sent by this implementation.

`research_notes.json` contains an independently written factual compatibility reference
to https://github.com/consp/apim-asbuilt-decode (GPL-3.0). No decoder code, lookup
tables or feature masks have been copied. It is references-only, excluded from
physical deployment and does not license reuse of that upstream implementation.

`fixtures.json` is independently authored synthetic SyncScan test data, kept
separate from actual Ford research counts. It describes no physical feature.

Seventeen additional independent research notes reference concrete owner-reported
F-150/Explorer behavior and official Ford/Lincoln factory capabilities without
copying forum/manual text or configuration recipes.
These are descriptive research leads, not normalized writable fields.

All other sources in `sources.json`, including public spreadsheets and forums,
are references-only. Their public visibility does not establish a redistribution
grant. No proprietary FORScan database or Ford/QNX binary is included. Authorized
local imports remain owner-local-only pending separate source and rights review.

Three additional records independently summarize manufacturer-documented oil-life
reset availability, prerequisites and visible completion evidence. They include
no diagnostic command, copied procedure sequence or executable service registration.
No configuration mask from an unlicensed spreadsheet or GPL lookup table was added.
