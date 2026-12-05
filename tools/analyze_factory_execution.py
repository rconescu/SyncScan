#!/usr/bin/env python3
"""Verified retained23188 dependency graph. Inert inspection, never execution.

The full symbol graph stays private. Normal-radio and updater namespaces remain
distinct: seeing a similarly named updater library never resolves a normal edge.
"""
import json
from pathlib import Path
from syncscan.package import ROOT
from syncscan.packages import digest_file
from syncscan.compatibility_analysis import inspect_symbols
from syncscan.integrity import atomic_json


def analyze():
    root = Path.home() / 'Library/Caches/SyncScanEngineering/ifs-tools'
    catalog = json.loads((root / 'nested-analysis.json').read_text())
    objects = {}; limitations = []
    for image, contents in catalog['images'].items():
        if contents['checksum']['valid'] is not True:
            raise ValueError('Image checksum failed')
        folder = root / 'build/images' / ('objects-' + contents['source_sha256'][:16])
        for entry in contents['entries']:
            if not entry.get('elf'):
                continue
            path = folder / entry['elf']
            if path.is_symlink() or digest_file(path) != entry['sha256']:
                raise ValueError('Retained object integrity failed')
            identifier = image + ':' + entry['path']
            try:
                observation = inspect_symbols(path)
            except ValueError as error:
                limitations.append({'object': identifier, 'error': str(error)[:180]})
                continue
            objects[identifier] = {
                **observation, 'path': entry['path'], 'sha256': entry['sha256'],
                'bytes': entry['bytes'], 'image': image,
                'namespace': 'updater' if image == 'outer/QNX-IFS' else 'normal-application',
            }
    # Include existing first-layer retained objects. No extraction or duplicate.
    first = Path.home() / 'Library/Application Support/SyncScan Manager/package-cache/inspection/ford-reference-e80fdbd52eb1/analysis'
    for entry in json.loads((first / 'elf-analysis.json').read_text())['elfs']:
        if entry.get('parse_error'):
            continue
        path = first / entry['retained_path']
        if path.is_symlink() or digest_file(path) != entry['sha256']:
            raise ValueError('First-layer object integrity failed')
        identifier = 'APPS:' + entry['path']
        try:
            observation = inspect_symbols(path)
        except ValueError as error:
            limitations.append({'object': identifier, 'error': str(error)[:180]})
            continue
        objects[identifier] = {**observation, 'path': entry['path'],
                              'sha256': entry['sha256'], 'bytes': path.stat().st_size,
                              'namespace': 'normal-application', 'image': 'APPS'}
    names = {}
    for identifier, obj in objects.items():
        for name in {Path(obj['path']).name, obj['soname']} - {None}:
            names.setdefault((obj['namespace'], name), []).append(identifier)
    edges = []; candidates = []
    for identifier, obj in objects.items():
        for name in obj['needed']:
            matches = names.get((obj['namespace'], name), [])
            groups = {}
            for match in matches:
                groups.setdefault(objects[match]['sha256'], []).append(match)
            edges.append({'from': identifier, 'library': name, 'providers': matches,
                          'status': 'missing-file' if not matches else
                                    'ambiguous-versions' if len(groups) > 1 else 'observed-file-only'})
        if obj['namespace'] == 'normal-application' and obj['abi'].get('interpreter') == '/usr/lib/ldqnx.so.2':
            candidates.append({'object': identifier, 'bytes': obj['bytes'],
                               'sha256': obj['sha256'], 'libraries': obj['needed'],
                               'imports': obj['imports'], 'executed': False,
                               'execution_permission': 'not-established'})
    candidates.sort(key=lambda x: (len(x['libraries']), x['bytes'], x['object']))
    report = {'kind': 'inert-factory-execution-dependency-graph',
              'package': 'NU5T-14G381-AD_1689364279000.TAR.GZ',
              'apps_image_sha256': catalog['apps_image_sha256'],
              'objects': objects, 'edges': edges, 'candidates': candidates,
              'limitations': limitations, 'factory_executed': False,
              'source_sha256': digest_file(Path(__file__))}
    atomic_json(root / 'factory-execution-graph.json', report)
    target = next(x for x in candidates if x['object'].endswith(':apps/screen_waitfor'))
    summary = {'kind': report['kind'], 'objects': len(objects), 'edges': len(edges),
               'candidate_executables': len(candidates), 'first_graphics_target': target,
               'namespace_missing': {ns: sorted({e['library'] for e in edges
                    if objects[e['from']]['namespace'] == ns and e['status'] == 'missing-file'})
                    for ns in ('normal-application', 'updater')},
               'full_private_graph_sha256': digest_file(root / 'factory-execution-graph.json'),
               'factory_executed': False,
               'separate_dependencies': ['files', 'hardware', 'runtime-behavior', 'execution-permission'],
               'source_sha256': report['source_sha256']}
    atomic_json(ROOT / 'docs/factory-execution-graph.json', summary)
    return summary


if __name__ == '__main__':
    print(json.dumps(analyze(), indent=2))
