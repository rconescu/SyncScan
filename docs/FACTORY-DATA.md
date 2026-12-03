# Official vehicle metadata and factory configuration

SyncScan Manager's onboarding adapter is
`tools/syncscan/vehicle_onboarding.py`. `onboard(home, profile, vin,
authorized=True, history=...)` performs a single Owner-authorized NHTSA decode
and checks the official Motorcraft As-Built entry point. Its returned summary
omits the VIN and configuration blocks. `status(home, profile)` reads that
summary without networking. Successful decodes are cached; onboarding does not
bulk harvest VINs, use third-party lookup services or issue vehicle commands.

## Sources and authorization boundaries

[NHTSA vPIC](https://vpic.nhtsa.dot.gov/api/) documents the flat
`DecodeVinValues` JSON endpoint. vPIC uses manufacturer-submitted VIN information;
it does not establish the currently installed equipment, current configuration,
APIM hardware, firmware or original factory configuration blocks. Empty fields
remain unknown. Preserve the returned decode error codes and error text, including
nonzero partial-decode results. NHTSA applies automated rate controls. SyncScan
makes bounded requests and does not retry around those controls.

The fixed HTTPS destinations are `vpic.nhtsa.dot.gov`, its official
`backend-vpic-api.nhtsa.dot.gov` redirect destination, and
`www.motorcraftservice.com`. The VIN goes only to the documented single-VIN
NHTSA template during this unauthenticated stage. There is no arbitrary-URL
interface. Redirects are not followed automatically; the NHTSA adapter allows
one validated redirect to the same official API template. No other destination
receives the VIN.

On 2026-12-03, a read-only request to the official
[Motorcraft As-Built page](https://www.motorcraftservice.com/AsBuilt) returned an
HTTP 302 directing the client to `/Home/Index` with an explicit requirement to
log in to access As-Built. SyncScan records **account required**. It does not
probe obsolete file endpoints, bypass authentication or CAPTCHA, extract browser
credentials, or claim that factory data was retrieved. An account gate does not
prevent NHTSA decoding, simulator work or other development.

The supported continuation is the official account/form workflow. The Manager
can present the official page for the Owner's account authorization. A legitimately
downloaded file can then enter `import_factory(...)` through a native file picker;
no shell commands or archive extraction are required. This adapter does not yet
share authenticated browser cookies or automate an authenticated Ford download.

## Private records and integrity

Records live beneath the Manager's private application-support
`vehicles/<profile-reference>/` directory, outside the Git repository. The adapter
rejects repository destinations, profile traversal and symlinked archive paths.
Directories use mode 0700; files use mode 0600. Writes are atomic and flushed.
The private identity record pins the exact VIN to its profile and records the
explicit official-destination authorization. Owner reports are retained as
historical or self-reported evidence, never promoted to current hardware facts.

The original vPIC response and its SHA-256 are retained privately. Unnecessary
fields, such as plant addresses, are excluded from the normalized summary. No
VIN is placed in process arguments, network error messages or public fixtures.
The system HTTPS client verifies TLS; verification is never disabled to repair
a host certificate-chain problem. Requests have a 25-second network timeout,
30-second process timeout and 1 MiB response limit. Session cookies, account
credentials and response diagnostics are not persisted by this transport.

An authorized factory file is parsed before becoming the retained `factory.ab`.
The strict existing XML reader verifies exact VIN association, rejects DTDs,
entities, unsupported XML encodings, duplicate addresses and invalid block syntax,
and uses the shared native block validator. Private normalized blocks and the
original SHA-256 are archived; the UI receives module/block counts and qualification
status. These checks establish association and byte syntax. They do **not**
establish a qualified Ford block checksum algorithm, factory originality or
restoration safety. No actual factory file was available at the account gate.

A factory baseline is distinct from the radio's current settings. Retrofits,
module replacements and later changes can make them differ. No current APIM
snapshot is collected by onboarding; comparison, Undo and restoration remain
unavailable until independently qualified evidence and the existing safety,
storage, recovery and authorization requirements are satisfied.

## Regression evidence

`tests/test_vehicle_onboarding.py` uses synthetic identifiers and authored XML
only. It covers explicit authorization, official URL restrictions, redirect
boundaries, missing metadata, source error codes, VIN association, bounded input,
private permissions, cache reuse, malformed configuration files, symlinks,
repository exclusions, and sanitized failures. Physical writes remain disabled.

## Creating the required Ford account

The official route was visually verified on2026-12-03: open the Motorcraft
As-Built link, choose the appropriate country/language if prompted, and select
**Register Today** on FordServiceInfo. This opens `login.ford.com` with three
stages: **Enter Email**, **Verify Email**, **Create Password**. The Owner chooses
the email/password, handles verification and reviews any terms directly with
Ford. SyncScan does not store credentials, request a subscription, purchase
service access or assume registration establishes every entitlement. After
sign-in, return to **Module Build Data (As-Built)** for the authorized read-only
vehicle workflow. Authenticated download integration remains a separate gate;
no factory file or actual checksum result is claimed before retrieval.
