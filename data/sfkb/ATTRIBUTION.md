# SFKB data rights and provenance

`definitions.json` contains six selected adaptations of **OBDb contributors'**
signal metadata, licensed under **Creative Commons Attribution-ShareAlike 4.0**.
The adapted OBDb records remain under that license. The full license is in
[LICENSE-CC-BY-SA-4.0.txt](LICENSE-CC-BY-SA-4.0.txt) and at
https://creativecommons.org/licenses/by-sa/4.0/ .

Sources and pinned revisions:

- https://github.com/OBDb/Ford-F-150/tree/de9a3142ade0280101e6137307f3eba7f03ef28b
- https://github.com/OBDb/Ford-Explorer/tree/bdd4b81b2990d938ff89c851472d2fa1b1fc709b

Changes: selected six read-only signal descriptions, independently normalized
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

Five additional independent research notes reference concrete owner-reported
F-150/Explorer behavior without copying forum text or configuration recipes.
These are descriptive research leads, not normalized writable fields.

All other sources in `sources.json`, including public spreadsheets and forums,
are references-only. Their public visibility does not establish a redistribution
grant. No proprietary FORScan database or Ford/QNX binary is included. Authorized
local imports remain owner-local-only pending separate source and rights review.
