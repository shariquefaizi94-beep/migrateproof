"""Write the comparison as JSON, Markdown and a self-contained HTML page."""
from __future__ import annotations

import html
import json
from pathlib import Path

from .compare import CHANGED, ERROR, INTENDED, PRESERVED, REMOVED, SKIPPED, Report

ICONS = {PRESERVED: "✅", CHANGED: "❌", INTENDED: "🟡", REMOVED: "🚫", ERROR: "⚠️", SKIPPED: "➖"}
ORDER = {REMOVED: 0, CHANGED: 1, ERROR: 2, INTENDED: 3, PRESERVED: 4, SKIPPED: 5}


def headline(report: Report) -> str:
    c = report.counts
    if report.passed:
        extra = f" ({c[INTENDED]} intended change{'s' if c[INTENDED] != 1 else ''})" if c[INTENDED] else ""
        return f"Behaviour preserved: {c[PRESERVED]} methods identical ({report.inputs} inputs compared){extra}."
    parts = []
    if c[CHANGED]:
        parts.append(f"{c[CHANGED]} changed")
    if c[REMOVED]:
        parts.append(f"{c[REMOVED]} removed")
    if c[ERROR]:
        parts.append(f"{c[ERROR]} could not be checked")
    return (f"Behaviour NOT preserved: {', '.join(parts)}, {c[PRESERVED]} identical "
            f"({report.inputs} inputs compared).")


def _short(method: str) -> str:
    cls, _, rest = method.partition("#")
    return cls.rsplit(".", 1)[-1] + "#" + rest


def to_json(report: Report) -> str:
    return json.dumps(report.to_dict(), indent=2) + "\n"


def to_markdown(report: Report) -> str:
    lines = [
        f"# MigrateProof: `{report.old_jar}` → `{report.new_jar}`",
        "",
        f"**{headline(report)}**  ",
        f"Both JARs were run on {report.java} with the same inputs; the old JAR is the reference.",
        "",
        "| | Method | Result |",
        "|---|---|---|",
    ]
    for r in sorted(report.results, key=lambda r: (ORDER[r.verdict], r.id)):
        lines.append(f"| {ICONS[r.verdict]} {r.verdict} | `{_short(r.method)}` | {r.reason} |")
    if report.added_methods:
        lines += ["", "New in the upgraded JAR: " + ", ".join(f"`{_short(m)}`" for m in report.added_methods)]
    lines.append("")
    return "\n".join(lines)


_CSS = """
:root{--bg:#0b1220;--panel:#111a2e;--line:#22304d;--text:#e6edf7;--muted:#93a4c3;--ok:#3fd69a;--bad:#ff6b7d;--warn:#ffc561;--int:#f2d16b;--rem:#c39bff}
*{box-sizing:border-box}body{margin:0;font:15px/1.55 system-ui,-apple-system,Segoe UI,Roboto,sans-serif;background:var(--bg);color:var(--text)}
main{max-width:1100px;margin:auto;padding:2.2rem 1.2rem 3rem}h1{margin:0 0 .3rem;font-size:1.9rem;letter-spacing:-.02em}
.sub{color:var(--muted);margin:0 0 1.2rem}code{font:13px ui-monospace,SFMono-Regular,Menlo,monospace;background:#0a1222;padding:.1rem .35rem;border-radius:5px}
.verdict{font-size:1.15rem;font-weight:650;padding:.9rem 1.1rem;border-radius:12px;margin-bottom:1.4rem;border:1px solid var(--line)}
.verdict.pass{background:#0f2a22;color:var(--ok)}.verdict.fail{background:#2c1219;color:var(--bad)}
.tiles{display:grid;grid-template-columns:repeat(5,1fr);gap:.7rem;margin-bottom:1.6rem}.tile{background:var(--panel);border:1px solid var(--line);border-radius:12px;padding:.9rem}
.tile b{display:block;font-size:1.8rem;line-height:1.1}.tile span{color:var(--muted);font-size:.82rem}
.t-PRESERVED b{color:var(--ok)}.t-CHANGED b{color:var(--bad)}.t-REMOVED b{color:var(--rem)}.t-INTENDED b{color:var(--int)}.t-inputs b{color:var(--text)}
.card{background:var(--panel);border:1px solid var(--line);border-left:4px solid var(--line);border-radius:12px;padding:1rem 1.1rem;margin:.8rem 0}
.card.PRESERVED{border-left-color:var(--ok)}.card.CHANGED{border-left-color:var(--bad)}.card.REMOVED{border-left-color:var(--rem)}.card.INTENDED{border-left-color:var(--int)}.card.ERROR{border-left-color:var(--warn)}
.head{display:flex;justify-content:space-between;gap:1rem;flex-wrap:wrap;align-items:baseline}.badge{font-weight:700;font-size:.78rem;letter-spacing:.06em}
.badge.PRESERVED{color:var(--ok)}.badge.CHANGED{color:var(--bad)}.badge.REMOVED{color:var(--rem)}.badge.INTENDED{color:var(--int)}.badge.ERROR{color:var(--warn)}
.reason{color:var(--muted);margin:.35rem 0 .5rem}.src{color:var(--muted);font-size:.8rem}table{width:100%;border-collapse:collapse;font-size:.88rem}
td,th{text-align:left;padding:.35rem .5rem;border-top:1px solid var(--line);vertical-align:top}th{color:var(--muted);font-weight:600}
td.old{color:var(--ok)}td.new{color:var(--bad)}.added{color:var(--muted);margin-top:1.4rem}footer{color:var(--muted);font-size:.85rem;margin-top:2rem}
@media(max-width:760px){.tiles{grid-template-columns:repeat(2,1fr)}}
"""


