# Original OBDLink MX transport contract

The original **OBDLink MX Bluetooth** remains the required research target.
It is not the MX+, MX Wi-Fi, LX or an ELM327 clone. No physical Bluetooth or
vehicle connection is implemented or qualified by this milestone.

## Source-grounded protocol facts

OBDLink's [original-MX support article](https://support.obdlink.com/support/solutions/articles/43000713274-use-obdlink-mx-bluetooth-adapter-with-obdlink-app-and-obdwiz)
identifies the discontinued original adapter, MS-CAN support and its iOS
limitation. Its reported final firmware is 5.6.19. This does not establish the
Owner's installed firmware. No firmware download or programming is performed.

The vendor's [Family Reference and Programming Manual](https://www.scantool.net/scantool/downloads/682/obdlink_frpm_f.pdf),
sections 6, 8.4 and 8.6, documents carriage-return command termination and waiting
for `>` before another command. An empty carriage return repeats the previous
command, so SyncScan never emits one. `STDI` reports hardware identity; `STI`
reports firmware. These are observations, not authenticated device identity.

Reviewed preset contracts are `STP 33/34` for ISO15765 HS-CAN, 500 kbit/s and
11/29-bit transmit IDs; `STP 53/54` selects ISO15765 MS-CAN, 125 kbit/s. Selection
alone does not open the channel. `STPR` reports the selected preset. The shared
CAN peripheral means simultaneous HS/MS operation must not be assumed. The
newer family manual also covers MX+ and other devices; their additional features
are not assigned to original-MX profiles. Every command can report unsupported.

## Shared production implementation

`core/include/syncscan/obdlink.h` and `core/src/obdlink.c` implement a portable
C99, allocation-free adapter state machine. It owns no serial descriptor,
Bluetooth stack, socket, internet connection, device scan or arbitrary exchange
callback. The same source is compiled into host/ARM production builds and tests.
Physical transport admission is independent and remains unavailable.

The public command enum admits only identity queries, bounded nonpersistent
formatting, fixed reviewed network presets, preset read-back and existing
allowlisted read-only OBD service 01/service 09 requests. No raw command string,
CAN header setter, `STPX`, write service, routine, security-access command,
bootloader, firmware command, persistent Bluetooth setting or adapter reset is
exposed. Even `SS_LIVE_QUALIFIED` is rejected by every byte-producing entry.

Each virtual connection discards old identity and capabilities. A startup prompt
must precede identification. The hardware parser explicitly excludes MX+ and
Wi-Fi identities. Formatting acknowledgements and matching `STPR` read-back are
required before reads. A successful preset is recorded only as an observed
virtual contract; it never qualifies electrical communication or installed
vehicle capabilities. No protocol numbers need to be entered by an Owner.

Scheduling permits one in-flight command, at most five command starts per second
and two reads per PID per second. Timeouts are finite, 50–5000 ms. No timed-out
command is automatically retried. Disconnect, clock reversal, bus failure and
malformed output invalidate the connection. Reconnection requires a new prompt,
identity and initialization. Bounded NO DATA, unsupported-command and buffer-full
outcomes remain explicit.

The incremental ASCII parser accepts fragmented input, exact optional command
echo and CR/LF boundaries. It checks prompt termination, command correlation,
PID lengths and positive response identity. Input is limited to 2048 bytes and
payloads to 256 bytes. Duplicate/ambiguous ECU responses, headered output, control
characters and unexpected bytes after a prompt are rejected. The current bridge
supports a single header-free payload, including a complete synthetic VIN reply;
ELM indexed multiline/CAF output remains unsupported. It is never guessed or
concatenated into purported vehicle data. Direct CAN ISO-TP engineering remains
a separate shared protocol capability.

## Actual virtual serial qualification

`tools/syncscan/mx_serial.py` binds this production C state machine to an already
owned macOS/Linux pseudo-terminal. It cannot open a serial path or pair a device.
The bridge checks PTY identity, bounds reads/writes, applies scheduling and
restores terminal settings on close. It has no physical-provider mode.

`tests/test_mx_serial.py` exchanges actual bytes with deterministic adapter
fixtures through operating-system PTYs. It covers original-MX initialization,
HS/MS preset/read-back, read responses, unsupported presets, NO DATA, timeout,
wrong adapter models, uninitialized reads, unknown commands and cleanup. These
are actual virtual UART bytes, not RF/Bluetooth or physical vehicle evidence.
`core/tests/test_obdlink.c` additionally covers fragmented prompts, malformed and
duplicate responses, buffer bounds, all live-mode rejections, pacing, clock
reversal and disconnect recovery. Synthetic identifiers are used exclusively.

A future macOS or QNX Bluetooth SPP provider can supply the byte/time interface
only after platform and safety qualification. This layer deliberately does not
implement pairing, internet tethering or firmware programming. Radio internet
is dormant; original-MX diagnostic research remains active and independent.

Local qualification passed eight actual-PTY tests and the native C vector suite
with AddressSanitizer/UndefinedBehaviorSanitizer. On the arm64 Mac host the
adapter state is 4,872 bytes, with an 8,192-byte regression ceiling; these are
reference software budgets, not measured physical APIM limits.
