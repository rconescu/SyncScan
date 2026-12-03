# Portable diagnostic protocol engineering

Release 0.7 adds `core/include/syncscan/diagnostics.h` and
`core/src/diagnostics.c` to the shared C99 production core. Existing receive,
transport, security and motion policies are preserved. This library performs
bounded byte transformations and state transitions; it has no socket, serial,
Bluetooth, CAN device or vehicle-write implementation.

## Audit and implemented scope

The previous engine provided Classical CAN ISO-TP receive reassembly up to 4095
bytes, nine scalar PID decoders, a small read-request allowlist, basic UDS SID
matching and an ELM ASCII/prompt parser. It lacked a transmitter/flow-control
state machine, explicit CAN identifier records, correlated diagnostic sessions,
freeze-frame/DTC-list decoding and a fixed-endpoint discovery inventory.

The new interfaces implement:

- Validation of 11-bit and 29-bit CAN identifiers, Classical CAN payload lengths
  and remote-frame flags. A canonical 14-byte big-endian record preserves an
  identifier, flags, length and zero-padded payload. This is SyncScan's storage
  format; electrical framing, arbitration, bit stuffing and CAN CRC are outside
  its scope. CAN FD and additional ISO-TP addressing formats are unsupported.
- ISO-TP single/first/consecutive frames, four-bit sequence rollover, clear-to-send,
  bounded wait and overflow handling, block-size stops and microsecond STmin
  scheduling. Reserved STmin encodings, unsolicited FC, backwards clocks,
  missing FC, disconnects and over-budget PDUs fail closed. No function sends a
  frame. Existing receive reassembly is exercised with the new transmitter.
- An exact read-only grammar for selected OBD current/freeze-frame PIDs,
  stored/pending/permanent DTCs, VIN, UDS identity DIDs and UDS report-DTC-by-status.
  Unknown requests, session changes, clearing, writes, routines, programming and
  security access are rejected. This grammar is **not** a physical executor
  registration. The MX transport retains its separately reviewed narrower policy.
- PID availability bitmaps, scalar scaling, explicit freeze-frame index matching,
  metric/imperial conversion, OBD DTC formatting and bounded UDS 24-bit DTC/status
  records. DTC bytes are not fault descriptions or diagnostic conclusions.
- Exact response SID, PID, frame and DID correlation. OBD DTC parsing requires an
  explicit choice between CAN count-byte and legacy pair layouts: the same byte
  string can be meaningful in both formats, so guessing is prohibited. VIN
  parsing checks 17-character syntax only, not a manufacturer's build record.
- Default-session timing observation, one outstanding request per configured
  endpoint, P2/P2* deadlines, at most three response-pending messages and a 15s
  overall request limit. No default-session request, tester-present timer,
  programming session or automatic retry is generated. Unknown UDS session
  evidence prevents UDS requests. References' timing is not Ford qualification.
- A bounded scheduler with at least 200ms between requests and 500ms for the same
  service/parameter. A failed response consumes its accepted scheduling slot.
  A fixed endpoint inventory accepts only correlated responses from explicitly
  configured identifiers/networks; it never probes an address range or invents
  a module's installed family, hardware or firmware.

## Non-bypassable execution boundary

`ss_diag_client_init` accepts **SS_SIMULATED only**. All physical modes remain
unavailable, even when a caller supplies otherwise favorable conditions.
`ss_diag_client_begin` and the one-time `ss_diag_client_take` both invoke the
existing production `ss_motion_check` for active diagnostics with the caller's
current clock. Verified Park, stationary status, coherent fresh signals, ignition
and factory-interface priority are checked again before buffer handoff. A gear
change or stale signal cancels the queued handoff; it is not resumed automatically.
No provider callback is present in this library. Pure frame encoders/parsers
cannot authorize a physical transport or override the immutable security policy.

Passive inbound parsing can finish independently of motion; it issues no command.
Negative responses, timeouts and disconnects never trigger blind retransmission.
Distinct source IDs, network indices and CAN identifier widths are maintained.

## Evidence and sources

The Linux maintainers' [CAN documentation](https://docs.kernel.org/networking/can.html)
and [ISO-TP documentation](https://docs.kernel.org/networking/iso15765-2.html)
provide public primary references for identifier/MTU distinctions, segmentation,
FC block-size behavior and STmin: 0–127ms or 100–900microseconds. The implementation
was independently written; no kernel implementation is copied or linked.

[Elm Electronics' ELM327 datasheet](https://www.elmelectronics.com/wp-content/uploads/2016/07/ELM327DS.pdf)
provides public manufacturer examples for OBD service meanings, positive response
SIDs and two-byte DTC interpretation. It distinguishes the CAN count byte from
legacy paired DTC payloads. It is a protocol reference, not evidence that an MX
is an ELM327 or permission to execute its reset/clear examples.

[AUTOSAR's Diagnostic Communication Manager specification](https://www.autosar.org/fileadmin/standards/R22-11/CP/AUTOSAR_SWS_DiagnosticCommunicationManager.pdf)
provides a public primary reference for correlated read-DID services, default
session timing and response-pending behavior. SyncScan deliberately adds finite
pending/deadline limits. It does not implement authentication/security services.

The original-maintainer [python-udsoncan DID constants](https://github.com/pylessard/python-udsoncan/blob/master/udsoncan/common/dids.py)
corroborate the standardized identity-DID numbers used here. Their existence does
not establish that a Ford module supports, permits or returns a particular DID.
No software code or proprietary Ford configuration database was imported.

[CSS Electronics' manufacturer PID reference](https://www.csselectronics.com/pages/obd2-pid-table-on-board-diagnostics-j1979)
corroborates the implemented scalar formulas and availability-bit representation.
No full table or downloadable database is redistributed. Only a bounded subset
of independently encoded standard scalar formulas is present.

## Qualification and remaining gaps

`core/tests/test_diagnostics.c` runs13,936 deterministic assertions, including
maximum-size 4095-byte TX/RX roundtrips, sequence wrap, FC pacing/block/wait/overflow,
malformed/truncated messages, explicit DTC layouts, duplicate responses, endpoint
mismatch, pending/timeout/disconnect behavior, direct physical-mode rejection,
stale/contradictory gear state and Park-to-Drive change before dispatch. It also
runs 5000 deterministic malformed-input vectors. Strict C99, AddressSanitizer and
UndefinedBehaviorSanitizer builds pass on the development Mac. These are host
receipts; actual guest execution must be reported separately.

Unsupported work remains explicit: CAN FD, extended/mixed ISO-TP addressing,
J1850/ISO9141/KWP wire transports, full UDS service coverage, manufacturer-specific
Ford protocol definitions/timing, physical bus access, actual module discovery,
trusted gear/speed sourcing and live read qualification. No undocumented Ford
routine is inferred from a service name or an imported PID definition. The
existing physical transport allowlists are not expanded by this engineering work.
