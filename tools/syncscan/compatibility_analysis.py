"""Bounded static reference comparison. Never loads or executes inspected code.

Private reports retain observed symbol metadata. Public reports contain aggregate
counts, source hashes and a small allowlist of interface-family observations.
Presence of a name never registers a physical operation or qualifies an ABI.
"""
import argparse
from collections import Counter
import hashlib
import json
import os
from pathlib import Path
import re
import struct
import time

from .integrity import atomic_json, unique_object
from .package import ROOT
from .packages import digest_file
from .reference_packages import _regular, inspect_elf, MAX_ELF

MAX_SYMBOLS = 250000
MAX_STRINGS = 16 * 1024**2
MAX_REPORT = 64 * 1024**2
FAMILIES = {
    'graphics': r'lib(?:screen|egl|gles|qt)|qml|screen_(?:create|destroy|set|post|blit|get)',
    'touch_input': r'(?:^|[/_])(?:touch|hid|input_event)|screen_(?:get|read).*event',
    'notification': r'notification|popup|instutility|utserviceutility',
    'audio': r'libaudio|audio[_/]|audiomanager|mixer|snd_pcm|alsa',
    'bluetooth': r'bluetooth|btaudio|bluego|libbt|bt_(?:spp|connect|open)',
    'usb': r'usb|devu-|io-usb',
    'vehicle_communication': r'canshadow|(?:^|[/_])can[0-9_/.-]|libcan|isotp|j2534|uds_',
    'cip_vip': r'libcip|libvip|(?:^|[/_])(?:cip|vip)(?:[/_.-]|$)',
    'storage': r'statvfs|fsync|devb-|io-blk|qnx6|mount|filesystem',
    'startup_registration': r'autostart|startup|ss_launch|appregistry|applicationmanager|appman|registerapplication',
    'factory_networking': r'libcurl|curl_|https?|dns_sd|socket|(?:^|_)connect',
}
PATTERNS = {key: re.compile(value, re.I) for key, value in FAMILIES.items()}
ABI_KEYS = ('architecture', 'bits', 'endianness', 'osabi', 'abi_version', 'flags',
            'arm_eabi_version', 'float_abi', 'interpreter')


def _text(raw, maximum=4096):
    if len(raw) > maximum or any(c < 32 or c == 127 for c in raw):
        raise ValueError('Unsafe static metadata string')
    try: return raw.decode('utf-8')
    except UnicodeDecodeError: raise ValueError('Unsupported static metadata encoding') from None


def _string(table, offset, *, empty=False):
    if not 0 <= offset < len(table): raise ValueError('Static string offset outside table')
    end = table.find(b'\0', offset, min(len(table), offset + 4097))
    if end < 0: raise ValueError('Unterminated static string')
    value = _text(table[offset:end])
    if not value and not empty: raise ValueError('Empty static name')
    return value


def _uleb(raw, at, end):
    value = 0
    for shift in range(0, 35, 7):
        if at >= end: raise ValueError('Truncated ARM attribute')
        byte = raw[at]; at += 1; value |= (byte & 127) << shift
        if not byte & 128: return value, at
    raise ValueError('Oversized ARM attribute integer')


