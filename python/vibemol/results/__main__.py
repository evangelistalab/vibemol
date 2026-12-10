"""Command-line entry point for the VibeMol results validation kit."""

import argparse
import json
from pathlib import Path

from . import BROWSER_CAPABILITIES, BROWSER_CORE_CAPABILITIES, KIT_CAPABILITIES, check
from ._report import Report


def _invalid_constant(value):
    raise ValueError(f"{value} is not valid JSON.")


def _read(path, mode, capabilities):
    try:
        document = json.loads(path.read_text(encoding="utf-8"), parse_constant=_invalid_constant)
    except (OSError, ValueError) as error:
        report = Report(None, mode, capabilities)
        report.emit("invalid-json", (), str(error))
        return report.result()
    return check(document, mode=mode, capabilities=capabilities)


def main(argv=None):
    parser = argparse.ArgumentParser(prog="python -m vibemol.results")
    subparsers = parser.add_subparsers(dest="command", required=True)
    command = subparsers.add_parser("check", help="validate a results document")
    command.add_argument("file", type=Path)
    command.add_argument("--strict", action="store_true", help="fail on actionable warnings")
    command.add_argument("--json", action="store_true", help="print the complete report as JSON")
    command.add_argument("--interactive", action="store_true", help="print the interactive report")
    profiles = {"kit": KIT_CAPABILITIES, "browser-core": BROWSER_CORE_CAPABILITIES, "browser": BROWSER_CAPABILITIES}
    command.add_argument("--profile", choices=tuple(profiles), default="kit")
    args = parser.parse_args(argv)
    mode = "interactive" if args.interactive else "strict"
    caps = profiles[args.profile]
    result = _read(args.file, mode, caps)
    if args.json:
        print(json.dumps(result, indent=2))
    else:
        print("Conforms." if result["conforms"] else "Does not conform.")
        for item in result["diagnostics"]:
            print(f"{item['severity']} {item['code']} {item['path']}: {item['message']}")
        if args.interactive:
            for label in ("rejected", "skipped"):
                for item in result[label]:
                    print(f"{label} {item['path']} ({item['code']})")
    actionable = any(
        item["severity"] == "warning" and item["code"] not in ("gradient-not-invariant", "probe-coverage")
        for item in result["diagnostics"]
    )
    return int(not result["conforms"] or (args.strict and actionable))


if __name__ == "__main__":
    raise SystemExit(main())
