The SyncScan component research board is GPL-2.0-or-later. It uses the existing
QEMU Cortex-A15/GICv2/serial-mm APIs and components; QEMU per-file notices remain
in the pinned official source archive. See COPYING and the source/build recipe
in tools/qualify_omap5_components.py. No third-party ROM or proprietary runtime
is included. No IDEmu register-success or secure-monitor shim is incorporated.

The authored probe is a bare-metal hardware-component test, not a QNX program
or an APIM qualification package. No custom QEMU binary is committed or bundled.
