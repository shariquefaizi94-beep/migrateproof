"""Run every probe against the old and the new JAR and compare the observed behaviour."""
from __future__ import annotations

import json
import time
from concurrent.futures import ThreadPoolExecutor
from dataclasses import asdict, dataclass, field
from pathlib import Path
from typing import Any

from jarproof.claims import Claim, Constructor, Example
from jarproof.harness import UnsupportedValue, generate
from jarproof.javatools import clean_stderr, java_version, run, tool

from .probes import Probe

PRESERVED = "PRESERVED"   # every input behaved identically
CHANGED = "CHANGED"       # at least one input behaves differently
INTENDED = "INTENDED"     # changed, and the probe declares the change intended
REMOVED = "REMOVED"       # the method exists in the old JAR but not in the new one
ERROR = "ERROR"           # MigrateProof could not run the probe
SKIPPED = "SKIPPED"       # the method does not exist in the old JAR either


@dataclass
class Observation:
    kind: str            # "value", "throws", "missing", "error"
    type: str = ""
    value: str = ""

    def text(self) -> str:
        if self.kind == "value":
            return self.value
        if self.kind == "throws":
            return f"throws {self.type}" + (f": {self.value}" if self.value and self.value != "null" else "")
        if self.kind == "missing":
            return "method not found"
        return f"error: {self.value}"

    def same_as(self, other: "Observation") -> bool:
        if self.kind != other.kind:
            return False
        if self.kind == "throws":
            return self.type == other.type  # a reworded message is not a behaviour change
        return (self.type, self.value) == (other.type, other.value)


@dataclass
class Difference:
    args: list[Any]
    old: str
    new: str
    note: str = ""


@dataclass
class ProbeResult:
    id: str
    method: str
    statement: str
    source: str
    verdict: str
    reason: str
    inputs: int = 0
    differences: list[Difference] = field(default_factory=list)
    intended_change: str = ""
    seconds: float = 0.0


def _claim(probe: Probe) -> Claim:
    return Claim(
        id="probe",
        class_name=probe.class_name,
        method_name=probe.method_name,
        params=probe.params,
        statement=probe.statement or "differential probe",
        examples=[Example(args=list(a), returns=None) for a in probe.inputs],
        constructor=Constructor(probe.constructor_params, probe.constructor_args),
    )


def _observe(jar: Path, source: Path, count: int, timeout: float) -> list[Observation] | str:
    proc = run([tool("java"), "-Xmx256m", "-cp", str(jar), str(source)], timeout=timeout)
    if proc.timed_out:
        return f"timed out after {timeout:g} s"
    found: dict[int, Observation] = {}
    for raw in proc.stdout.splitlines():
        if not raw.startswith("{"):
            continue
        try:
            obj = json.loads(raw)
        except json.JSONDecodeError:
            continue
        if "invalid" in obj:
            return [Observation("missing", value=obj["invalid"])] * count
        if "i" not in obj:
            continue
        if obj.get("ok"):
            found[obj["i"]] = Observation("value", obj.get("type", ""), obj.get("value", ""))
        elif "throws" in obj:
            chain = obj["throws"]
            found[obj["i"]] = Observation("throws", chain[0] if chain else "exception", obj.get("message", ""))
        else:
            found[obj["i"]] = Observation("error", value=obj.get("harness_error", "unknown"))
    if not found:
        err = clean_stderr(proc.stderr)
        return err.splitlines()[-1] if err else f"exit code {proc.returncode}"
    return [found.get(i, Observation("error", value="no result")) for i in range(count)]


