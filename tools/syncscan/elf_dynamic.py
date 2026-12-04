"""Bounded ARM32 PT_DYNAMIC inspection and private linker-only section view.

QNX IFS stripping removes .dynsym section headers without removing the runtime
symbol tables. Inspect the actual loadable tables, never invent exports. A
derived section view is for GNU ld's static inspection only, not installation
or execution; the original object is never modified.
"""
import struct

MAX_BYTES = 64 * 1024**2
MAX_SYMBOLS = 250000


class DynamicSymbolsUnavailable(ValueError):
    """The object does not declare a dynamic symbol table."""


def dynamic_view(raw):
    if not isinstance(raw, bytes) or not 52 <= len(raw) <= MAX_BYTES:
        raise ValueError('ELF dynamic input bound')
    if raw[:7] != b'\x7fELF\x01\x01\x01':
        raise ValueError('Only ARM32 little-endian ELF is supported')
    h = struct.unpack_from('<HHIIIIIHHHHHH', raw, 16)
    if h[1] != 40 or h[0] not in (2, 3) or h[2] != 1 or h[7] != 52:
        raise ValueError('Expected ARM executable/shared ELF')
    phoff, phsize, phcount = h[4], h[8], h[9]
    if phsize != 32 or not 1 <= phcount <= 128:
        raise ValueError('ELF program header bound')

    def read(offset, size):
        if offset < 0 or size < 0 or offset + size > len(raw):
            raise ValueError('ELF dynamic file range')
        return raw[offset:offset + size]

    phraw = read(phoff, phcount * phsize)
    loads, dynamic = [], []
    for at in range(0, len(phraw), phsize):
        kind, off, va, pa, filesz, memsz, flags, align = struct.unpack_from('<IIIIIIII', phraw, at)
        # Only PT_LOAD requires file bytes to fit memory bytes. Stripped QNX
        # PT_NOTE entries legitimately have p_memsz=0 with retained file data.
        if (kind == 1 and filesz > memsz) or va + memsz > 2**32:
            raise ValueError('ELF segment memory range')
        read(off, filesz)
        row = dict(offset=off, address=va, filesz=filesz, memsz=memsz, flags=flags, align=align)
        if kind == 1: loads.append(row)
        if kind == 2: dynamic.append(row)
    if not dynamic:
        raise DynamicSymbolsUnavailable('No dynamic segment declared')
    if len(dynamic) != 1 or not loads:
        raise ValueError('Expected one dynamic segment and loadable storage')

    def mapped(va, size):
        matches = [p['offset'] + va - p['address'] for p in loads
                   if p['address'] <= va and va + size <= p['address'] + p['filesz']]
        if len(matches) != 1: raise ValueError('Missing or ambiguous file-backed dynamic mapping')
        read(matches[0], size)
        return matches[0]

    dyn = dynamic[0]
    if dyn['filesz'] % 8 or dyn['filesz'] > 65536:
        raise ValueError('Dynamic entry bound')
    tags = {}; terminated = False
    for at in range(dyn['offset'], dyn['offset'] + dyn['filesz'], 8):
        tag, value = struct.unpack('<II', read(at, 8))
        if tag == 0: terminated = True; break
        if tag in (2, 4, 5, 6, 7, 8, 9, 10, 11, 17, 18, 19, 20, 23):
            if tag in tags: raise ValueError('Duplicate dynamic singleton')
            tags[tag] = value
    if not terminated: raise ValueError('Unterminated dynamic segment')
    if 6 not in tags: raise DynamicSymbolsUnavailable('No dynamic symbol table declared')
    if not all(t in tags for t in (4, 5, 6, 10, 11)) or tags[11] != 16:
        raise ValueError('Bounded SysV hash/symbol/string tables required; no guessed symbol count')
    hash_at = mapped(tags[4], 8)
    buckets, count = struct.unpack('<II', read(hash_at, 8))
    if not 1 <= count <= MAX_SYMBOLS or not 1 <= buckets <= MAX_SYMBOLS:
        raise ValueError('Dynamic hash count bound')
    hash_size = (2 + buckets + count) * 4
    hash_at = mapped(tags[4], hash_size)
    indexes = struct.unpack('<' + 'I' * (buckets + count), read(hash_at + 8, hash_size - 8))
    if any(i >= count for i in indexes): raise ValueError('Dynamic hash index outside symbol table')
    if not 1 <= tags[10] <= 16 * 1024**2: raise ValueError('Dynamic string bound')
    strings_at = mapped(tags[5], tags[10]); strings = read(strings_at, tags[10])
    symbols_at = mapped(tags[6], count * 16); symbol_bytes = read(symbols_at, count * 16)
    symbols = []; name_bytes = 0
    for at in range(0, len(symbol_bytes), 16):
        name, value, size, inf, other, index = struct.unpack_from('<IIIBBH', symbol_bytes, at)
        if name >= len(strings): raise ValueError('Dynamic symbol string offset')
        end = strings.find(b'\0', name, min(len(strings), name + 4097))
        if end < 0: raise ValueError('Dynamic symbol string termination')
        try: text = strings[name:end].decode('utf-8')
        except UnicodeError: raise ValueError('Dynamic symbol encoding') from None
        if any(ord(c) < 32 or ord(c) == 127 for c in text): raise ValueError('Dynamic symbol control character')
        name_bytes += end - name
        if name_bytes > 16 * 1024**2: raise ValueError('Aggregate dynamic symbol name bound')
        if index == 0xffff: raise ValueError('Extended dynamic section index unsupported')
        symbols.append(dict(name=text, value=value, size=size, binding=inf >> 4,
                            kind=inf & 15, visibility=other & 3, index=index))
    return dict(loads=loads, dynamic=dyn, tags=tags, symbols=symbols,
                symbols_at=symbols_at, symbols_size=count * 16,
                strings_at=strings_at, strings_size=len(strings), hash_at=hash_at,
                hash_size=hash_size, raw_symbols=symbol_bytes)