def arm_attributes(raw, endian):
    """Observe bounded aeabi file attributes, without guessing absent values."""
    if len(raw) > 65536 or not raw or raw[0] != ord('A'):
        raise ValueError('Unsupported ARM attribute container')
    wanted = {5: 'cpu_name', 6: 'cpu_arch', 7: 'cpu_profile', 8: 'arm_isa',
              9: 'thumb_isa', 10: 'fp_arch', 12: 'simd_arch', 28: 'vfp_args'}
    observed = {}; at = 1; sections = 0; unknown = []
    while at < len(raw):
        sections += 1
        if sections > 32 or at + 4 > len(raw): raise ValueError('ARM attribute section bound')
        size = struct.unpack_from(endian + 'I', raw, at)[0]; stop = at + size
        if size < 5 or stop > len(raw): raise ValueError('ARM attribute section range')
        vendor_end = raw.find(b'\0', at + 4, min(stop, at + 260))
        if vendor_end < 0: raise ValueError('ARM attribute vendor unterminated')
        vendor = _text(raw[at + 4:vendor_end], 255); cursor = vendor_end + 1
        if vendor != 'aeabi': at = stop; continue
        subsections = 0
        while cursor < stop:
            subsections += 1; start = cursor; tag, cursor = _uleb(raw, cursor, stop)
            if subsections > 256 or cursor + 4 > stop: raise ValueError('ARM attribute subsection bound')
            length = struct.unpack_from(endian + 'I', raw, cursor)[0]; cursor += 4; finish = start + length
            if finish < cursor or finish > stop: raise ValueError('ARM attribute subsection range')
            if tag != 1: cursor = finish; continue
            count = 0
            while cursor < finish:
                count += 1; key, cursor = _uleb(raw, cursor, finish)
                if count > 256: raise ValueError('ARM attribute count exceeded')
                if key in (4, 5, 65, 67):
                    end = raw.find(b'\0', cursor, min(finish, cursor + 4097))
                    if end < 0: raise ValueError('ARM string attribute unterminated')
                    value = _text(raw[cursor:end]); cursor = end + 1
                elif 6 <= key <= 31 or key in (34, 36, 38, 42, 44, 64, 66, 68, 70):
                    value, cursor = _uleb(raw, cursor, finish)
                elif key == 32:
                    _, cursor = _uleb(raw, cursor, finish)
                    end = raw.find(b'\0', cursor, min(finish, cursor + 4097))
                    if end < 0: raise ValueError('ARM compatibility attribute unterminated')
                    cursor = end + 1; continue
                else:
                    # Unknown encodings are not decoded using a guessed parity rule.
                    unknown.append(key); cursor = finish; continue
                if key in wanted:
                    name = wanted[key]
                    if name in observed and observed[name] != value:
                        raise ValueError('Contradictory ARM file attributes')
                    observed[name] = value
            cursor = finish
        at = stop
    return {'observed_file_attributes': observed, 'unparsed_tags': sorted(set(unknown)),
            'absent_attributes': 'not inferred; whole-binary ABI compatibility unqualified'}


