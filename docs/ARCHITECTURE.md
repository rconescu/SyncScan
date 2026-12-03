# Architecture and initial decisions

The product requirements are the complete [master directive](MASTER-DIRECTIVE.md).
This document records implementation choices, not a narrowed definition of success.

## Components

```text
SYNC USB collector ── metadata bundle ── Mac validator/analyzer
                                           │ constrained facts only
                                           ▼
  vehicle knowledge / provenance ── qualification ledger / target decisions

  touchscreen presentation ── application model ── centralized safety gate
                                      │
                          portable C diagnostic protocols
                                      │
                           transport provider contract
                       ┌──────────────┼──────────────┐
                   simulator     native APIM*     original MX*
                  implemented       absent          absent

* Individually discovery- and qualification-gated; no live I/O implementation.
```

- `core/`: allocation-free C99 OBD decoding, DTC formatting, receive-only
  Classical CAN ISO-TP reassembly, UDS response classification, ELM ASCII parser,
  request allowlist, polling budget and safety checks. Transport callers cannot
  invoke a provider in a live mode in this version. A device path or parsed
  network frame grants no execution permission.
- `tools/syncscan/`: host Python standard-library tooling. Discovery imports,
  offline As-Built parsing, simulation, atomic persistence and loopback HTTP UI.
- `discovery/`: one-shot POSIX shell collector with fixed commands/paths, watchdogs,
  file-size limits and no installation. It depends on the target's ordinary shell
  utilities, not a newly cross-compiled binary or downloadable dependency.
- `simulator/web/`: host-only 800 × 480 provisional touch presentation. Primary
  menus, day/night, synthetic diagnostics, configuration previews and backups,
  saved gauge pages and full-screen viewing. This is UI interaction scaffolding;
  it does not establish availability of a browser or WebKit on SYNC.
- `data/`: versioned fixtures and feature inventory. Real vehicle knowledge will
  require VIN/platform/module/firmware applicability, address and network mapping,
  source identity, license, per-operation evidence and revision history.
- `tools/syncscan/capture.py`: read-only, bounded replay of supported standard
  sensor response payloads. Network/source labels stay unverified; VIN, generic
  CAN messages and executable requests are rejected.
- `var/`: ignored local results, simulator state, recordings and feasibility
  receipts. Imports never execute a downloaded command or modify the core.

## ADR-001: portable core; target UI and ABI deferred

C99 avoids a modern runtime dependency in shared protocol/safety code. Its host
compiler is verified. The QNX compiler, endian/ABI options, standard library and
native UI framework will be selected from physical discovery. Qt/QML and QNX
Screen are candidates, not assumed compatible dependencies. No target binary
or QNX execution is claimed.

## ADR-002: evidence is operation-specific

Qualify physical bus connectivity, passive reception, diagnostic requests,
responses, gateway routing, module access, configuration reads, writes and each
service independently. Metadata import cannot promote any of these automatically.
Native CANShadow subscriptions and adapter SPP are separate transport candidates.

## ADR-003: simulation isolates consequential operations

The simulator state machine provides backup → preview → explicit commit → read-back.
Commit tokens are one-use, revision/identity bound and expire after 30 simulation
ticks. State is atomically persisted before and after a simulated send. Unknown
and verification-failed results block further writes until explicit reconciliation.
No automatic rollback or retry is promised. Simulation voltage limits are fixture
policy, not an approved real-module specification.

## ADR-004: lawful offline factory-data path first

Direct Motorcraft API access is not established. The Mac can import an
Owner-downloaded UTF-8 `.ab` XML subset, bind it to an expected VIN, hash it,
cache parsed data and compare blocks offline. No checksums, firmware
compatibility, feature semantics, originality or restoration suitability are
inferred from syntax. Ford account interaction/CAPTCHA remains with the Owner.
TLS validation must remain enabled for any future network retrieval.

## Remaining architectural work

Production transaction persistence, durable append-only audit/recovery guarantees,
target permissions, native UI lifecycle and factory display preemption require
target resource and integration evidence. Host JSON persistence is not a claim
of power-loss-safe vehicle transactions. CAN FD, ISO-TP extended/mixed addressing,
legacy protocols, full UDS and Ford-specific services are not implemented.
