# Storage, recovery and radio research

Evidence reviewed 2026-12-03. This is an engineering research record, not a
physical qualification receipt. No factory package, Ford utility, QNX image or
vehicle data was downloaded; no radio modification was performed. Research
labels below describe evidence, not permission to execute an operation.

## Storage layout and exhaustion

The CyanLabs maintainer's [RWData incident investigation](https://community.cyanlabs.net/t/apim-sync-settings-not-saving-ver-err08-errors-cannot-perform-master-reset-or-upgrades-updates-solved/8858)
connects full `/fs/rwdata` with settings that do not persist, failed updates and
VER_ERR08. Its example has rwdata at 1.2G, images at 25G, and a separate Nuance
mount; those are observations from that example, not a universal layout. It
identifies `fordlogs`, `slogs` and `dumps` as accumulation locations and reports
a Ford remedy for particular builds/log conditions. Neither a folder name nor
that report qualifies deletion of a file currently in use on this APIM.

SYNC units have different capacities, navigation content and generations.
The [APIM hardware database](https://cyanlabs.net/fhub/sync3/hw-db/) is a research
index; part-number matching must be corroborated with measured storage and
runtime facts. Vehicle model year alone cannot establish the installed APIM's
generation, particularly after replacement or retrofit. Raw eMMC capacity does
not describe the free space of a writable partition.

Treat each measured mounted filesystem as an independent storage resource:

| Candidate location | Investigation purpose | Protection decision before qualification |
|---|---|---|
| `/fs/rwdata` | Writable user data, application data and logs | Shared/private: metadata only; never sweep it |
| `/fs/images` | Installed package/image storage and potential installer pressure | Protect images; no assumed writable staging |
| `/fs/Nuance` and child mounts | Voice/Gracenote-related resources | Preserve every resource and mounted image |
| `/fs/sd/MAP` and child mounts | Navigation image mounts | Preserve; mount free space may describe an image, not reclaimable eMMC |
| `/fs/mp` | Platform-specific mounted resources | Unknown/protected until identified |
| `/fs/tmpfs`, `/tmp` | RAM/temporary storage candidates | Confirm actual mount/device; never assume `/tmp` is RAM or disposable |
| Homebrew paths | Loader/tools/application storage | Discover names/versions and bounded metadata; no generic removal |
| Boot/system/recovery areas | Boot and recovery dependencies | Never modify or image during discovery |
| Originating `/fs/usbN` | Discovery and external evidence | Verify identity, mount, write success and available capacity repeatedly |

Paths are candidates, not declarations that all exist or have the same meaning.
Record source device, filesystem type, flags, total/available blocks, observation
time and confidence. Distinguish nested mounts from directories, aliases from
independent partitions, read-only package images from backing storage, and
removable media from internal resources. Do not add their capacities as if each
represented independent free eMMC. Unknown flags or failed measurements remain
unknown, not zero or an implicit success.

QNX documents [`fstatvfs`](https://qnx.com/developers/docs/7.0.0/com.qnx.doc.neutrino.lib_ref/topic/f/fstatvfs.html)
as a filesystem information interface, including available blocks; inode/free
file values vary by filesystem. Its ABI and large-file variants must match the
measured target. The [QNX 6.5 Power-Safe filesystem documentation](https://qnx.com/developers/docs/6.5.0SP1.update/com.qnx.doc.neutrino_utilities/f/fs-qnx6.so.html)
describes copy-on-write snapshots and synchronization requirements. A successful
rename, a process exit or a timer is not evidence of durable commit; device
flush support and actual mount options matter. Do not change those options to
make a transaction appear durable. A modern QNX manual is not proof that this
APIM uses the same filesystem or interfaces.

## Cleaner applicability and authorization

The [CyanLabs utility documentation](https://cyanlabs.net/docs/syn3updater/tabs/utility/)
offers RWData cleaning, Gracenote removal and smaller voice packages. It explicitly
notes that autoinstall needs room to unpack a package; compressed size is not
the peak installation footprint. These facilities are operations on the radio,
not read-only discovery prerequisites.

The [maintainer's September 2023 announcement](https://community.cyanlabs.net/t/is-there-a-programmatic-way-to-delete-the-logs-in-rwdata/10604/16)
identifies the Ford-released RW Data Cleaner integrated into Syn3 Updater.
The [utility catalog entry](https://cyanlabs.net/fhub/sync3/sw-db/?ivsu=PU5T-14G386-BB)
lists `PU5T-14G386-BB`, version 1.0, a 3.20KB download. This does not establish its
complete deletion scope, prerequisites, target-version acceptance, rollback,
active-file handling, privacy effects or redistribution rights. It is not
bundled or automatically executed by SyncScan. A checksum in a download database
does not substitute for an authenticated release or a license.

The historical incident page also contains wildcard recursive log-deletion
examples. SyncScan deliberately does not adopt those scripts: the present
directive requires file-specific qualification, active dependency protection,
external evidence handling and explicit authorization. Never translate an
apparent log extension into proof that content is disposable or nonsensitive.
Do not copy existing general logs, crash contents, databases, settings or pairing
records merely to preserve evidence; capacity/count/age metadata is sufficient
for this discovery pass. An unreadable or actively changing candidate is protected.

[Syn3 Updater's source license](https://github.com/CyanLabs/Syn3Updater/blob/main/LICENSE)
is GPL-3.0. That license concerns the updater source; it does not grant rights to
redistribute Ford packages or proprietary runtime files. No updater source is
copied into SyncScan. An independently written policy can reference documented
interfaces while keeping downloaded package execution disabled.

The first Owner authorization must describe housekeeping precisely. For the
unmeasured APIM, the qualified internal deletion allowlist is empty. Discovery
may inventory and report candidates but must skip factory cleanup, explaining
why. Later cleanup needs a versioned rule with exact target applicability,
regular-file/no-follow identity, allowed ownership/type, inactive status,
dependency exclusion, bounded size/age, explicit authorization, before/after
partition readings and a recoverability classification. No recursive arbitrary
path, wildcard, imported command or shell instruction can be a cleanup rule.

## Storage budget and optimization decisions

There is no sourced universal safe free-space threshold across all APIM layouts.
Use platform-specific, evidence-qualified reserve policies. Until a target is
qualified, physical installations/modifications fail closed. A simulator reserve
is a fixture, not a Ford recommendation. Read-only metadata collection can be
reduced or refused when storage measurements, USB capacity or bounded RAM
staging cannot be established safely.

Budget each affected writable partition using measured peak simultaneous live
allocations: compressed staging if internal, expanded new files, still-live old
files, extraction scratch, rollback snapshot, unresolved journals, metadata/
filesystem overhead and reserved runtime/recovery capacity. Deduct space only
after a verified release; do not count a proposed removal as available space.
Streaming/external staging can reduce one term but does not remove atomic
replacement or recovery requirements. CoW and open-file semantics can prevent
unlink from immediately reclaiming blocks. Record actual before/after capacity
separately from estimated package size, and allow negative measured savings.

| Candidate operation | Evidence status | Savings and lost functionality | Executable status |
|---|---|---|---|
| Abandoned SyncScan-owned temporary files | Architecture/testable rule | Only identity-verified inactive owned files; measure before/after | Platform adapter qualification required |
| Factory logs/crash dumps | Documented accumulation | Unknown until metadata inventory; evidence may be sensitive | Blocked; no blanket deletion |
| Ford RWData Cleaner | Documented named utility | Exact effects/recovery not verified | Blocked; separate authorization and lawful acquisition |
| Gracenote removal/restoration | Documented updater facility | Optional metadata/artwork loss; installed savings unknown | Blocked pending target/restoration qualification |
| Smaller voice package | Documented updater facility | Languages/features may be lost | Blocked pending matching language/package dependencies |
| Regional maps | Documented beta generator | Geographic coverage loss; actual reclaim unknown | Planning only; license and non-reformat path unqualified |
| Unused homebrew | No installed inventory yet | Unknown dependencies or factory integrations | Blocked until manifest/backup/restore qualification |
| Navigation image/file deletion | No safe generic procedure | Risk of missing base data/licenses or orphaned mounts | Unsafe; do not offer |
| Clearing user partition or reformatting APIM | Destructive/incompatible generations | Settings, personal data and system integrity risk | Excluded from discovery/optimization |

## Gracenote and voices

Gracenote is an optional local music-information database: it can fill in artist,
album/genre details and, on applicable systems, missing album artwork. It is not
the navigation map. Ford's [SYNC 3 settings manual](https://www.fordservicecontent.com/Ford_Content/vdirsnet/OwnerManual/Home/Content?ProcUid=G1857717&Uid=G1858976&buildtype=web&countryCode=USA&div=f&languageCode=en&moidRef=G1733539&userMarket=USA&vFilteringEnabled=False&variantid=6130)
documents Gracenote metadata management/database version as well as equipment-
dependent sound controls. Ford's [2016 SYNC 3 supplement](https://www.fordservicecontent.com/Ford_Content/Catalog/owner_information/C346_CF3_SYNC3_English_Owner_Manual_Supplement_Print1_March_2016_F1EB_19C104_AA.pdf)
describes artwork fallback from Gracenote. Turning its feature off is not package
removal and is not evidence of freed storage. Effects on voice media selection,
indexing and artwork must be checked against the installed build.

The [NA Gracenote catalog entry](https://cyanlabs.net/fhub/sync3/sw-db/?ivsu=4U5T-14G423-CC)
lists `4U5T-14G423-CC`, a 564.23MB compressed download. That is neither measured
installed size nor promised recovered capacity. Restoration requires the lawful
compatible package, enough peak storage and verification of media behavior.
Keep the original package identity/version and supported restoration path in
the transaction before allowing a future removal.

The [IVSU naming reference](https://community.cyanlabs.net/t/sync-in-vehicle-software-update-ivsu-file-naming-convention/5579)
distinguishes system voice (`14G391`), map (`14G421`), navigation voice (`14G422`),
Gracenote (`14G423`) and map license (`14G424`) packages. Voice generations and
language sets differ. Preserve required recognition, guidance, accessibility and
selected languages; do not infer a safe replacement from the smaller archive.
Older community language tables disagree on some suffix assignments, so exact
package metadata and functional verification take precedence over a suffix guess.

## New England / northeastern navigation

The [CyanLabs cut-down map generator](https://cyanlabs.net/fhub/sync3/maps-generator/)
advertises regional subsets using a generated key and labels the facility beta.
It warns about MY20 region changes and 8GB units. A generator key is not a general
license to redistribute maps, nor proof that installed map images can be removed
in place. SyncScan neither generates keys nor downloads/repackages map payloads.

The [maintainer's geographic listing](https://community.cyanlabs.net/t/which-countries-are-included-in-row-maps/6979)
describes North American discrete packages and Canada/Mexico separately; ROW is
not a smaller northeastern US alternative. Its EU common/extension requirements
must not be applied blindly to a North American release.
The [NA package explanation](https://community.cyanlabs.net/t/maps-only-update-error-sign-err01/13209)
identifies NA common (`CA`), extension (`CB`), northeast (`CF`) and Canada (`CH`).
The [cataloged northeast example](https://cyanlabs.net/fhub/sync3/sw-db/?ivsu=4U5T-14G421-CFF)
is labeled North East and 1.10GB download for that older revision.

The smallest **research candidate**, not a qualified install plan, is the matched
NA common + extension + northeast set, required navigation voice and an authorized
matching license; add the Canada set if Canadian coverage is requested. No
state-only/New-England-only package was established. Exact NH/ME/VT/MA/CT/RI and
NY boundary coverage, cross-region route continuity and Canada dependencies have
not been verified from a release coverage manifest. Therefore the app must say
that the minimum supported combination is still unqualified, not promise these
three packages as sufficient for the Owner's vehicle.

The [NA 2.25 announcement](https://community.cyanlabs.net/t/na-2025-released-2026-maps-add-to-syn3-updater/25911)
lists the 2025 maps released in 2026: map suffix revision J, three navigation
voice packages revision R, and `4U5T-14G424-CJ` marked ESN locked. It is not a
claim that the Owner holds an applicable license. Ford's [map update support](https://www.ford.ie/support/how-tos/ford-technology/navigation/how-to-get-sync-navigation-map-updates)
uses vehicle-specific update eligibility. [Ford/NNG's guide](https://ford.welcome.naviextras.com/guide.html)
also conditions content availability on vehicle identification/entitlement; that
regional NNG workflow does not establish interchangeability with NA Telenav.
Factory package acquisition, entitlement, actual installed footprint, compatible
replacement without APIM reformat, and rollback all remain prerequisites.

## Audio and Radio Enhancements

Ford documents bass/midrange/treble, balance/fade, occupancy and equipment-
dependent stereo/surround controls. These do not establish programmable graphic
or parametric EQ, a control API, frequency/Q adjustment or ten independent bands.
The portable architecture must distinguish tone controls, factory profile
selection, graphic bands and parametric filters instead of relabeling one as
another. Supported channels/ranges/presets must come from a qualified capability
descriptor, with raw values bounded again in the production engine.

The manufacturer [OBDLink module support reference](https://www.obdlink.com/wp-content/uploads/2019/09/manufacturer-specific-enhanced-diagnostics-support.pdf)
names ACM, APIM and DSP as distinct Ford modules, with availability varying by
year/options. This is an identity taxonomy, not permission to send commands, a
promise of original-MX access or evidence for a shared audio path. The candidate
responsibilities are APIM infotainment/media/interface, ACM radio/audio control,
and a separate amplifier/DSP where fitted. Exact analog/digital routing and
ownership of EQ require the specific vehicle's authorized wiring/service data,
module identities/firmware, discovered runtime interfaces and bench validation.

No supported native library/API has been established to insert an all-source
equalizer into the actual APIM audio path. Treat AM/FM, Bluetooth, USB, CarPlay
and Android Auto as separate unqualified source routes. An APIM-local media
filter would not prove control of tuner audio or external amplifier processing.
No Sony/B&O capability transfers to a different hardware variant by name alone.

Required qualification: original value/previous-vs-factory distinction,
documented reversibility, Park/fresh stationary-state enforcement at every
dispatch, gain/headroom limits, safe bypass/flat response, interrupted-write
reconciliation, factory chime/emergency/call/nav priority, no clipping or speaker
protection changes, and source-by-source listening/measurement. Tests may expose
three-band, graphic or parametric fixtures with different capabilities; physical
controls remain unavailable. Themes, startup animations, subwoofer/crossover and
channel changes need their own measured interfaces and recovery plans.

## Independent rescue qualification

The existing FMods execution references in MANAGER.md are bootstrap candidates,
not a promise that USB can run after every GUI failure. Rescue may reverse only
an authenticated, exact compatible SyncScan transaction with intact backups and
an independently qualified executor. A USB-supplied checksum cannot authorize
arbitrary shell/path operations. Repeated insertion must inspect a durable receipt
and current state; it must not toggle or repeat an already completed restoration.

Qualification must deliberately break only isolated test installations: startup
failure, dependency loss, full partition, interrupted replacement, corrupt backup,
module identity/firmware mismatch, interrupted restoration and repeated insertion.
Verify factory interface health independently of SyncScan health. No recovery
executor may rewrite firmware/bootloaders or indiscriminately remove factory files.
If QNX, USB or FMods cannot run, or eMMC/hardware is damaged, Rescue cannot execute.
The supported deeper-recovery disposition is appropriate authorized Ford service
or a qualified hardware repair/replacement path, not an unconditional USB promise.