def compare_probe(old_jar: Path, new_jar: Path, probe: Probe, work: Path, timeout: float) -> ProbeResult:
    started = time.monotonic()
    result = ProbeResult(probe.id, probe.method, probe.statement, probe.source, ERROR, "", len(probe.inputs),
                         intended_change=probe.intended_change)
    try:
        source = generate(_claim(probe))
    except UnsupportedValue as exc:
        result.reason = f"Cannot build the probe: {exc}"
        return result
    safe = "".join(ch if ch.isalnum() or ch in "-_." else "_" for ch in probe.id)[:80]
    path = work / f"{safe}.java"
    path.write_text(source)

    with ThreadPoolExecutor(max_workers=2) as pool:
        old_f = pool.submit(_observe, old_jar, path, len(probe.inputs), timeout)
        new_f = pool.submit(_observe, new_jar, path, len(probe.inputs), timeout)
        old, new = old_f.result(), new_f.result()
    result.seconds = round(time.monotonic() - started, 2)

    if isinstance(old, str) or isinstance(new, str):
        result.reason = f"Could not run: {old if isinstance(old, str) else new}"
        return result
    if old and old[0].kind == "missing":
        result.verdict = SKIPPED
        result.reason = "Not in the old JAR either, so there is no baseline to compare."
        return result
    if new and new[0].kind == "missing":
        result.verdict = REMOVED
        result.reason = "Exists in the old JAR but not in the new one: every caller of this method will break."
        return result

    errors = 0
    for args, o, n in zip(probe.inputs, old, new):
        if o.kind == "error" or n.kind == "error":
            errors += 1
            continue
        if not o.same_as(n):
            note = ""
            if o.kind == n.kind == "value" and o.type != n.type:
                note = f"return type changed: {o.type} → {n.type}"
            result.differences.append(Difference(args, o.text(), n.text(), note))

    if result.differences:
        result.verdict = INTENDED if probe.intended_change else CHANGED
        d = result.differences[0]
        result.reason = (
            f"{len(result.differences)} of {len(probe.inputs)} input{'s' if len(probe.inputs) != 1 else ''} "
            f"behave{'s' if len(result.differences) == 1 else ''} differently. "
            f"Args {json.dumps(d.args)}: old {d.old}, new {d.new}."
        )
        if probe.intended_change:
            result.reason += f" Marked intended: {probe.intended_change}"
    elif errors:
        texts = " ".join(x.value for x in old + new if x.kind == "error")
        if "UnsupportedClassVersionError" in texts:
            result.reason = (f"A JAR was compiled for a newer Java than the one running ({java_version()}). "
                             "Run MigrateProof with a JDK at least as new as both JARs.")
        else:
            result.reason = f"{errors} input(s) could not be run in one of the JARs."
    else:
        result.verdict = PRESERVED
        n = len(probe.inputs)
        result.reason = f"{'All ' + str(n) + ' inputs' if n != 1 else 'The input'} behaved identically in both JARs."
    return result


@dataclass
class Report:
    old_jar: str
    new_jar: str
    java: str
    results: list[ProbeResult]
    skipped_methods: list[str] = field(default_factory=list)
    added_methods: list[str] = field(default_factory=list)

    @property
    def counts(self) -> dict[str, int]:
        out = {k: 0 for k in (PRESERVED, CHANGED, INTENDED, REMOVED, ERROR, SKIPPED)}
        for r in self.results:
            out[r.verdict] += 1
        return out

    @property
    def inputs(self) -> int:
        return sum(r.inputs for r in self.results)

    @property
    def passed(self) -> bool:
        c = self.counts
        return c[CHANGED] == 0 and c[REMOVED] == 0 and c[ERROR] == 0

    def to_dict(self) -> dict:
        return {
            "tool": "migrateproof",
            "old_jar": self.old_jar,
            "new_jar": self.new_jar,
            "java": self.java,
            "counts": self.counts,
            "inputs_compared": self.inputs,
            "passed": self.passed,
            "added_methods": self.added_methods,
            "skipped_methods": self.skipped_methods,
            "results": [asdict(r) for r in self.results],
        }


def api_changes(old_jar: str | Path, new_jar: str | Path) -> tuple[list[str], dict[str, str]]:
    """Return (methods only in the new JAR, {removed method: likely rename}).

    A removed method is reported as a likely rename when the same class gains exactly one
    method with the same parameter and return types.
    """
    from jarproof.inspect_jar import describe, list_classes

    def surface(jar):
        out = {}
        for cls in list_classes(jar):
            for m in describe(jar, cls).methods:
                if m.name.startswith(("lambda$", "access$", "$")):
                    continue
                out[f"{cls}#{m.signature}"] = (cls, m.params, m.returns)
        return out

    old, new = surface(old_jar), surface(new_jar)
    added = sorted(set(new) - set(old))
    renames: dict[str, str] = {}
    for gone in sorted(set(old) - set(new)):
        cls, params, ret = old[gone]
        candidates = [a for a in added if new[a] == (cls, params, ret)]
        if len(candidates) == 1:
            renames[gone] = candidates[0]
    return added, renames


def compare(old_jar: str | Path, new_jar: str | Path, probes: list[Probe], work_dir: str | Path,
            timeout: float = 60, jobs: int = 3) -> Report:
    old_p, new_p = Path(old_jar).resolve(), Path(new_jar).resolve()
    for p in (old_p, new_p):
        if not p.is_file():
            raise FileNotFoundError(f"JAR not found: {p}")
    work = Path(work_dir) / "probes"
    work.mkdir(parents=True, exist_ok=True)
    with ThreadPoolExecutor(max_workers=max(1, jobs)) as pool:
        results = list(pool.map(lambda p: compare_probe(old_p, new_p, p, work, timeout), probes))
    return Report(old_p.name, new_p.name, java_version(), results)
