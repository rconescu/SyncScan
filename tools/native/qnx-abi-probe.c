/* Freestanding compiler/ABI evidence only; this is not a QNX application. */
#ifndef __QNXNTO__
#error Expected an actual QNX Neutrino target compiler
#endif
#if !defined(__arm__) || !defined(__ARMEL__)
#error Expected little-endian ARM
#endif
typedef __UINT32_TYPE__ u32;
typedef char pointer_width_must_be_32[sizeof(void *) == 4 ? 1 : -1];
typedef char int_width_must_be_32[sizeof(int) == 4 ? 1 : -1];
u32 syncscan_abi_probe(u32 value) { return ((value << 5) | (value >> 27)) ^ 0x53594e43u; }