def to_html(report: Report) -> str:
    esc = html.escape
    c = report.counts
    tiles = "".join(
        f'<div class="tile t-{k}"><b>{v}</b><span>{label}</span></div>'
        for k, v, label in (
            (PRESERVED, c[PRESERVED], "methods identical"),
            (CHANGED, c[CHANGED], "behaviour changed"),
            (REMOVED, c[REMOVED], "methods removed"),
            (INTENDED, c[INTENDED], "intended changes"),
            ("inputs", report.inputs, "inputs compared"),
        )
    )
    cards = []
    for r in sorted(report.results, key=lambda r: (ORDER[r.verdict], r.id)):
        rows = "".join(
            f"<tr><td><code>{esc(json.dumps(d.args))}</code></td><td class='old'>{esc(d.old)}</td>"
            f"<td class='new'>{esc(d.new)}{(' — ' + esc(d.note)) if d.note else ''}</td></tr>"
            for d in r.differences[:25]
        )
        more = f"<p class='src'>…and {len(r.differences) - 25} more differences in report.json</p>" if len(r.differences) > 25 else ""
        table = f"<table><tr><th>Args</th><th>Old JAR (reference)</th><th>New JAR</th></tr>{rows}</table>{more}" if rows else ""
        statement = f"<p>“{esc(r.statement)}”</p>" if r.statement else ""
        cards.append(
            f'<section class="card {r.verdict}"><div class="head"><code>{esc(r.method)}</code>'
            f'<span class="badge {r.verdict}">{ICONS[r.verdict]} {r.verdict}</span></div>{statement}'
            f'<p class="reason">{esc(r.reason)}</p>{table}<div class="src">inputs: {r.inputs} · from {esc(r.source)}</div></section>'
        )
    added = ""
    if report.added_methods:
        added = "<p class='added'>New in the upgraded JAR: " + ", ".join(f"<code>{esc(_short(m))}</code>" for m in report.added_methods) + "</p>"
    return f"""<!DOCTYPE html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>MigrateProof: {esc(report.old_jar)} → {esc(report.new_jar)}</title><style>{_CSS}</style></head>
<body><main>
<h1>MigrateProof report</h1>
<p class="sub"><code>{esc(report.old_jar)}</code> → <code>{esc(report.new_jar)}</code> · both run on {esc(report.java)}; the old JAR is the reference</p>
<div class="verdict {'pass' if report.passed else 'fail'}">{ICONS[PRESERVED] if report.passed else ICONS[CHANGED]} {esc(headline(report))}</div>
<div class="tiles">{tiles}</div>
{''.join(cards)}{added}
<footer>Made with <a href="https://github.com/shariquefaizi94-beep/migrateproof" style="color:inherit">MigrateProof</a>: an AI can do the upgrade; the old JAR decides whether behaviour survived.</footer>
</main></body></html>
"""


def write_all(report: Report, out_dir: str | Path) -> dict[str, Path]:
    out = Path(out_dir)
    out.mkdir(parents=True, exist_ok=True)
    paths = {"json": out / "report.json", "markdown": out / "report.md", "html": out / "report.html"}
    paths["json"].write_text(to_json(report))
    paths["markdown"].write_text(to_markdown(report))
    paths["html"].write_text(to_html(report))
    return paths
