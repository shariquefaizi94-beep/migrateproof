# Changelog

All notable changes are documented here. The format follows
[Keep a Changelog](https://keepachangelog.com/en/1.1.0/) and versions follow
[Semantic Versioning](https://semver.org/).

## [Unreleased]

## [0.1.0] - 2026-12-06

### Added

- Differential comparison of two JARs: the same inputs run against the old JAR (the
  reference) and the new JAR in separate JVMs, using JarProof's generated test programs.
- Automatic inputs from boundary values, enum constants and the numbers and strings found in
  the old JAR's bytecode.
- `migrateproof/probes@1` files and reuse of `jarproof/claims@1` files as extra inputs;
  `intended_change` to declare expected differences.
- Verdicts per method: PRESERVED, CHANGED, INTENDED, REMOVED, ERROR and SKIPPED, with
  old-versus-new evidence, return-type changes, added methods and rename hints.
- JSON, Markdown and HTML reports; CLI (`diff`, `probes`, `demo`, `mcp`) with `--strict` for CI.
- MCP server with `migrateproof_diff` and `migrateproof_probes`.
- Demo: a Java 8 banking library and its AI-assisted upgrade to modern Java (17+) with four regressions.

[Unreleased]: https://github.com/shariquefaizi94-beep/migrateproof/compare/v0.1.0...HEAD
[0.1.0]: https://github.com/shariquefaizi94-beep/migrateproof/releases/tag/v0.1.0
