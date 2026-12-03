# Offline production architecture — 0.7

The Owner's0.7 directive supersedes radio internet retrieval requirements in the
preserved master directive. Manager owns VIN decoding, factory retrieval,
package downloads, knowledge updates, replication and deployment construction.
The radio consumes independently authenticated, compatible USB data and operates
offline. This does not change factory SYNC Wi-Fi, Bluetooth, telephone, CarPlay,
Android Auto or navigation operation. Original OBDLink MX diagnostic Bluetooth
is a separate required transport and remains physically unqualified.

## Audit and inactive boundary

No radio HTTP/HTTPS client, Hotspot manager, DNS resolver, tethering initializer,
network update timer or online retrieval implementation existed at0.6. Radio
networking appeared only in historical requirements and future research. Those
sources/history are preserved; unimplemented radio internet is removed from the
active roadmap. `core/include/syncscan/runtime.h` explicitly compiles production
radio internet off and rejects attempts to enable it through a build flag. There
is no ordinary radio user-interface entry point or startup network service.
Restoration would require a separately reviewed architecture/build change and
new qualification; a downloaded definition or preference cannot enable it.

Manager's official providers and the Mac simulator's loopback presentation server
remain host components. The Linux Lab's fixed export helper is laboratory
infrastructure outside the production process; it is not bundled into the radio.

## Production lifecycle and deployment

`core/src/runtime.c` is shared production lifecycle code, used by the real
`apps/syncscan` entry point. It coordinates render/release, six-menu navigation,
touch mapping, optional startup/registration/notification hooks and bounded
preference persistence. Factory priority releases the display; touch events do
not manufacture vehicle-state signals. Save/restore never restores authorization,
gear freshness or queued consequential operations. Missing QNX hooks remain
unavailable rather than successful mock registration or graphics.

[OFFLINE-DEPLOYMENT.md](OFFLINE-DEPLOYMENT.md) specifies USB authentication,
identity/base/generation checks, independent trust provisioning and transactional
reference activation. Factory provenance and the vehicle binding remain private.
A verified package is data, never authority to operate a module or install on an
unqualified APIM. Physical trust provisioning, installation and recovery remain
blocked pending hardware-specific qualification.

## Qualification boundaries

The actual ARM/Linux pipeline removes the guest default route and DNS, disables
the network link and runs production code under a Linux seccomp guard that
terminates attempted socket/connect/send calls. An intentional socket attempt
must be terminated by SIGSYS before the production workload is accepted. This
proves the instrumentation is active; it is not an instrumented QNX result.
The same production C diagnostic, runtime, original-MX and package verification
suites execute inside this guest. Reference endurance thresholds are recorded in
execution receipts and do not assert physical APIM performance limits.
