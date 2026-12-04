#!/usr/bin/env python3
"""Render the canonical data/parity.json into a reviewable Markdown inventory."""
import argparse
import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def render():
    data = json.loads((ROOT / "data/parity.json").read_text())
    if hashlib.sha256((ROOT / data["source"]).read_bytes()).hexdigest() != data["source_sha256"]:
        raise ValueError("Master directive changed: reconcile inventory first")
    for source in data.get("additional_sources",[]):
        if hashlib.sha256((ROOT/source["path"]).read_bytes()).hexdigest()!=source["sha256"]:raise ValueError("Additional directive specification changed; reconcile inventory")
    seen = set()
    lines = ["# Product and FORScan parity inventory", "", data["note"], "",
             "Canonical data: `data/parity.json`. Regenerate with `python3 tools/feature_inventory.py`.",
             "Evidence paths identify implementation/tests, not an independent hardware receipt.",
             "States apply only to the scope shown in the last column; broader parity stays open.", "",
             "Allowed states: " + ", ".join(data["states"]) + ".", ""]
    section = None
    completion=data.get('completion_matrix',{})
    requirements=completion.get('requirements',[])
    if not requirements:raise ValueError('Three-product completion matrix is missing')
    lines += ['## Current product completion','',completion['scope'],'',
              '| ID / Product | Required function | Execution evidence | Remaining work / dependencies | Acceptance |',
              '|---|---|---|---|---|']
    for item in requirements:
        required={'id','product','required','state','implementation','execution','remaining','dependencies','acceptance','physical_qualified'}
        if set(item)!=required or item['id'] in seen or item['state'] not in ('partial','blocked','demonstrated') or item['physical_qualified']:raise ValueError('Invalid completion requirement')
        seen.add(item['id'])
        for path in item['implementation']+item['execution']:
            if not (ROOT/path).is_file():raise ValueError('Missing completion evidence: '+path)
        cells=[item['id']+' / '+item['product'],item['required'],item['state']+'; '+', '.join(item['execution']),item['remaining']+' '+('; '.join(item['dependencies'])),item['acceptance']]
        lines.append('| '+' | '.join(c.replace('|','\\|') for c in cells)+' |')
    lines += ['', '## Detailed original requirements', '']
    for item in data["items"]:
        if item["id"] in seen or item["state"] not in data["states"]:
            raise ValueError("Duplicate id or invalid state")
        seen.add(item["id"])
        if item["hardware_validated"] or item["state"] == "hardware validated":
            raise ValueError("No physical qualification receipts exist in this checkpoint")
        for evidence in item["evidence"]:
            if not (ROOT / evidence).is_file():
                raise ValueError(f"Missing evidence: {evidence}")
        if section != item["section"]:
            section = item["section"]
            lines += [f"## {section}", "", "| ID | Feature | State | Scope / limitation |", "|---|---|---|---|"]
        lines.append("| " + " | ".join(str(item[k]).replace("|", "\\|") for k in ("id", "feature", "state", "scope")) + " |")
    return "\n".join(lines) + "\n"


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true")
    args = parser.parse_args()
    result = render()
    path = ROOT / "docs/PARITY.md"
    if args.check:
        if not path.is_file() or path.read_text() != result:
            raise SystemExit("Parity view is stale; regenerate it")
    else:
        path.write_text(result)