def observed_symbols(view):
    imports, exports, weak = set(), set(), set(); invalid = 0
    for s in view['symbols']:
        if not s['name'] or s['binding'] not in (1, 2): continue
        if s['index'] == 0:
            (weak if s['binding'] == 2 else imports).add(s['name'])
        elif s['visibility'] in (0, 3):
            # Stripped section numbers are not authoritative. Validate real
            # addresses, allowing documented ELF absolute and TLS symbols.
            mapped = any(p['address'] <= s['value'] and s['value'] + max(1, s['size']) <= p['address'] + p['memsz'] for p in view['loads'])
            if mapped or s['index'] == 0xfff1 or s['kind'] == 6: exports.add(s['name'])
            else: invalid += 1
    return dict(imports=sorted(imports), exports=sorted(exports), weak_imports=sorted(weak),
                symbols_observed=len(view['symbols']), invalid_symbol_addresses=invalid,
                symbol_source='PT_DYNAMIC/SysV hash; no section-count inference',
                symbol_versions_qualified=False, calling_signatures_qualified=False)


def observed_relocations(raw):
    """Observe dynamic ARM relocations, including section-stripped IFS objects.

    Does not apply relocations or claim loader support. In particular, ELF EABI5
    alone says nothing about an old loader's support for R_ARM_REL32.
    """
    view = dynamic_view(raw); tags = view['tags']; rows = []
    tables = []
    for address, size, entry, width, label in ((17, 18, 19, 8, 'REL'), (7, 8, 9, 12, 'RELA')):
        present = {address, size, entry} & tags.keys()
        if present:
            if present != {address, size, entry} or tags[entry] != width:
                raise ValueError('Incomplete or invalid relocation table')
            tables.append((tags[address], tags[size], width, label))
    if {2, 20, 23} & tags.keys():
        if not {2, 20, 23} <= tags.keys() or tags[20] not in (7, 17):
            raise ValueError('Incomplete or invalid PLT relocation table')
        tables.append((tags[23], tags[2], 12 if tags[20] == 7 else 8, 'PLT'))
    for address, size, width, label in tables:
        if size % width or size // width + len(rows) > MAX_SYMBOLS:
            raise ValueError('Relocation count bound')
        if not size: continue
        mappings = [p['offset'] + address - p['address'] for p in view['loads']
                    if p['address'] <= address and address + size <= p['address'] + p['filesz']]
        if len(mappings) != 1:
            raise ValueError('Missing or ambiguous relocation mapping')
        for at in range(mappings[0], mappings[0] + size, width):
            target, info = struct.unpack_from('<II', raw, at)
            symbol, kind = info >> 8, info & 255
            if symbol >= len(view['symbols']): raise ValueError('Relocation symbol index bound')
            # R_ARM_NONE is allowed to have an unused zero destination.
            if kind and not any(p['address'] <= target and target + 4 <= p['address'] + p['memsz'] for p in view['loads']):
                raise ValueError('Relocation destination outside loaded memory')
            rows.append({'table':label, 'type':kind, 'symbol':view['symbols'][symbol]['name']})
    counts = {}
    for row in rows: counts[str(row['type'])] = counts.get(str(row['type']), 0) + 1
    return {'count':len(rows), 'types':counts, 'symbols':sorted({r['symbol'] for r in rows if r['symbol']}),
            'R_ARM_REL32_present':any(r['type'] == 3 for r in rows),
            'loader_support_qualified':False, 'executed':False}


