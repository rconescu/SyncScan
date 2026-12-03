#!/usr/bin/env python3
"""SyncScan host CLI. Standard library only. See --help."""
import argparse
from pathlib import Path
import sys
from syncscan import discovery, package


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    p = commands.add_parser("package", help="Build FMods metadata USB ZIP")
    p.add_argument("--output", type=Path, default=package.ROOT / "dist")
    p = commands.add_parser("ingest", help="Validate and analyze a returned run directory")
    p.add_argument("run", type=Path)
    p.add_argument("--output", type=Path, default=package.ROOT / "var/discovery/analysis.json")
    p = commands.add_parser("watch", help="Foreground automatic USB import")
    p.add_argument("--volumes", type=Path, default=Path("/Volumes"))
    p.add_argument("--output", type=Path, default=package.ROOT / "var/discovery/imports")
    p.add_argument("--once", action="store_true")
    p = commands.add_parser("simulator", help="Run the localhost application simulator")
    p.add_argument("--port", type=int, default=8765)
    p.add_argument("--open", action="store_true", help="Open the browser after binding the server")
    p = commands.add_parser("emulation", help="Inventory available QEMU/toolchain; never boots downloaded firmware")
    p.add_argument("--output", type=Path, default=package.ROOT / "var/emulation.json")
    p = commands.add_parser("asbuilt-import", help="Read-only offline Motorcraft XML subset import")
    p.add_argument("file", type=Path)
    p.add_argument("--vin", required=True)
    p.add_argument("--output", type=Path, required=True)
    p = commands.add_parser("asbuilt-compare", help="Compare two offline XML files; cannot restore configuration")
    p.add_argument("factory", type=Path)
    p.add_argument("current", type=Path)
    p.add_argument("--vin", required=True)
    p.add_argument("--output", type=Path, required=True)
    p = commands.add_parser("replay-capture", help="Offline sanitized mode-01 receive payload replay")
    p.add_argument("file", type=Path)
    p.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    try:
        if args.command == "package":
            print(package.build(args.output))
        elif args.command == "ingest":
            report = discovery.ingest(args.run, args.output)
            print(f"Validated {len(report['source_sha256'])} files -> {args.output}")
        elif args.command == "watch":
            discovery.watch(args.volumes, args.output, args.once)
        elif args.command == "simulator":
            from syncscan.server import serve
            serve(args.port, args.open)
        elif args.command == "emulation":
            from syncscan.emulation import inspect
            inspect(args.output)
        elif args.command == "asbuilt-import":
            from syncscan.asbuilt import import_file
            import_file(args.file, args.vin, args.output)
            print(args.output)
        elif args.command == "asbuilt-compare":
            from syncscan.asbuilt import compare
            compare(args.factory, args.current, args.vin, args.output)
            print(args.output)
        elif args.command == "replay-capture":
            from syncscan.capture import replay_file
            replay_file(args.file, args.output)
            print(args.output)
        return 0
    except (OSError, ValueError, KeyError, TypeError) as exc:
        print(f"SyncScan: {exc}", file=sys.stderr)
        return 2
    except KeyboardInterrupt:
        return 130


if __name__ == "__main__":
    raise SystemExit(main())