def inspect_symbols(path):
    """ELF .dynsym inspection with bounded ARM32 stripped-table fallback."""
    base = inspect_elf(path)
    stream, info = _regular(path, MAX_ELF)
    with stream:
        def read(offset, size):
            if offset < 0 or size < 0 or offset + size > info.st_size:
                raise ValueError('ELF section range exceeded')
            stream.seek(offset); raw = stream.read(size)
            if len(raw) != size: raise ValueError('ELF changed during static analysis')
            return raw
        ident = read(0, 16); bits = base['bits']; endian = '<' if ident[5] == 1 else '>'
        header = struct.unpack(endian + ('HHIIIIIHHHHHH' if bits == 32 else 'HHIQQQIHHHHHH'), read(16, 36 if bits == 32 else 48))
        shoff, entsize, count, names_index = header[5], header[10], header[11], header[12]
        result = {'schema_version': 1, 'abi': {key: base[key] for key in ABI_KEYS},
                  'needed': base['needed'], 'soname': base['soname'], 'imports': [], 'exports': [],
                  'weak_imports': [], 'symbols_observed': 0, 'arm_attributes': None,
                  'executed': False, 'runtime_qualified': False}
        if shoff == 0 and count == 0:
            if bits == 32 and base['architecture'] == 'ARM' and base['elf_type'] in (2, 3):
                from .elf_dynamic import dynamic_view, observed_symbols, DynamicSymbolsUnavailable
                try: result.update(observed_symbols(dynamic_view(read(0, info.st_size))))
                except DynamicSymbolsUnavailable: pass
                else:
                    result['status'] = 'observed-from-program-headers'; return result
            result['status'] = 'section-table-absent'; return result
        required = 40 if bits == 32 else 64
        if not 1 <= count <= 4096 or entsize != required or names_index == 65535 or names_index >= count or shoff < (52 if bits == 32 else 64):
            raise ValueError('Unsupported ELF section table')
        table = read(shoff, count * entsize); sections = []
        for n in range(count):
            s = struct.unpack_from(endian + ('IIIIIIIIII' if bits == 32 else 'IIQQQQIIQQ'), table, n * entsize)
            name, kind, flags, addr, offset, size, link, extra, align, entity = s
            if kind != 8 and offset + size > info.st_size: raise ValueError('ELF section outside file')
            sections.append({'name': name, 'type': kind, 'offset': offset, 'size': size, 'link': link, 'entsize': entity})
        names = sections[names_index]
        if names['type'] != 3 or not 1 <= names['size'] <= MAX_STRINGS:
            raise ValueError('Invalid ELF section names')
        name_data = read(names['offset'], names['size'])
        imports = set(); exports = set(); weak = set(); bindings = Counter(); kinds = Counter(); dynsym_seen = 0; invalid_indices = 0
        for section in sections:
            name = _string(name_data, section['name'], empty=True)
            if section['type'] == 0x70000003:
                if result['arm_attributes'] is not None: raise ValueError('Duplicate ARM attribute section')
                result['arm_attributes'] = arm_attributes(read(section['offset'], section['size']), endian)
            if section['type'] != 11: continue
            dynsym_seen += 1
            if dynsym_seen > 1: raise ValueError('Multiple ELF dynamic symbol tables')
            symsize = 16 if bits == 32 else 24
            if section['entsize'] != symsize or section['size'] % symsize or section['size'] // symsize > MAX_SYMBOLS or section['link'] >= count:
                raise ValueError('Dynamic symbol table bounds')
            linked = sections[section['link']]
            if linked['type'] != 3 or not 1 <= linked['size'] <= MAX_STRINGS:
                raise ValueError('Invalid dynamic symbol string table')
            strings = read(linked['offset'], linked['size']); raw = read(section['offset'], section['size'])
            for offset in range(0, len(raw), symsize):
                if bits == 32: st_name, value, size, st_info, other, index = struct.unpack_from(endian + 'IIIBBH', raw, offset)
                else: st_name, st_info, other, index, value, size = struct.unpack_from(endian + 'IBBHQQ', raw, offset)
                if index == 65535: raise ValueError('Extended symbol section index unsupported')
                if 0 < index < 0xff00 and index >= count:
                    # Some stripped QNX objects retain a _stack linker marker
                    # with an obsolete index. Record and exclude it; never use
                    # that index to read a section or count a callable export.
                    invalid_indices += 1; continue
                binding = st_info >> 4; kind = st_info & 15; visibility = other & 3
                bindings[str(binding)] += 1; kinds[str(kind)] += 1
                symbol = _string(strings, st_name, empty=True)
                if not symbol or binding not in (1, 2): continue
                if index == 0:
                    (weak if binding == 2 else imports).add(symbol)
                elif visibility in (0, 3): exports.add(symbol)
            result['symbols_observed'] = section['size'] // symsize
        after = os.fstat(stream.fileno())
        if (after.st_size, after.st_mtime_ns) != (info.st_size, info.st_mtime_ns): raise ValueError('ELF changed during static analysis')
        if not dynsym_seen and bits == 32 and base['architecture'] == 'ARM' and base['elf_type'] in (2, 3):
            from .elf_dynamic import dynamic_view, observed_symbols, DynamicSymbolsUnavailable
            # A static executable need not contain PT_DYNAMIC. Distinguish it
            # from a stripped dynamic object; malformed dynamic data is refused.
            phoff, phsize, phcount = header[4], header[8], header[9]
            if phsize == 32 and 0 < phcount <= 128:
                program = read(phoff, phsize * phcount)
                if any(struct.unpack_from(endian + 'I', program, n * phsize)[0] == 2 for n in range(phcount)):
                    try: result.update(observed_symbols(dynamic_view(read(0, info.st_size))))
                    except DynamicSymbolsUnavailable: pass
                    else:
                        result['status'] = 'observed-from-program-headers'; return result
    result.update(status=('observed-with-limitations' if invalid_indices else 'observed') if dynsym_seen else 'dynamic-symbol-table-absent', imports=sorted(imports), exports=sorted(exports),
                  weak_imports=sorted(weak), bindings=dict(bindings), symbol_types=dict(kinds),
                  invalid_symbol_section_indices=invalid_indices, symbol_versions_qualified=False, calling_signatures_qualified=False)
    return result


