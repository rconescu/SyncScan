# Test and qualification strategy

`./tools/check.sh` builds the C99 shared core, runs CTest and standard-library
Python tests, checks shell/JavaScript syntax, builds the deterministic ZIP, and
records available emulation tools. Tests use temporary storage and authored
fixtures; no physical vehicle or adapter is opened. GitHub checks are configured
for macOS and Ubuntu but remote CI is not claimed as run until a receipt exists.

`python3 tools/qualify.py --browser --sanitizers` runs the complete host release
qualification and records actual outputs, exit codes, input SHA-256 identities,
package identity and measurements in `docs/verification.json`. It fails if build /
test inputs change during qualification. This never sets hardware qualification.

## Automated coverage

- OBD PID decoding/lengths; DTC formatting; UDS positive/negative/pending handling;
  ISO-TP single/multiframe sequencing, truncation, overflow and clock/timeout errors.
- Complete service/PID allowlist enumeration; all live modes denied; connection,
  voltage, identity, firmware, ignition, stationary, authorization and backup guards.
- Provider isolation, no automatic retries, per-PID and global polling budgets,
  ELM prompt framing and malformed/oversized ASCII payloads.
- Actual collector shell executed only as a test-only copy against controlled
  QNX command fixtures. Production mount/OS guards have no environment bypass.
  Probe timeouts, one-shot preservation and checksum interoperability are tested.
- Returned-bundle corruption, missing/extra/duplicate entries, symlinks, FIFOs,
  size limits, traversal and incomplete output; content-addressed watcher imports.
- Simulation disconnect/timeout/malformed/ignition/voltage/driving scenarios;
  backups, one-use/expired previews, interruption ambiguity, reconciliation,
  read-back mismatch, restart persistence and bounded, non-executable replay.
- XML syntax/shape, duplicate blocks, expected VIN, entity/declaration/encoding
  rejection, source errors and read-only byte comparison.
- Sanitized receive-payload replay with monotonic timestamps, source/network label
  validation, frame-count limits and C decoding. Only supported mode-01 sensor
  responses are accepted; metadata labels do not qualify a vehicle network.
- HTTP loopback host/origin enforcement, permitted actions, unexpected fields,
  asset routing and security headers. Browser tests exercise actual UI behavior.
- Dashboard schemas, unit conversion, finite ranges/thresholds, color/style
  validation, width budgets, old preset migration, persistence and parked-only
  editing. Browser tests exercise all five display types and warning states.

Run host memory instrumentation separately with:

```sh
cmake -S . -B build-sanitized -DSYNCSCAN_SANITIZERS=ON -DCMAKE_BUILD_TYPE=Debug
cmake --build build-sanitized
ctest --test-dir build-sanitized --output-on-failure
```

Host performance results are advisory, not an APIM budget. Measure build/archive
sizes, core reassembly/decoding throughput, Python resident memory and cold HTTP
response time; record compiler, build mode, sample counts and machine. Native
target startup, idle/poll CPU, peak memory, draw latency and CAN traffic must be
measured after target execution. Do not invent before/after figures.

Run real-browser interaction tests on this Mac with host-only dependencies:

```sh
npm install --prefix var/ui-test-tools @playwright/test@1.65.2
var/ui-test-tools/node_modules/.bin/playwright install chromium
node tests/ui.cjs
```

This starts/stops an isolated in-memory server and preserves normal simulator
state. `tools/benchmark.py` measures the host core and application after a Release
build/package. Results go to `var/qa/`; no target performance claim is inferred.

Replay the authored receive fixture without connecting a vehicle:

```sh
python3 tools/syncscan.py replay-capture tests/fixtures/receive-capture.json --output var/replay.json
```

For Owner-downloaded factory XML, `asbuilt-import FILE --vin EXPECTEDVIN --output
var/factory.json` caches a strict read-only subset. `asbuilt-compare FACTORY CURRENT
--vin EXPECTEDVIN --output var/comparison.json` compares raw block values. No
restoration operation is available. See `tools/syncscan.py --help` for all commands.

