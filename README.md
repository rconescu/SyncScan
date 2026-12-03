# SyncScan

An independent Ford diagnostic, configuration, service and instrumentation
platform being developed for the factory SYNC 3 touchscreen. FORScan parity
is the objective; **no live vehicle capability is qualified yet**.

The first deliverable is a nonpersistent, metadata-only FMods discovery USB.
It sends no vehicle or adapter requests. The host simulator uses authored
fixtures and is not a native SYNC release.

## Use the current deliverables

- Build the USB ZIP: `python3 tools/syncscan.py package`. Read
  [USB preparation and vehicle instructions](docs/USB-GUIDE.md) before use.
- Double-click `Start USB Import.command` to watch for returned USB results.
- Double-click `Start Simulator.command` to build and open the five-menu
  application simulator at `http://127.0.0.1:8765`.
- Run `./tools/check.sh` for C, Python, shell, package and emulation checks.

Requirements on the Mac: Python 3.10+, CMake 3.16+, a C99 compiler, Node for
JavaScript syntax checking. No third-party Python runtime packages are needed.
Python and the browser UI are host tools; neither is imposed on the APIM.

## Engineering state

Start with [current status and next tasks](docs/STATUS.md) and
[structured checkpoint](docs/checkpoint.json). The complete Owner request is
preserved in [the master directive](docs/MASTER-DIRECTIVE.md).

| Reference | Purpose |
|---|---|
| [Architecture and decisions](docs/ARCHITECTURE.md) | Component boundaries, target-selection gates |
| [Safety](docs/SAFETY.md) | Execution constraints, failure states, privacy |
| [Discovery](docs/DISCOVERY.md) | Allowlisted probes, output contract, ingestion |
| [Research](docs/RESEARCH.md) | Primary sources, licensing and uncertainties |
| [Emulation](docs/EMULATION.md) | Application, QNX and APIM fidelity boundaries |
| [Qualification](docs/TESTING.md) | Checks, hardware acceptance and benchmark method |
| [Feature inventory](docs/PARITY.md) | Evidence-based development coverage |
| [Compatibility](docs/COMPATIBILITY.md) | Vehicle, adapter and runtime qualification |
| [Roadmap and Owner actions](docs/ROADMAP.md) | Ordered work and external dependencies |

Build products, recordings, local imports and reports live in ignored `build/`,
`dist/` and `var/`. They are reproducible from source. Do not commit private
vehicle data, firmware images, credentials or downloaded proprietary databases.
