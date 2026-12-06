"""Bounded one-file ELF loader container for the owned ARM compatibility lab.

Raw reviewed components become read-only PT_LOAD payloads, not kernel BSS copies.
This is neither firmware construction nor an ELF application ABI translator.
"""
import struct

HEADER = struct.Struct('<16sHHIIIIIHHHHHH')
PROGRAM = struct.Struct('<8I')
RAM_START, RAM_END = 0x80000000, 0x90000000
MAXIMUM_BYTES = 32 * 1024 * 1024


def bundle(runtime, payloads):
    """Return a validated ARM ELF32 container; payloads are (address, bytes)."""
    if len(runtime) < HEADER.size or len(runtime) > MAXIMUM_BYTES:
        raise ValueError('Runtime size')
    h = HEADER.unpack_from(runtime)
    ident, kind, machine, version, entry, phoff, _, flags, ehsize, phsize, count, _, _, _ = h
    if (ident[:7] != b'\x7fELF\x01\x01\x01' or kind != 2 or machine != 40
            or version != 1 or ehsize != HEADER.size or phsize != PROGRAM.size
            or not 0 < count <= 16 or phoff < HEADER.size
            or phoff + count * phsize > len(runtime)):
        raise ValueError('Unsupported owned runtime ELF')
    segments = []
    executable_entry = False
    for i in range(count):
        typ, off, va, pa, size, memory, access, align = PROGRAM.unpack_from(runtime, phoff + i * phsize)
        if typ != 1:
            # No dynamic interpreter or runtime image is accepted in the kernel.
            if typ in (2, 3):
                raise ValueError('Kernel cannot require a dynamic loader')
            continue
        if (va != pa or size > memory or off + size > len(runtime)
                or access & ~7 or align > 65536
                or align not in (0, 1) and (align & (align - 1) or (va - off) % align)):
            raise ValueError('Invalid runtime load segment')
        segments.append((pa, runtime[off:off + size], memory, access, max(4096, align)))
        executable_entry |= bool(access & 1 and pa <= entry < pa + size)
    if not executable_entry:
        raise ValueError('Entry is not file-backed executable code')
    if len(payloads) > 10:
        raise ValueError('Payload count limit')
    for address, data in payloads:
        if not isinstance(data, bytes) or not data or len(data) > MAXIMUM_BYTES:
            raise ValueError('Payload size/type')
        segments.append((address, data, len(data), 4, 4096))
    occupied = []
    for address, data, memory, _, _ in segments:
        if memory <= 0 or address < RAM_START or address + memory > RAM_END:
            raise ValueError('Load outside reference RAM')
        if any(address < end and start < address + memory for start, end in occupied):
            raise ValueError('Overlapping load ranges')
        occupied.append((address, address + memory))
    # Offsets satisfy ELF p_offset == p_vaddr modulo p_align, including a
    # kernel linked at 64KiB alignment. New sections are deliberately absent.
    output = bytearray(HEADER.size + PROGRAM.size * len(segments))
    HEADER.pack_into(output, 0, ident, kind, machine, version, entry, HEADER.size,
                     0, flags, HEADER.size, PROGRAM.size, len(segments), 0, 0, 0)
    for i, (address, data, memory, access, align) in enumerate(segments):
        offset = len(output) + (address - len(output)) % align
        if offset + len(data) > MAXIMUM_BYTES:
            raise ValueError('Native container budget exceeded')
        output.extend(b'\0' * (offset - len(output)))
        output.extend(data)
        PROGRAM.pack_into(output, HEADER.size + i * PROGRAM.size, 1, offset,
                          address, address, len(data), memory, access, align)
    return bytes(output)
