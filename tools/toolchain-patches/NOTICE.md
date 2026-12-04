The host-aarch64-darwin.c file is the GCC host-support implementation published
by Iain Sandoe / GNU Toolchain Authors:
https://gcc.gnu.org/pipermail/gcc-patches/2021-November/583514.html
SHA-256: 9c9a0cd2c5cc5923eb9b918e9c63a64e8f2e00f6949847fafa30287bcae6a315

GPL-3.0-or-later, copyright/license retained in the source. Full GPL3 text is
in ../../data/sfkb/LICENSE-GPL-3.0.txt. No radio code uses this host-only file.
The build also adapts upstream GCC r14-9360's standard-header include ordering:
https://gcc.gnu.org/pipermail/gcc-cvs/2024-March/399600.html
Neither patch changes the ARM/QNX target configuration or supplies a QNX sysroot.
