<div align="center">

# 🔁 MigrateProof

### Your AI upgraded the Java code. Did the behaviour survive?

**MigrateProof proves it.** It runs the same inputs against the **old JAR** and the **new JAR** and reports every method whose behaviour changed, with evidence. No expected values to write: the old JAR is the reference.

[![CI](https://github.com/shariquefaizi94-beep/migrateproof/actions/workflows/ci.yml/badge.svg)](https://github.com/shariquefaizi94-beep/migrateproof/actions/workflows/ci.yml)
[![Stars](https://img.shields.io/github/stars/shariquefaizi94-beep/migrateproof?style=social)](https://github.com/shariquefaizi94-beep/migrateproof/stargazers)
[![Release](https://img.shields.io/github/v/release/shariquefaizi94-beep/migrateproof?logo=github)](https://github.com/shariquefaizi94-beep/migrateproof/releases/latest)
![Python](https://img.shields.io/badge/Python-3.10%2B-3776AB?logo=python&logoColor=white)
![Java](https://img.shields.io/badge/Java-17%2B-ED8B00?logo=openjdk&logoColor=white)
![MCP](https://img.shields.io/badge/MCP-server-334155)
![License](https://img.shields.io/badge/License-MIT-059669)
[![PRs welcome](https://img.shields.io/badge/PRs-welcome-159579)](CONTRIBUTING.md)

[Try it in 60 seconds](#try-it-in-60-seconds) · [How it works](#how-it-works) · [Use with your AI agent](#use-with-your-ai-agent) · [Use it in CI](#use-it-in-ci) · [Contribute](CONTRIBUTING.md)

<br>

<img src="assets/report.png" alt="MigrateProof report comparing legacy-bank-v1.jar with legacy-bank-v2.jar: behaviour not preserved, 3 methods changed, 1 removed, 4 identical, 260 inputs compared. A removed method canWithdraw is flagged as renamed to isWithdrawalAllowed; isValid now rejects spaced IBANs the old version accepted; BusinessDays.between now counts the end date" width="100%">

<sub>The bundled demo: a Java 8 banking library and its AI-assisted upgrade to modern Java (17+). The new code compiles, looks cleaner and passes a quick review, and still changes behaviour in four places.</sub>

</div>

<br>

> [!TIP]
> Upgrading Java or Spring Boot with an AI agent? **[Give MigrateProof a ⭐](https://github.com/shariquefaizi94-beep/migrateproof/stargazers)** so other teams find it before their next migration.

## Why MigrateProof?

Teams everywhere are moving Java 8 and 11 code to Java 21, and Spring Boot 2 to 3 and 4, and AI agents now do much of the rewriting. The new code compiles, the existing tests pass, and the diff looks like a clean modernisation: records, switch expressions, streams, `java.time`.

But legacy systems rarely have tests for the behaviour that matters: the rounding mode on interest, whether an end date is inclusive, how input is normalised. Those are exactly the details a well-meaning rewrite changes. In the demo, the AI's upgrade:

| The upgrade… | Looked like | MigrateProof found |
|---|---|---|
| "Clarified" interest arithmetic | a tidy refactor | ❌ rounding switched from banker's to half-up: `monthlyInterest(12.00, 12.5)` was `0.12`, now `0.13` |
| Replaced a date loop with `datesUntil` | idiomatic modern Java | ❌ the end date is now counted: 7 Dec → 14 Dec was `5` working days, now `6` |
| Used `strip()` to clean account numbers | modern string API | ❌ spaced IBANs such as `"GB82 WEST 1234 5698 7654 32"` were valid, now rejected |
| Renamed `canWithdraw` for clarity | better naming | 🚫 a removed public method; every caller breaks (rename detected) |
| Rewrote fees, retries, status rules | modern syntax | ✅ identical on every input, which is just as valuable to know |

## Key features

- 🔁 **Differential testing, no oracle needed.** The old JAR defines correct behaviour; MigrateProof only asks whether the new one agrees.
- 🎯 **Inputs generated from the bytecode.** Boundary values around every constant in the code (364/365/366, 99,999/100,000/100,001…), enum constants, decimals that expose rounding, edge-case strings and dates.
- 🧾 **Reuse your [JarProof](https://github.com/shariquefaizi94-beep/jarproof) claims** (or a simple probes file) for domain inputs no generator could guess, such as a valid spaced IBAN.
- 🚫 **API breaks too:** removed methods, new methods and likely renames.
- 🟡 **Intended changes** are declared with a reason, reported, and don't fail the build.
- 🤖 **Agent-native:** an MCP server lets Claude Code, Cursor and others check their own upgrades before asking you to review.
- 🚦 **CI gate:** `--strict` fails the pipeline on any unintended difference.

## Try it in 60 seconds

No Python or Java on your machine? The container has both:

```bash
docker run --rm ghcr.io/shariquefaizi94-beep/migrateproof demo
```

Needs Python 3.10+ and a JDK 17+ (`java` on your PATH).

```bash
pip install "git+https://github.com/shariquefaizi94-beep/migrateproof.git"
migrateproof demo
```

```text
❌ CHANGED    AccountNumberValidator.isValid(String)          2 of 19 inputs behave differently. Args ["GB82 WEST 1234 5698 7654 32"]: old true, new false.
✅ PRESERVED  StatusRules.classify(int,boolean)               All 61 inputs behaved identically in both JARs.
🚫 REMOVED    StatusRules.canWithdraw(AccountStatus)          ... every caller of this method will break. It looks renamed to isWithdrawalAllowed(...).
✅ PRESERVED  FeeCalculator.monthlyFee(long)                  All 44 inputs behaved identically in both JARs.
❌ CHANGED    InterestCalculator.monthlyInterest(...)         6 of 62 inputs behave differently. Args ["0.005", "1200"]: old 0.00, new 0.01.
❌ CHANGED    BusinessDays.between(LocalDate,LocalDate)       12 of 25 inputs behave differently. Args ["2026-12-05", "2026-12-07"]: old 0, new 1.
✅ PRESERVED  RetryPolicy.delayMillis(int)                    All 44 inputs behaved identically in both JARs.
...
Behaviour NOT preserved: 3 changed, 1 removed, 4 identical (260 inputs compared).
```

On your own code:

```bash
migrateproof diff app-before.jar app-after.jar                       # inputs generated automatically
migrateproof diff app-before.jar app-after.jar --probes claims.json  # plus your domain inputs
```

## How it works

<p align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="assets/diagrams/architecture-dark.svg">
    <img src="assets/diagrams/architecture-light.svg" alt="MigrateProof architecture: the old JAR is upgraded by an AI agent, OpenRewrite or a person into the new JAR; the input generator reads the old JAR's bytecode and, with optional probe and claims files, builds a probe plan with one probe per method; twin JVM runs execute each probe against the old JAR as the reference and the new JAR as the candidate; an API surface diff finds removed and added methods; the evidence report shows preserved, changed and removed methods" width="760">
  </picture>
</p>

1. **Plan.** MigrateProof lists every testable method in the old JAR and generates inputs from boundary values, enum constants and the numbers and strings found in its bytecode. Probe and JarProof claims files add domain inputs.
2. **Run twice.** For each method it generates one small Java program (via JarProof) and runs it against both JARs in separate JVMs, through reflection, with timeouts.
3. **Compare.** Return values, return types and exception classes must match. A reworded exception message alone is not a behaviour change.
4. **Report.** JSON, Markdown and a self-contained HTML page with every difference as evidence, plus the API changes.

<sub>Diagram made with [Archify](https://github.com/tt-a1i/archify); every component is traced to the source lines that implement it in [`assets/diagrams/architecture.archify.json`](assets/diagrams/architecture.archify.json).</sub>

### What happens in one diff

<p align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="assets/diagrams/diff-workflow-dark.svg">
    <img src="assets/diagrams/diff-workflow-light.svg" alt="Workflow of one diff: probes are generated from the old JAR's bytecode and merged with any probes file, one test file runs on the old JAR and on the new JAR, and the results are compared. A method missing from the new JAR ends in REMOVED, a different result in CHANGED, identical results in PRESERVED." width="760">
  </picture>
</p>

The same generated test runs on both JARs, so the old JAR's answer is the expected value. A method that disappeared is REMOVED, with a rename hint when a look-alike was added.

<sub>Made with [Archify](https://github.com/tt-a1i/archify); each step links to the code that implements it in [`assets/diagrams/diff-workflow.archify.json`](assets/diagrams/diff-workflow.archify.json).</sub>

## Declare intended changes

Sometimes the upgrade is *meant* to change behaviour, such as a bug fix or a new regulation. Say so, with a reason, in a probes file:

```json
{
  "schema": "migrateproof/probes@1",
  "probes": [
    {
      "method": "com.legacybank.billing.InterestCalculator#monthlyInterest(java.math.BigDecimal,java.math.BigDecimal)",
      "inputs": [["12.00", "12.5"]],
      "intended_change": "Regulator now requires half-up rounding (ticket FIN-482)"
    }
  ]
}
```

Differences on that method are reported as 🟡 INTENDED with your reason, and don't fail `--strict`. Run `migrateproof probes old.jar -o probes.json` to start from the generated inputs and edit them.

## Use with your AI agent

```bash
pip install "migrateproof[mcp] @ git+https://github.com/shariquefaizi94-beep/migrateproof.git"
claude mcp add migrateproof -- migrateproof mcp
```

For Cursor and other MCP clients: `{ "mcpServers": { "migrateproof": { "command": "migrateproof", "args": ["mcp"] } } }`

Then ask: *"Upgrade this module to Java 21. Build the JAR, then use MigrateProof to compare it with `build/libs/app-old.jar` and fix every CHANGED or REMOVED method before you show me the diff."*

| MCP tool | What it does |
|---|---|
| `migrateproof_diff` | Compares two JARs; returns every difference and the report path |
| `migrateproof_probes` | Shows the methods and generated inputs for a JAR |

## Use it in CI

Keep the JAR from your last release and compare every upgrade branch against it:

```yaml
- run: pip install "git+https://github.com/shariquefaizi94-beep/migrateproof.git"
- run: migrateproof diff release/app-1.8.jar build/libs/app.jar --probes migrateproof.json --strict
```

## Safety and responsible use

> [!WARNING]
> **MigrateProof executes the code in both JARs.** Only compare JARs you trust, or run it in an isolated container or VM. Methods with side effects (files, network, databases) will perform them once per input, per JAR.

Use it on software you own or are authorised to analyse. See [SECURITY.md](SECURITY.md).

## Limitations

- Behaviour is compared on the inputs tried. "Preserved" means identical for those inputs, not proven for all inputs. Add domain inputs for the cases that matter most.
- Arguments must be constructible from JSON: primitives, strings, BigDecimal, java.time, enums and arrays. Methods that need complex objects, a database or a network are skipped and listed in `report.json`.
- Instance methods need a no-argument constructor, or one given in a probes file.
- Each method runs in a fresh JVM, so state shared across methods is not compared.
- Run MigrateProof with a JDK at least as new as both JARs (for a Java 21 build, use JDK 21). It tells you if one is too old.

## Roadmap

- **Object arguments** built from JSON and from constructors found in the JAR.
- **Spring Boot slice mode:** compare REST endpoints of two application builds.
- **Property inputs:** random but reproducible inputs per type, with shrinking of failing cases.
- **GitHub Action** with a pull-request comment summarising differences.

## Part of a verification-first toolkit

| | |
|---|---|
| 🔍 [**JarProof**](https://github.com/shariquefaizi94-beep/jarproof) | Prove what legacy Java code actually does |
| 🔁 **MigrateProof** | Prove an upgrade kept that behaviour |
| 🛡️ [**TraceProof**](https://github.com/shariquefaizi94-beep/traceproof) | Verify what an AI agent actually did |
| 🔬 [**AgentDelta**](https://github.com/shariquefaizi94-beep/AgentDelta) | Find which change broke an agent |
| 🩺 [**RecoveryTwin AI**](https://github.com/shariquefaizi94-beep/RecoveryTwin-AI) | Prove an incident fix is safe before production |
| 📘 [**Production AI Engineering Playbook**](https://github.com/shariquefaizi94-beep/production-ai-engineering-playbook) | Free guide to building reliable AI agents |

## Contributing

Contributions are very welcome, especially object arguments, more realistic demo migrations and the Spring Boot slice mode. See [CONTRIBUTING.md](CONTRIBUTING.md).

## Maintainer

**Sharique Faizi** · Backend and applied AI engineer · [GitHub](https://github.com/shariquefaizi94-beep) · [LinkedIn](https://www.linkedin.com/in/sharique-faizi)

MIT licensed. *An AI can do the upgrade. The old JAR decides whether behaviour survived.*
