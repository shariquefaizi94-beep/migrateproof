"""MCP server so coding agents can check their own Java upgrades.

Tools:
  migrateproof_diff    compare two JARs and return every behaviour difference
  migrateproof_probes  show the inputs MigrateProof would generate for a JAR

Typical agent loop: upgrade the code, build the new JAR, call migrateproof_diff against the
old JAR, and fix every CHANGED or REMOVED method (or mark the change intended) before
asking a human to review.
"""
from __future__ import annotations

import json
import tempfile
from pathlib import Path

from .cli import run_diff
from .probes import auto_probes

try:  # MCP Python SDK 2.x
    from mcp.server.mcpserver import MCPServer as _Server
except ImportError:
    try:  # MCP Python SDK 1.x
        from mcp.server.fastmcp import FastMCP as _Server
    except ImportError as exc:  # pragma: no cover
        raise SystemExit("The MCP server needs the 'mcp' package: pip install 'migrateproof[mcp]'") from exc

server = _Server(
    "migrateproof",
    instructions=(
        "MigrateProof checks whether an upgraded Java JAR behaves like the original by running both "
        "with the same inputs. The old JAR is the reference. Treat CHANGED and REMOVED results as "
        "regressions unless the user confirms the change is intended."
    ),
)


def _jar(path: str) -> str:
    p = Path(path).expanduser().resolve()
    if not p.is_file() or p.suffix.lower() not in (".jar", ".war", ".ear", ".zip"):
        raise ValueError(f"not a JAR file: {path}")
    return str(p)


@server.tool()
def migrateproof_diff(old_jar: str, new_jar: str, probes_file: str = "", report_dir: str = "") -> str:
    """Compare the behaviour of old_jar (reference) and new_jar.

    Inputs are generated automatically; probes_file can add a migrateproof/probes@1 or
    jarproof/claims@1 file. Returns a JSON summary with every difference and the path of
    report.html.
    """
    out = report_dir or tempfile.mkdtemp(prefix="migrateproof-")
    files = [str(Path(probes_file).expanduser())] if probes_file else []
    report = run_diff(_jar(old_jar), _jar(new_jar), files, True, out, 60, 3, 60, quiet=True)
    summary = report.to_dict()
    summary["report_html"] = str(Path(out) / "report.html")
    return json.dumps(summary, indent=2)


@server.tool()
def migrateproof_probes(jar: str) -> str:
    """List the methods and generated inputs MigrateProof would use for this JAR."""
    probes, skipped = auto_probes(_jar(jar))
    return json.dumps({
        "probes": [{"id": p.id, "method": p.method, "inputs": len(p.inputs), "sample": p.inputs[:5]} for p in probes],
        "skipped": skipped,
    }, indent=2)


def main() -> None:
    server.run()


if __name__ == "__main__":
    main()
