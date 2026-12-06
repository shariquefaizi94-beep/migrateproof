# Contributing to MigrateProof

Thanks for your interest! MigrateProof is a small Python package on top of
[JarProof](https://github.com/shariquefaizi94-beep/jarproof); a JDK is the only other requirement.

## Set up

```bash
git clone https://github.com/shariquefaizi94-beep/migrateproof.git
cd migrateproof
python -m venv .venv && source .venv/bin/activate   # Windows: .venv\Scripts\activate
pip install -e '.[mcp]'
python -m unittest discover -s tests -v              # needs a JDK 17+ on PATH
migrateproof demo
```

## Where things live

| Path | What it does |
|---|---|
| `migrateproof/probes.py` | Probe formats, automatic input generation from bytecode, merging |
| `migrateproof/compare.py` | Runs probes on both JARs, compares behaviour, API surface diff |
| `migrateproof/report.py` | JSON, Markdown and HTML reports |
| `migrateproof/cli.py`, `mcp_server.py` | Command line and MCP server |
| `demo/v1-src`, `demo/v2-src` | Sources of the two demo JARs (rebuild with `demo/build.sh`) |

## Good first contributions

- **More input types** in `probes._values_for` (lists, `Optional`, `UUID`, simple records).
- **A new demo migration**: a realistic pair of libraries with a subtle regression and a
  test that MigrateProof finds it.
- **Smarter inputs**: harvest more constants from bytecode, or add property-style inputs.
- **Docs and bug reports.**

## Ground rules

- The old JAR is the reference; MigrateProof never decides what is "correct" on its own.
- Every behaviour change needs a test; `python -m unittest discover -s tests` must pass.
- Keep reports honest: say what was compared, and list what was skipped.

## Pull requests

Fork, branch, add the change with tests, and open a pull request describing the problem, the
change and how you tested it. For larger changes, open an
[issue](https://github.com/shariquefaizi94-beep/migrateproof/issues) first.