## Physical acceptance, in order

1. Verify USB collector startup, bounded duration, output format and complete marker;
   independently verify normal radio/phone/climate/navigation/camera afterward.
2. Establish exact OS, processor ABI, firmware and integration hooks. Run only a
   licensed compatible core test binary before app installation/graphics.
3. Separately qualify native metadata/receive and original MX discovery/pairing/
   SPP/RFCOMM/identity/bidirectional serial/recovery. Test phone concurrency last.
4. Select one documented module/address and non-mutating read. Record request,
   response, network and routing evidence, bounds, ignition and voltage. Compare
   to FORScan. Unknown or absent routes remain unknown; do not sweep addresses.
5. Qualify service/configuration operations only under a separately authorized,
   documented procedure with applicability, equipment/power, backup, expected
   responses, ambiguity handling, postconditions and recovery. Fault injection
   belongs in simulation/bench before an operational vehicle.
6. Target install/update/uninstall must prove reversibility and preservation of
   existing apps. Camera/emergency display preemption is a release requirement.

Every receipt must identify source revision, profile/definition revision, target
firmware/module, transport, test procedure, bounds, observed outcome and limitations.
Hardware validation may never be inferred from compiler or simulator success.

## Manager qualification

`python3 tools/qualify_manager.py` runs native Swift tests, builds and installs the
app, verifies signatures and bundled component hashes, and exercises the bundled
worker with isolated state. Its source-bound receipt is docs/manager-verification.json.
The standard Python suite also covers Manager disk guards, exact formatting
authorization, identity changes, multiple drives, interrupted copy/import, archive
protection, safe ejection, full fixture lifecycle, duplicate/restart recovery,
graphical prerequisite failure and final notification integrity. Native tests
attach/detach only newly created test images to exercise Disk Arbitration events.
A separate bounded FAT32 image-format check passed; no Owner USB is erased.
The legacy manual guide remains as historical evidence, not an Owner procedure.


## Three-product regression

The CMake suite now includes the portable application, independent headless
simulator and shared application unit suite alongside all three original native
suites. Python compares complete C executable/bridge snapshots, checks definition
selection, transaction authority, bounded receive records and QNX compiler
mislabel protection. Compatibility tests cover separate ABI candidates, unknown
facts and no authority from imported claims. Optional QMP tests instantiate only
a paused generic isolated peripheral model; they never boot QNX or attach CAN.
Browser coverage also exercises the synthetic service and missing Lincoln
capabilities. Swift tests preserve bundle integrity and disposable-disk event
coverage. `qualify_manager.py` builds/installs both GUI products, checks signatures,
final signed product hashes, isolated workers and packaged engine equivalence.
Native visual launch verification is recorded separately from those backend checks.

## Storage/recovery/driving campaign

`test_assurance.py`, `test_manager_assurance.py`, `test_discovery_storage.py` and
`core/tests/test_assurance.c` add direct native/backend motion lockout, bounded
partition arithmetic, durable journal failures/corruption/capacity, scoped Undo
conflicts, cleanup protection/interruption, repeated/restarted authenticated
recovery, unhealthy baselines, USB provenance, audio limits and warning dismissal.
Swift DiagnosticLog tests cover bounded growth/rotation and symlink protection.
Browser tests exercise all six menus, shared audio/history and isolated storage/
recovery, Drive dashboard and Reverse factory-priority handoff. The standard
check also runs the accelerated 12-hour native resource probe. Qualification
receipts distinguish host simulation from every unavailable physical adapter.

## Release 0.5.0 qualification

Source-bound receipts record289 Python tests,9 CTest suites,9 ASan/UBSan suites,
20 browser checks and8 Swift tests. New coverage includes exact download/resume/
cache failure paths, official interrogator privacy, Twin/COW invariants,14 APIM-only
checks,25 SFKB checks,12 direct backend security checks and archival-to-Twin restart
recovery without the USB. No real vehicle transport or downloaded package executes.
