# Discovery specification — schema 1

The first physical package uses the verified FMods `SyncMyMod/autoinstall.sh`
convention. See [the field guide](USB-GUIDE.md) and [sources](RESEARCH.md).
No third-party binary or script is redistributed.

## Probe allowlist

| Probe | Data | Boundaries |
|---|---|---|
| os/release/version/architecture | Separate uname fields | No hostname (`-a`/`-n`) |
| resources/cpu | pidin info; CPU syspage metadata | No process memory/environment dump |
| processes | pidin short executable names | No arguments, environment, fds or peer lists |
| storage | df for five fixed system paths | No recursive filesystem walk |
| devices/ipc | Nonrecursive `/dev`, `/dev/name/local` names | Never open nodes or send IPC |
| executables/libraries | Fixed firmware executable/library directories | Names only, no file copying |
| homebrew_tools | FMods development directory names | No private file contents |
| graphics/integration | Named graphics and homebrew integration paths | No display takeover or startup edits |
| firmware | Strict numeric `Version=` lines from Version.inf | No arbitrary metadata, VIN or hardware serials |
| capabilities | Fixed utility presence checks | Utilities are not invoked |

Each of 17 command probes has a four-second watchdog and one-second termination
grace, a **131,072-byte output consumer limit**, and an explicit exit code. The
script verifies `head -c` before starting. QNX 6.5 documents `ulimit -f` as
unsupported, so no resource-limit assumption is used. Exit 75 means a probe hit
the byte ceiling and may be truncated. Partial runs have no completion marker. Exact shell/command portability
is subject to the installed QNX and daemon; host mocks do not validate that ABI.

Output: `SyncMyMod/SyncScan-results/run-001/` with `manifest.json`, `index.tsv`,
`capabilities.tsv`, `limitations.txt`, 17 text probe files, POSIX cksum index,
`STARTED.txt` and atomically named `COMPLETE.txt`. The collector flushes output
before publishing completion and again afterward. Files not explicitly allowed by
the schema are rejected. The host computes SHA-256 identities after validation.
The ZIP has a SHA-256 host manifest and reproducible file timestamps.

The analyzer emits constrained system facts, presence clues, failed probes,
transport qualifications (all unqualified), topology fields (all unknown) and
next research actions. It cannot enable live transmission or choose an ABI from
unrecognized values. The foreground watcher imports by content hash, retains the
complete validated source archive on the Mac, and preserves the original USB.
It does not install a launch agent or run after it is stopped.

## Second-pass design gate

After the first result, identify an actual safe interface and applicable version
before implementing any probe for APIM hardware IDs, CIP/VIP, Bluetooth SPP,
DNS/HTTPS/TLS, USB endpoints or vehicle communications. Pairing is consequential
to normal phone behavior and is intentionally not attempted by pass one.

For each transport/network, the future receipt must separately record physical
attachment, observed reception, bounded request, response, gateway path, accessible
module, configuration read, separately authorized write and named service results.
No address brute force, general log scraping or use of undocumented IPC messages
is an alternative to those gates. A missing first-pass field remains unknown.
