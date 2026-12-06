"""Probes: the method calls MigrateProof makes against both JARs.

A probe needs no expected values: the old JAR is the source of truth. Probes come from
three places, which can be combined:

1. ``auto_probes(jar)`` generates inputs for every testable method from boundary values,
   enum constants and the numbers and strings found in the JAR's own bytecode.
2. A probes file (``migrateproof/probes@1``) lists methods and inputs by hand.
3. A JarProof claims file (``jarproof/claims@1``) is reused: every example becomes an input.

A probe may carry ``intended_change`` (a reason). Differences on it are reported as
INTENDED instead of failing the check.
"""
from __future__ import annotations

import itertools
import json
import re
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

from jarproof.harness import UnsupportedValue, literal
from jarproof.inspect_jar import ClassInfo, describe, list_classes
from jarproof.javatools import run, tool

SCHEMA = "migrateproof/probes@1"
MAX_INPUTS = 60
_METHOD = re.compile(r"^(?P<cls>[\w$.]+)#(?P<name>[\w$]+)\((?P<params>[^()]*)\)$")

INT_SEEDS = [-1, 0, 1, 2, 10, 100]
FLOAT_SEEDS = [-1.5, 0.0, 0.5, 1.0, 2.675, 100.125]
DECIMAL_SEEDS = ["0", "1", "-1", "0.005", "0.125", "12.00", "12.5", "100.125", "1200", "3.6"]
STRING_SEEDS = [None, "", " ", "abc", "  padded  ", "UPPER lower", "a b c"]
DATE_SEEDS = ["2026-12-05", "2026-12-07", "2026-12-14", "2024-02-29", "2026-01-01"]
NUMERIC_TYPES = {"int", "long", "short", "byte", "java.lang.Integer", "java.lang.Long", "java.lang.Short", "java.lang.Byte"}
FLOAT_TYPES = {"double", "float", "java.lang.Double", "java.lang.Float"}


class ProbeError(ValueError):
    pass


@dataclass
class Probe:
    id: str
    class_name: str
    method_name: str
    params: list[str]
    inputs: list[list[Any]]
    statement: str = ""
    intended_change: str = ""
    source: str = "auto"
    constructor_params: list[str] = field(default_factory=list)
    constructor_args: list[Any] = field(default_factory=list)

    @property
    def method(self) -> str:
        return f"{self.class_name}#{self.method_name}({','.join(self.params)})"


# --------------------------------------------------------------------------- loading


def _parse_method(text: str, where: str) -> tuple[str, str, list[str]]:
    m = _METHOD.match(text.replace(" ", ""))
    if not m:
        raise ProbeError(f"{where}: method must look like com.example.Type#name(long,java.lang.String)")
    return m.group("cls"), m.group("name"), [p for p in m.group("params").split(",") if p]


def parse(document: dict) -> list[Probe]:
    """Parse a probes file, or reuse a JarProof claims file."""
    schema = document.get("schema") if isinstance(document, dict) else None
    if schema == "jarproof/claims@1" or (isinstance(document, dict) and "claims" in document and "probes" not in document):
        return _from_claims(document)
    if schema not in (None, SCHEMA):
        raise ProbeError(f"unsupported schema '{schema}'")
    items = document.get("probes") if isinstance(document, dict) else None
    if not isinstance(items, list) or not items:
        raise ProbeError("no probes found")
    probes = []
    for i, raw in enumerate(items):
        where = f"probe #{i + 1}"
        cls, name, params = _parse_method(str(raw.get("method", "")), where)
        inputs = raw.get("inputs")
        if not isinstance(inputs, list) or not inputs or not all(isinstance(x, list) and len(x) == len(params) for x in inputs):
            raise ProbeError(f"{where}: 'inputs' must be a non-empty list of argument lists, {len(params)} args each")
        ctor = raw.get("constructor") or {}
        probes.append(Probe(
            id=str(raw.get("id") or f"{name}-{i + 1}"), class_name=cls, method_name=name, params=params,
            inputs=inputs, statement=str(raw.get("statement", "")), intended_change=str(raw.get("intended_change", "")),
            source="probes file", constructor_params=list(ctor.get("params", [])), constructor_args=list(ctor.get("args", [])),
        ))
    return probes


def _from_claims(document: dict) -> list[Probe]:
    from jarproof.claims import parse as parse_claims

    probes = []
    for c in parse_claims(document):
        probes.append(Probe(
            id=c.id, class_name=c.class_name, method_name=c.method_name, params=c.params,
            # Claims may be wrong (that is what JarProof checks), so only their inputs are reused.
            inputs=[e.args for e in c.examples], source="JarProof claims",
            constructor_params=c.constructor.params, constructor_args=c.constructor.args,
        ))
    return probes


def load(path: str | Path) -> list[Probe]:
    try:
        return parse(json.loads(Path(path).read_text()))
    except json.JSONDecodeError as exc:
        raise ProbeError(f"{path}: not valid JSON ({exc})") from exc


# --------------------------------------------------------------------------- automatic probes

_INT_OPS = re.compile(r"\b(?:bipush|sipush)\s+(-?\d+)|//\s*(?:int|long)\s+(-?\d+)[lL]?\b")
_STRING = re.compile(r"//\s*String\s+(.*)$")
_ENUM_CONST = re.compile(r"public static final ([\w.$]+) ([\w$]+);")


@dataclass
class JarFacts:
    """Constants and enum values found in the JAR, used to pick meaningful inputs."""

    ints: set[int] = field(default_factory=set)
    strings: set[str] = field(default_factory=set)
    enums: dict[str, list[str]] = field(default_factory=dict)


