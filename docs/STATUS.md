# Current development status — 2026-12-02

First development checkpoint; production SyncScan and full FORScan parity are
not complete. No vehicle, APIM binary or real adapter connection has been tested.
All live transport modes remain unavailable.

## Deliverables

- `dist/SyncScan-discovery-0.1.0.zip`: reproducible FMods-convention one-shot
  system-metadata collector. Fixed probes, byte limits, watchdogs, integrity
  receipts and completion marker; no CAN/adapter requests or persistent install.
- Mac strict USB ingestion and foreground automatic importer. Outputs constrained
  target facts, unknown/qualified distinctions, Bluetooth report and per-network /
  per-transport diagnostic capability matrix. Nothing can enable vehicle commands.
- Allocation-free portable C99 protocol/safety core with provider isolation and
  polling limits. This is host-compiled, not a QNX build.
- Five-menu touchscreen simulator, both synthetic reference profiles, day/night,
  backups/previews/read-back, fault examples, saved dashboard pages, full-screen
  gauges and failure scenarios. It uses the shared C decoder.
- Follow-on dashboard implementation: five display types, custom titles, metric /
  imperial units, ranges, colors, warning thresholds, gauge widths/order and
  sampled min/peak indicators. Dashboard definitions persist and migrate old
  preset pages; validation and browser tests cover driving restrictions.
- Offline strict Motorcraft XML subset import and block comparison. No live write,
  checksum repair, feature mapping or direct authenticated retrieval.
- Deterministic simulation-event replay and sanitized mode-01 receive-payload
  replay. The latter rejects VIN, requests, arbitrary frames and routine payloads.
- 310 directive-derived inventory rows in `data/parity.json`, rendered in
  `docs/PARITY.md`. This does not assert an exhaustive per-module FORScan release
  catalog. Real module/service definitions and vehicle compatibility remain open.

## Verification

Final host qualification: 71 Python tests, three native suites and thirteen browser
checks passed. Native suites also passed ASan/UBSan. See `docs/verification.json`
for source-bound receipts. Tests include
strict discovery input, actual collector-shell fixtures, time/byte caps, protocol
and safety tests, 100,000 malformed frames, maximum ISO-TP payload/sequence rollover,
simulation failures, persistence, replay, XML and real-browser interaction. Native
tests also run with ASan/UBSan. Screenshots are in `var/qa/`.

QNX source review caught unsupported `ulimit -f` before release; collector output
is instead bounded by the documented `head -c` option. Host mocks validate this
implementation, not the actual installed shell/daemon/firmware.

## Resource evidence

One Release host run: native library 34,416 bytes; receive ISO-TP state 4,128 bytes;
poll-budget state 2,320 bytes; one million C PID decodes used 0.004186 CPU seconds.
The host simulation benchmark's peak process RSS was 31,866,880 bytes and a fresh
server's initial HTTP response took 0.203 seconds. These are **Mac measurements**,
with warm filesystem caches possible; they are not APIM performance promises.
`tools/benchmark.py` reproduces the method; the final ZIP size/hash are recorded
separately because packaging text can change them.

## Next actionable work

**Physical dependency:** run the USB package using [the guide](USB-GUIDE.md), return
the drive, and use `Start USB Import.command`. The original MX stays disconnected
for this pass. Do not request another authorization for this non-mutating
metadata collection; consequential physical testing remains separately scoped.

**Then:** inspect validated target facts and actual errors, qualify an available
native receive interface and original-MX SPP independently, choose a licensed
matching QNX toolchain/runtime, and implement the smallest compatible native UI
host. Do not infer a transmit path from CANShadow metadata.

**Remaining independent product work:** dashboard favorites and richer layout management,
protocol coverage, data/definition schemas and scoped service framework, real
recording adapters, richer configuration comparisons/history, signed installation
preflights/recovery and broader regression scenarios. These remain tracked work,
not falsely completed features. Native installation paths, service executors and
physical configuration restoration depend on evidence not yet present.

## Known limits

No target UI, installation/update/uninstall, full APIM emulation, module discovery,
real scans, active tests, fault clearing, live configuration or service execution.
Service cards are unavailable inventory entries. QEMU board candidates exist, but
no matching lawful QNX image/compiler is supplied and no target binary has run.
FMods may show its own screen or reboot outside the collector; installed-daemon
behavior is unvalidated. First-pass metadata intentionally leaves hardware IDs,
part numbers, networking/TLS/SPP and vehicle topology unknown if no safe source is
available. Raw captured CAN framing and extended-address ISO-TP remain unsupported.