def _json(path, limit=MAX_REPORT):
    stream, info = _regular(path, limit)
    with stream:
        raw = stream.read(limit + 1)
    if len(raw) > limit: raise ValueError('Static report input exceeded bound')
    return json.loads(raw, object_pairs_hook=unique_object)


def _safe_within(path, root):
    path = Path(path).absolute(); root = Path(root).absolute()
    if not path.is_relative_to(root) or path == root:
        raise ValueError('Static reference path escaped managed inspection root')
    if path.is_symlink() or any(p.is_symlink() and str(p) not in ('/tmp', '/var') for p in path.parents):
        raise ValueError('Symlinked static reference path')
    return path


def inspect_reference(path, *, inspection_root=None, timeout=120, cache=None):
    """Re-use retained inert ELF objects and metadata; never extract firmware again."""
    if type(timeout) not in (int, float) or not 0 < timeout <= 600: raise ValueError('Invalid static analysis deadline')
    started = time.monotonic(); path = Path(path).absolute()
    root = Path(inspection_root).absolute() if inspection_root else path.parent.parent
    _safe_within(path, root); report = _json(path, 1048576)
    if not isinstance(report, dict) or report.get('kind') != 'qnx-runtime-factory-candidate' or report.get('executed') is not False:
        raise ValueError('Expected an inert reference report')
    part = report.get('part_number'); version = report.get('version'); source = report.get('source_sha256')
    if not isinstance(part, str) or not re.fullmatch(r'[A-Z0-9]{4}-14G381-[A-Z0-9]{2,4}', part) or not isinstance(version, str) or not re.fullmatch(r'SYNCGen3\.0_[0-9.]+_PRODUCT', version) or not isinstance(source, str) or not re.fullmatch('[a-f0-9]{64}', source):
        raise ValueError('Unvalidated reference identity')
    if not isinstance(report.get('paths'), dict) or not isinstance(report['paths'].get('analysis'), str) or not isinstance(report.get('image'), dict) or not re.fullmatch('[a-f0-9]{64}', str(report['image'].get('image_sha256', ''))) or type(report.get('source_bytes')) is not int or not 0 < report['source_bytes'] <= 8*1024**3:
        raise ValueError('Invalid reference provenance fields')
    analysis = _safe_within(report['paths']['analysis'], root)
    elf_path = analysis / 'elf-analysis.json'; inventory_path = analysis / 'inventory.json'
    listing = _json(elf_path); inventory = _json(inventory_path)
    if not isinstance(listing, dict) or not isinstance(inventory, dict) or not isinstance(listing.get('elfs'), list) or not isinstance(inventory.get('entries'), list):
        raise ValueError('Invalid reference namespace object')
    if len(listing['elfs']) > 2048 or len(inventory['entries']) > 100000 or any(not isinstance(e, dict) for e in listing['elfs'] + inventory['entries']):
        raise ValueError('Reference namespace bound exceeded')
    if inventory.get('image_sha256') != report['image']['image_sha256']: raise ValueError('Reference image provenance mismatch')
    inventory_elf = {e.get('path'): e.get('sha256') for e in inventory['entries'] if e.get('format') == 'ELF'}
    objects = {}; shared = cache if cache is not None else {}; total_symbols = 0
    for item in listing['elfs']:
        if time.monotonic() - started > timeout: raise ValueError('Static reference analysis deadline exceeded')
        sha = item.get('sha256'); retained = item.get('retained_path'); virtual = item.get('path')
        if not isinstance(sha, str) or not re.fullmatch('[a-f0-9]{64}', sha) or retained != 'elf/' + sha + '.elf' or not isinstance(virtual, str) or not virtual.startswith('/') or any(part in ('', '.', '..') for part in virtual.split('/')[1:]) or len(virtual) > 240 or any(ord(c)<32 or ord(c)==127 for c in virtual) or virtual in objects:
            raise ValueError('Unsafe retained ELF association')
        if inventory_elf.get(virtual) != sha: raise ValueError('ELF namespace/provenance association changed')
        binary = _safe_within(analysis / retained, root)
        if digest_file(binary) != sha: raise ValueError('Retained ELF content changed')
        if sha not in shared:
            shared[sha] = inspect_symbols(binary)
            if digest_file(binary) != sha: raise ValueError('ELF changed during symbol analysis')
        observed = shared[sha]; total_symbols += observed['symbols_observed']
        if total_symbols > 2500000: raise ValueError('Aggregate dynamic symbol budget exceeded')
        objects[virtual] = {'sha256': sha, **observed}
    family = {}
    for name, pattern in PATTERNS.items():
        matches = []
        for virtual, obj in objects.items():
            paths = [virtual, *obj['needed']]; sym = [s for s in obj['imports'] + obj['exports'] if pattern.search(s)]
            if pattern.search(virtual) or any(pattern.search(s) for s in obj['needed']) or sym:
                matches.append({'path': virtual, 'symbol_matches': len(sym), 'dependency_matches': sum(bool(pattern.search(s)) for s in paths)})
        family[name] = {'candidate_binary_count': len(matches), 'candidates': matches, 'qualification': 'lexical static observation only; operation and calling convention unqualified'}
    # Only allowlisted system-resource path metadata; no config file contents.
    relevant = []
    for item in inventory['entries']:
        name = item.get('path', '')
        if isinstance(name, str) and name.startswith(('/apps/', '/etc/', '/usr/')) and len(name) <= 240 and (Path(name).name in ('SS_LaunchProcesses', 'SS_LaunchExtractInPlace', 'AppLaunch.json', 'hmi_capabilities.json', 'smartDeviceLink.ini', 'policy_usb.cfg') or (name.startswith('/etc/') and any(term in name.lower() for term in ('startup', 'autostart', 'appregistry', 'appmanager', 'notification', 'screen.conf', 'graphics.conf', 'touch.calib', 'usb.conf', 'audio.conf', 'bluetooth.conf', 'acoustic.conf')))):
            relevant.append({k: item[k] for k in ('path', 'kind', 'bytes', 'sha256') if k in item})
            if len(relevant) > 512: raise ValueError('Relevant static metadata inventory limit')
    return {'schema_version': 1, 'part_number': part, 'version': version, 'source_sha256': source,
            'source_bytes': report['source_bytes'], 'image_sha256': report['image']['image_sha256'],
            'analysis_sha256': digest_file(path), 'elf_manifest_sha256': digest_file(elf_path),
            'inventory_sha256': digest_file(inventory_path), 'objects': objects, 'families': family,
            'resource_path_metadata': relevant, 'dynamic_symbols': total_symbols,
            'executed': False, 'physical_qualified': False}