def scan(jar: str | Path, classes: list[str]) -> JarFacts:
    facts = JarFacts()
    for cls in classes:
        out = run([tool("javap"), "-p", "-c", "-constants", "-cp", str(jar), cls], timeout=60).stdout
        for m in _INT_OPS.finditer(out):
            value = int(m.group(1) or m.group(2))
            if abs(value) <= 10_000_000:
                facts.ints.update({value - 1, value, value + 1})
        for line in out.splitlines():
            s = _STRING.search(line)
            if s and len(s.group(1)) <= 60:
                facts.strings.add(s.group(1).strip())
            e = _ENUM_CONST.search(line)
            if e and e.group(1) == cls and "extends java.lang.Enum" in out:
                facts.enums.setdefault(cls, []).append(e.group(2))
    return facts


def _values_for(type_name: str, facts: JarFacts) -> list[Any] | None:
    if type_name in NUMERIC_TYPES:
        values = sorted(set(INT_SEEDS) | {v for v in facts.ints if -1 <= v <= 2_000_000})
        if type_name in ("byte", "java.lang.Byte"):
            values = [v for v in values if -128 <= v <= 127]
        elif type_name in ("short", "java.lang.Short"):
            values = [v for v in values if -32768 <= v <= 32767]
        return values
    if type_name in FLOAT_TYPES:
        return FLOAT_SEEDS
    if type_name in ("boolean", "java.lang.Boolean"):
        return [False, True]
    if type_name in ("java.math.BigDecimal", "java.math.BigInteger"):
        numeric = sorted(s for s in facts.strings if re.fullmatch(r"-?\d+(\.\d+)?", s))
        seeds = DECIMAL_SEEDS if type_name == "java.math.BigDecimal" else ["0", "1", "-1", "97", "1200"]
        return list(dict.fromkeys(seeds + numeric))
    if type_name == "java.lang.String":
        return STRING_SEEDS + sorted(s for s in facts.strings if 0 < len(s) <= 40)[:8]
    if type_name == "java.time.LocalDate":
        return DATE_SEEDS
    if type_name in facts.enums:
        return facts.enums[type_name]
    return None


def _pick(combos: list[tuple], limit: int) -> list[tuple]:
    if len(combos) <= limit:
        return combos
    step = len(combos) / limit
    return [combos[int(i * step)] for i in range(limit)]


SKIP_NAMES = {"values", "valueOf", "main", "hashCode", "equals", "toString"}


def auto_probes(jar: str | Path, max_inputs: int = MAX_INPUTS) -> tuple[list[Probe], list[str]]:
    """Generate probes for every testable method in the JAR. Returns (probes, skipped notes)."""
    classes = list_classes(jar)
    infos: dict[str, ClassInfo] = {c: describe(jar, c) for c in classes}
    facts = scan(jar, classes)
    probes: list[Probe] = []
    skipped: list[str] = []
    for cls, info in infos.items():
        no_arg_ctor = any(c.params == [] for c in info.constructors)
        for m in info.methods:
            if m.name in SKIP_NAMES or m.name.startswith(("lambda$", "access$", "$")):
                continue
            if "abstract" in m.modifiers or "native" in m.modifiers:
                continue
            if "static" not in m.modifiers and not no_arg_ctor:
                skipped.append(f"{cls}#{m.signature}: instance method without a no-argument constructor")
                continue
            domains = [_values_for(p, facts) for p in m.params]
            if any(d is None for d in domains):
                bad = [p for p, d in zip(m.params, domains) if d is None]
                skipped.append(f"{cls}#{m.signature}: unsupported parameter type {', '.join(bad)}")
                continue
            combos = _pick(list(itertools.product(*domains)) if m.params else [()], max_inputs)
            inputs = []
            for combo in combos:
                try:
                    for v, t in zip(combo, m.params):
                        if t not in facts.enums:
                            literal(v, t)
                    inputs.append(list(combo))
                except UnsupportedValue:
                    continue
            if inputs:
                probes.append(Probe(
                    id=f"{cls.rsplit('.', 1)[-1]}.{m.name}({','.join(p.rsplit('.', 1)[-1] for p in m.params)})",
                    class_name=cls, method_name=m.name, params=m.params, inputs=inputs, source="auto",
                ))
    return probes, skipped


def merge(probes: list[Probe]) -> list[Probe]:
    """Combine probes for the same method into one, keeping every distinct input once."""
    merged: dict[str, Probe] = {}
    for p in probes:
        key = p.method + "|" + json.dumps([p.constructor_params, p.constructor_args])
        if key not in merged:
            short = f"{p.class_name.rsplit('.', 1)[-1]}.{p.method_name}({','.join(t.rsplit('.', 1)[-1] for t in p.params)})"
            merged[key] = Probe(short, p.class_name, p.method_name, p.params, [], "", "", p.source,
                                p.constructor_params, p.constructor_args)
        m = merged[key]
        seen = {json.dumps(i, sort_keys=True) for i in m.inputs}
        for i in p.inputs:
            k = json.dumps(i, sort_keys=True)
            if k not in seen:
                seen.add(k)
                m.inputs.append(i)
        if p.statement and p.statement not in m.statement:
            m.statement = (m.statement + " · " if m.statement else "") + p.statement
        if p.intended_change and not m.intended_change:
            m.intended_change = p.intended_change
        if p.source not in m.source:
            m.source += " + " + p.source
    return list(merged.values())
