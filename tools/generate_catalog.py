#!/usr/bin/env python3
"""Validate versioned authored definitions and generate portable build inputs."""
import argparse
import hashlib
import json
from pathlib import Path
import re

ROOT = Path(__file__).resolve().parents[1]


def definitions(root=ROOT):
    knowledge = json.loads((root / "data/knowledge.json").read_text())
    app = json.loads((root / "data/application.json").read_text())
    if knowledge.get("schema_version") != 1 or knowledge.get("hardware_validated") is not False or app.get("schema_version") != 1 or app.get("kind") != "authored-application-definitions" or app.get("hardware_validated") is not False:
        raise ValueError("Unsupported/unqualified definition envelope")
    for key, rows in (("profiles", knowledge["profiles"]), ("modules", knowledge["modules"]), ("configuration", knowledge["configuration_definitions"]), ("pids", app["pids"])):
        ids = [row["id"] for row in rows]
        if not 1 <= len(ids) <= 16 or len(set(ids)) != len(ids) or any(not re.fullmatch(r"[A-Za-z0-9_-]{1,48}", x) for x in ids):
            raise ValueError("Invalid " + key + " identifiers/count")
    if set(app["profile_capabilities"]) != {p["id"] for p in knowledge["profiles"]}:
        raise ValueError("Each profile needs an explicit capability definition")
    for profile in knowledge["profiles"]:
        if profile["validation"] != "synthetic fixture only" or profile["diagnostic_addresses"]:
            raise ValueError("Authored fixture cannot assert physical routing")
        if profile["manufacturer"] not in ("Ford", "Lincoln") or type(profile["model_year"]) is not int or not 1900 <= profile["model_year"] <= 2100:
            raise ValueError("Invalid vehicle family/year")
        caps = app["profile_capabilities"][profile["id"]]
        for name, rows in (("modules", knowledge["modules"]), ("pids", app["pids"]), ("configuration", knowledge["configuration_definitions"])):
            if not isinstance(caps[name], list) or len(set(caps[name])) != len(caps[name]) or set(caps[name]) - {r["id"] for r in rows}:
                raise ValueError("Unknown/duplicate profile capability")
    if len({p["pid"] for p in app["pids"]}) != len(app["pids"]) or any(type(p["pid"]) is not int or p["pid"] not in (5,12,13,66) for p in app["pids"]):
        raise ValueError("No matching virtual provider or shared decoder")
    module_ids = {m["id"] for m in knowledge["modules"]}
    if set(app["virtual_modules"]) != module_ids or any(p["module"] not in module_ids for p in app["pids"]):
        raise ValueError("Missing virtual module routing definition")
    for m in knowledge["modules"]:
        address=app["virtual_modules"][m["id"]]["address"]
        if type(address) is not int or not 0 <= address <= 0x1fffffff or m["network"] not in ("SIM-HS-CAN1","SIM-HS-CAN2","SIM-HS-CAN3","SIM-MS-CAN"):
            raise ValueError("Invalid virtual network/address")
    for cap in app["profile_capabilities"].values():
        if any(p["module"] not in cap["modules"] for p in app["pids"] if p["id"] in cap["pids"]):
            raise ValueError("PID owner is absent from this profile")
    for dtc in app["dtcs"]:
        if dtc["module"] not in module_ids or len(dtc["bytes"])!=2 or any(type(b) is not int or not 0<=b<=255 for b in dtc["bytes"]):
            raise ValueError("Invalid DTC definition")
    for row in knowledge["configuration_definitions"]:
        initial = knowledge["configuration_defaults"][row["id"]]
        if row["type"] == "boolean" and type(initial) is not bool:
            raise ValueError("Boolean definition/default mismatch")
        if row["type"] == "enum" and (not row["values"] or len(set(row["values"])) != len(row["values"]) or initial not in row["values"]):
            raise ValueError("Enum definition/default mismatch")
        if row["type"] == "number" and (type(initial) is not int or not row["min"] <= initial <= row["max"]):
            raise ValueError("Number definition/default mismatch")
        if row["type"] not in ("boolean", "enum", "number"):
            raise ValueError("Unknown configuration kind")
    return knowledge, app


def generate(output, root=ROOT):
    knowledge, app = definitions(root)
    def string(s):
        if not isinstance(s, str) or not 1 <= len(s) <= 160 or any(ord(c) < 32 or ord(c)>126 for c in s):
            raise ValueError("Definition text must be bounded printable ASCII")
        return json.dumps(s)
    def mask(names, rows):
        return sum(1 << i for i, row in enumerate(rows) if row["id"] in names)
    lines = ['/* Generated from versioned definitions. Do not edit. */', '#include "syncscan/application.h"']
    lines += ['static const ss_module_def modules[] = {']
    for i, row in enumerate(knowledge["modules"]):
        virtual=app["virtual_modules"][row["id"]]
        network=("SIM-HS-CAN1","SIM-HS-CAN2","SIM-HS-CAN3","SIM-MS-CAN").index(row["network"])
        lines.append('{%s,%s,%s,%du,%d},' % (string(row["id"]), string(row["name"]), string(row["network"]), virtual["address"], network))
    lines += ['};', 'static const ss_pid_def pids[] = {']
    for row in app["pids"]:
        module=next(i for i,m in enumerate(knowledge["modules"]) if m["id"]==row["module"])
        lines.append('{%s,%s,%s,%du,%du},' % (string(row["id"]),string(row["title"]),string(row["unit"]),row["pid"],module))
    lines += ['};', 'static const ss_config_def config[] = {']
    for row in knowledge["configuration_definitions"]:
        kind=row["type"]; initial=knowledge["configuration_defaults"][row["id"]]
        low, high = (0,1) if kind == "boolean" else (0,len(row["values"])-1) if kind == "enum" else (row["min"],row["max"])
        initial = row["values"].index(initial) if kind == "enum" else int(initial)
        lines.append('{%s,%d,%d,%d,%d},' % (string(row["id"]), ("boolean","enum","number").index(kind),low,high,initial))
    lines += ['};','static const ss_dtc_def dtcs[] = {']
    for row in app["dtcs"]:
        module=next(i for i,m in enumerate(knowledge["modules"]) if m["id"]==row["module"])
        lines.append('{%du,%du,%du,%s},' % (module,*row["bytes"],string(row["description"])))
    lines += ['};','static const ss_profile_def profiles[] = {']
    for row in knowledge["profiles"]:
        cap=app["profile_capabilities"][row["id"]]
        lines.append('{%s,%s,%s,%s,%d,%du,%du,%du},' % (string(row["id"]),string(row["name"]),string(row["manufacturer"]),string(row["family"]),row["model_year"],mask(cap["modules"],knowledge["modules"]),mask(cap["pids"],app["pids"]),mask(cap["configuration"],knowledge["configuration_definitions"])))
    revision=hashlib.sha256(json.dumps([knowledge,app],sort_keys=True).encode()).hexdigest()
    lines += ['};', 'const ss_catalog ss_definitions = {profiles,sizeof(profiles)/sizeof(profiles[0]), modules,sizeof(modules)/sizeof(modules[0]),pids,sizeof(pids)/sizeof(pids[0]),config,sizeof(config)/sizeof(config[0]),dtcs,sizeof(dtcs)/sizeof(dtcs[0]),"%s"};' % revision]
    output=Path(output); output.parent.mkdir(parents=True,exist_ok=True); output.write_text('\n'.join(lines)+'\n')
    return output


if __name__ == "__main__":
    parser=argparse.ArgumentParser(description=__doc__); parser.add_argument("output",type=Path)
    print(generate(parser.parse_args().output))
