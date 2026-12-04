#!/usr/bin/env python3
"""Inspect retained reference IFS objects; never execute firmware."""
import argparse,json
from syncscan.ifs_analysis import analyze
from pathlib import Path
p=argparse.ArgumentParser(description=__doc__);p.add_argument('inspection',type=Path);p.add_argument('--root',type=Path)
a=p.parse_args();r=analyze(a.inspection,a.root)
print(json.dumps({key:{'entries':len(value['entries']),'elf':sum(e.get('elf') is not None for e in value['entries']),'checksum':value['checksum']} for key,value in r['images'].items()},indent=2))