def linker_section_view(raw):
    """Restore a private static-link view of actual bytes; never a fake libc.

    GNU BFD ignores the dynamic symbols in section-stripped QNX IFS objects.
    New section descriptions and rebased section indices expose those same
    symbols to the linker. Code/data, program headers, dynamic entries and
    addresses remain unchanged; ELF section bookkeeping fields change. The
    appended symbols are not a runnable/redistributable SDK.
    """
    v = dynamic_view(raw); out = bytearray(raw); names = bytearray(b'\0')
    sections = [(0,) * 10]; ranges = []

    def name(text):
        at = len(names); names.extend(text.encode() + b'\0'); return at

    # Index 1 reserved for section names.
    sections.append(None)
    for n, p in enumerate(v['loads']):
        flags = 2 | (1 if p['flags'] & 2 else 0) | (4 if p['flags'] & 1 else 0)
        index = len(sections)
        sections.append((name('.load' + str(n)), 1, flags, p['address'], p['offset'], p['filesz'], 0, 0, 1, 0))
        ranges.append((p['address'], p['address'] + p['filesz'], index))
        if p['memsz'] > p['filesz']:
            index = len(sections)
            sections.append((name('.bss' + str(n)), 8, flags, p['address'] + p['filesz'], p['offset'] + p['filesz'], p['memsz'] - p['filesz'], 0, 0, 1, 0))
            ranges.append((p['address'] + p['filesz'], p['address'] + p['memsz'], index))
    raw_symbols = bytearray(v['raw_symbols'])
    first_global = next((n for n, s in enumerate(v['symbols']) if s['binding'] != 0), len(v['symbols']))
    if any(s['binding'] == 0 for s in v['symbols'][first_global:]):
        raise ValueError('Noncanonical dynamic symbol binding order')
    for n, s in enumerate(v['symbols']):
        if s['index'] in (0, 0xfff1): continue
        if s['kind'] == 6: raise ValueError('TLS section reconstruction requires a qualified TLS layout')
        matches = [index for lo, hi, index in ranges if lo <= s['value'] and s['value'] + max(1, s['size']) <= hi]
        if not matches and s['name'] == '_stack' and s['kind'] == 0 and s['size'] == 0:
            # QNX's stripped stack-size linker marker is not a callable address.
            # Retain its numeric value as an ELF absolute symbol in this view.
            struct.pack_into('<H', raw_symbols, n * 16 + 14, 0xfff1)
            continue
        if len(matches) != 1: raise ValueError('Cannot preserve defined symbol address in linker view')
        struct.pack_into('<H', raw_symbols, n * 16 + 14, matches[0])
    while len(out) % 4: out.append(0)
    symoff = len(out); out.extend(raw_symbols)
    string_index = len(sections)
    sections.append((name('.dynstr'), 3, 2, v['tags'][5], v['strings_at'], v['strings_size'], 0, 0, 1, 0))
    symbol_index = len(sections)
    sections.append((name('.dynsym'), 11, 2, v['tags'][6], symoff, len(raw_symbols), string_index, first_global, 4, 16))
    sections.append((name('.hash'), 5, 2, v['tags'][4], v['hash_at'], v['hash_size'], symbol_index, 0, 4, 4))
    sections.append((name('.dynamic'), 6, 3, v['dynamic']['address'], v['dynamic']['offset'], v['dynamic']['filesz'], string_index, 0, 4, 8))
    names_offset = len(out); out.extend(names)
    sections[1] = (0, 3, 0, 0, names_offset, len(names), 0, 0, 1, 0)
    while len(out) % 4: out.append(0)
    section_offset = len(out)
    for s in sections: out.extend(struct.pack('<IIIIIIIIII', *s))
    struct.pack_into('<I', out, 32, section_offset)
    struct.pack_into('<HHH', out, 46, 40, len(sections), 1)
    return bytes(out)
