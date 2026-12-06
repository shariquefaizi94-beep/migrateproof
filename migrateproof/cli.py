"""Command line: migrateproof diff | probes | demo | mcp."""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from jarproof.claims import ClaimError
from jarproof.javatools import JavaNotFound

from . import __version__
from .compare import REMOVED, api_changes, compare
from .probes import ProbeError, auto_probes, load, merge
from .report import ICONS, headline, write_all

EXAMPLES = Path(__file__).resolve().parent / "examples"


def run_diff(old: str, new: str, probe_files: list[str], auto: bool, out: str, timeout: float, jobs: int,
             max_inputs: int, quiet: bool = False):
    probes, skipped = ([], [])
    if auto:
        probes, skipped = auto_probes(old, max_inputs=max_inputs)
    for f in probe_files:
        probes += load(f)
    if not probes:
        raise ProbeError("nothing to compare: drop --no-auto or pass --probes with a probes or JarProof claims file")
    report = compare(old, new, merge(probes), out, timeout=timeout, jobs=jobs)
    added, renames = api_changes(old, new)
    report.added_methods = added
    report.skipped_methods = skipped
    for r in report.results:
        if r.verdict == REMOVED and r.method in renames:
            r.reason += f" It looks renamed to {renames[r.method].split('#', 1)[1]}."
    paths = write_all(report, out)
    if not quiet:
        width = max((len(r.id) for r in report.results), default=10)
        for r in report.results:
            print(f"{ICONS[r.verdict]} {r.verdict:<9}  {r.id:<{width}}  {r.reason}")
        if skipped:
            print(f"\n{len(skipped)} method(s) skipped (unsupported parameter types); see report.json")
        print(f"\n{headline(report)}")
        print(f"Report: {paths['html']}  (also report.md and report.json)")
    return report


def cmd_diff(args) -> int:
    report = run_diff(args.old_jar, args.new_jar, args.probes, not args.no_auto, args.out, args.timeout, args.jobs, args.max_inputs)
    return 1 if args.strict and not report.passed else 0


def cmd_probes(args) -> int:
    probes, skipped = auto_probes(args.jar, max_inputs=args.max_inputs)
    doc = {
        "schema": "migrateproof/probes@1",
        "probes": [{"id": p.id, "method": p.method, "inputs": p.inputs} for p in probes],
    }
    text = json.dumps(doc, indent=2)
    if args.output:
        Path(args.output).write_text(text + "\n")
        print(f"Wrote {len(probes)} probes ({sum(len(p.inputs) for p in probes)} inputs) to {args.output}")
    else:
        print(text)
    for note in skipped:
        print(f"skipped: {note}", file=sys.stderr)
    return 0


def cmd_demo(args) -> int:
    print("Comparing legacy-bank-v1.jar (Java 8) with legacy-bank-v2.jar (the same library after an AI-assisted upgrade to modern Java 17+)")
    print("Probes: generated automatically, plus the JarProof claims written for v1\n")
    run_diff(str(EXAMPLES / "legacy-bank-v1.jar"), str(EXAMPLES / "legacy-bank-v2.jar"),
             [str(EXAMPLES / "legacy-bank.claims.json")], True, args.out, args.timeout, args.jobs, args.max_inputs)
    return 0


def cmd_mcp(_args) -> int:
    from .mcp_server import main as serve

    serve()
    return 0


def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(
        prog="migrateproof",
        description="Prove an AI-assisted Java upgrade didn't change behaviour: run the same inputs against the old and new JAR.",
    )
    p.add_argument("--version", action="version", version=f"migrateproof {__version__}")
    sub = p.add_subparsers(dest="command", required=True)

    def common(s):
        s.add_argument("--out", default="migrateproof-report", help="report folder (default: migrateproof-report)")
        s.add_argument("--timeout", type=float, default=60, help="seconds per method and JAR (default: 60)")
        s.add_argument("--jobs", type=int, default=3, help="methods compared in parallel (default: 3)")
        s.add_argument("--max-inputs", type=int, default=60, help="generated inputs per method (default: 60)")

    s = sub.add_parser("diff", help="compare the behaviour of two JARs")
    s.add_argument("old_jar", help="the JAR before the upgrade (the reference)")
    s.add_argument("new_jar", help="the JAR after the upgrade")
    s.add_argument("--probes", action="append", default=[], metavar="FILE",
                   help="extra inputs: a migrateproof/probes@1 or jarproof/claims@1 file (repeatable)")
    s.add_argument("--no-auto", action="store_true", help="do not generate inputs automatically")
    s.add_argument("--strict", action="store_true", help="exit 1 on any changed, removed or unchecked method (for CI)")
    common(s)
    s.set_defaults(func=cmd_diff)

    s = sub.add_parser("probes", help="print or save the automatically generated probes for a JAR, to review or edit")
    s.add_argument("jar")
    s.add_argument("-o", "--output", help="write to this file instead of printing")
    s.add_argument("--max-inputs", type=int, default=60)
    s.set_defaults(func=cmd_probes)

    s = sub.add_parser("demo", help="run the bundled legacy-bank upgrade example")
    common(s)
    s.set_defaults(func=cmd_demo)

    s = sub.add_parser("mcp", help="run the MCP server over stdio (needs: pip install 'migrateproof[mcp]')")
    s.set_defaults(func=cmd_mcp)
    return p


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    try:
        return args.func(args)
    except (ProbeError, ClaimError, JavaNotFound, FileNotFoundError, LookupError) as exc:
        print(f"migrateproof: {exc}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main())