def dependency_graph(objects):
    """Archive namespace candidates, not a loader or an execution decision.

    Identical library names at different paths stay ambiguous. Search order,
    symbol versions, IPC services and graphics drivers are not guessed.
    """
    if not isinstance(objects,dict) or not 1<=len(objects)<=2048:raise ValueError('Bounded executable namespace required')
    index={}
    for path,obj in objects.items():
        if not isinstance(path,str) or not path.startswith('/') or '..' in Path(path).parts or not isinstance(obj,dict):raise ValueError('Invalid executable association')
        names={Path(path).name}
        if obj.get('soname'):names.add(obj['soname'])
        for name in names:
            if not isinstance(name,str) or '/' in name or not re.fullmatch(r'[A-Za-z0-9_.+-]{1,160}',name):raise ValueError('Invalid library name')
            index.setdefault(name,[]).append(path)
    graph={};missing=set();ambiguous=set();loaders=set()
    for path,obj in objects.items():
        deps=obj.get('needed',[])
        if not isinstance(deps,list) or len(deps)>256:raise ValueError('Dependency bound exceeded')
        edges=[]
        for name in deps:
            if not isinstance(name,str) or not re.fullmatch(r'[A-Za-z0-9_.+-]{1,160}',name):raise ValueError('Unsafe library dependency')
            candidates=sorted(index.get(name,[]));edges.append({'name':name,'namespace_candidates':candidates})
            if not candidates:missing.add(name)
            if len(candidates)>1:ambiguous.add(name)
        interpreter=obj.get('abi',{}).get('interpreter')
        if interpreter:loaders.add(interpreter)
        graph[path]=edges
    return {'objects':graph,'dependency_names':len({e['name'] for edges in graph.values() for e in edges}),
            'absent_from_inspected_namespace':sorted(missing),'ambiguous_namespace_names':sorted(ambiguous),'declared_loaders':sorted(loaders),
            'executed':False,'dependency_resolution_qualified':False,
            'limitations':['Library presence is not loader search-order or ABI compatibility','Package namespace is not the installed operating system','QNX runtime, drivers, IPC services and off-device execution permission remain independent prerequisites']}

def execution_requirements(report_path,output,*,inspection_root=None):
    ref=inspect_reference(report_path,inspection_root=inspection_root)
    graph=dependency_graph(ref['objects'])
    report={'kind':'inert-factory-execution-requirements','schema_version':1,'package':{k:ref[k] for k in ('part_number','version','source_sha256','image_sha256','elf_manifest_sha256','inventory_sha256')},'graph':graph,
            'families':ref['families'],'startup_resource_metadata':ref['resource_path_metadata'],
            'source_sha256':digest_file(Path(__file__)),'factory_executed':False,'QNX_booted':False,'physical_qualification':False}
    atomic_json(output,report);return report

def compare_references(report_paths, output=None, public_output=None, *, inspection_root=None, timeout=120):
    if not isinstance(report_paths, (list, tuple)) or len(report_paths) != 2:
        raise ValueError('Two exact reference reports are required')
    started = time.monotonic(); cache = {}
    sources = {'tools/syncscan/compatibility_analysis.py': digest_file(Path(__file__)), 'tools/syncscan/reference_packages.py': digest_file(Path(__file__).with_name('reference_packages.py'))}
    refs = [inspect_reference(path, inspection_root=inspection_root, timeout=timeout, cache=cache) for path in report_paths]
    a, b = refs
    if a['source_sha256'] == b['source_sha256']: raise ValueError('Distinct exact reference packages required')
    common = sorted(a['objects'].keys() & b['objects'].keys()); changes = []
    for name in common:
        if time.monotonic() - started > timeout: raise ValueError('Cross-version analysis deadline exceeded')
        old, new = a['objects'][name], b['objects'][name]
        before, after = set(old['exports']), set(new['exports'])
        changes.append({'path': name, 'content_equal': old['sha256'] == new['sha256'], 'abi_metadata_equal': old['abi'] == new['abi'],
                        'arm_attributes_equal': old['arm_attributes'] == new['arm_attributes'], 'needed_equal': sorted(old['needed']) == sorted(new['needed']),
                        'exports_added': sorted(after - before), 'exports_removed': sorted(before - after),
                        'imports_added': sorted(set(new['imports']) - set(old['imports'])),
                        'imports_removed': sorted(set(old['imports']) - set(new['imports'])),
                        'symbol_surface_equal': before == after and set(old['imports']) == set(new['imports']),
                        'runtime_compatibility': 'not established; symbol names omit signatures, symbol versions and runtime services'})
    aggregate = {'schema_version': 1, 'kind': 'static-sync-compatibility-matrix',
                 'references': [{k: ref[k] for k in ('part_number', 'version', 'source_sha256', 'source_bytes', 'image_sha256', 'analysis_sha256', 'elf_manifest_sha256', 'inventory_sha256', 'dynamic_symbols')} | {'elf_objects': len(ref['objects'])} for ref in refs],
                 'comparison': {'common_paths': len(common), 'unchanged_content': sum(c['content_equal'] for c in changes),
                                'same_observed_abi_metadata': sum(c['abi_metadata_equal'] for c in changes),
                                'same_observed_symbol_surface': sum(c['symbol_surface_equal'] for c in changes),
                                'changed_dependency_lists': sum(not c['needed_equal'] for c in changes),
                                'paths_with_removed_exports': sum(bool(c['exports_removed']) for c in changes),
                                'paths_with_added_exports': sum(bool(c['exports_added']) for c in changes),
                                'removed_paths': len(a['objects'].keys() - b['objects'].keys()),
                                'added_paths': len(b['objects'].keys() - a['objects'].keys())},
                 'interface_families': {family: {'reference_binary_counts': [ref['families'][family]['candidate_binary_count'] for ref in refs],
                                               'observed_in_both': all(ref['families'][family]['candidate_binary_count'] for ref in refs),
                                               'classification': 'lexical static candidate; no operational access established'} for family in FAMILIES},
                 'source_sha256': sources,
                 'runtime_executed': False, 'factory_execution_qualified': False, 'physical_hardware_qualified': False,
                 'limitations': ['Static symbol names are not calling-signature or behavioral compatibility.', 'Shared dependencies may live in QNX boot IFS or other packages, not this APPS image.', 'Factory notification/homebrew helpers and actual APIM peripherals remain unqualified.', 'No proprietary binary, configuration-file content or symbol table is included in the public aggregate.']}
    exports = [set(s for obj in ref['objects'].values() for s in obj['exports']) for ref in refs]
    imports = [set(s for obj in ref['objects'].values() for s in obj['imports']) for ref in refs]
    aggregate['symbol_totals'] = [{'unique_exports': len(ex), 'unique_strong_imports': len(im), 'strong_imports_not_exported_by_this_image': len(im - ex)} for ex, im in zip(exports, imports)]
    aggregate['arm_file_attributes'] = [{key: dict(sorted(Counter(str(obj['arm_attributes']['observed_file_attributes'].get(key, 'not-explicit')) for obj in ref['objects'].values() if obj['arm_attributes']).items())) for key in ('cpu_name','cpu_arch','cpu_profile','vfp_args','fp_arch')} for ref in refs]
    aggregate['unqualified_symbol_section_markers'] = [sum(obj.get('invalid_symbol_section_indices', 0) for obj in ref['objects'].values()) for ref in refs]
    aggregate['resource_metadata_counts'] = [len(ref['resource_path_metadata']) for ref in refs]
    aggregate['private_detail_available'] = output is not None
    aggregate['measurements'] = {'wall_seconds': round(time.monotonic()-started, 3), 'unique_elf_contents_parsed': len(cache), 'metadata_only': True}
    aggregate['sources_unchanged_during_analysis'] = sources == {name: digest_file(ROOT/name) for name in sources}
    if not aggregate['sources_unchanged_during_analysis']: raise ValueError('Static analyzer source changed during execution')
    detail = {'aggregate': aggregate, 'references': refs, 'path_comparisons': changes}
    if output:
        encoded = json.dumps(detail, sort_keys=True)
        if len(encoded.encode()) > MAX_REPORT: raise ValueError('Private static matrix output exceeds bound')
        atomic_json(output, detail)
    if public_output: atomic_json(public_output, aggregate)
    return aggregate


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--inspection-root', type=Path, required=True)
    parser.add_argument('--reference', action='append', type=Path, required=True)
    parser.add_argument('--output', type=Path, required=True)
    parser.add_argument('--public-output', type=Path)
    args = parser.parse_args()
    print(json.dumps(compare_references(args.reference, args.output, args.public_output, inspection_root=args.inspection_root), indent=2))

if __name__ == '__main__': main()
