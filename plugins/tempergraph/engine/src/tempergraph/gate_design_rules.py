"""The gate design rules as data (GDR-B1 to GDR-B5): one record for each rule under one version of the set, read from
`data/gate_design_rules.json`, and the checks the suite runs over a set. Each check returns the failing messages."""

from __future__ import annotations

import hashlib
import json
import re
from collections.abc import Iterable, Mapping, Sequence
from dataclasses import dataclass
from functools import cache
from pathlib import Path

DATA = Path(__file__).parent / "data" / "gate_design_rules.json"
SET_NAME = "gate-design-rules"


@dataclass(frozen=True)
class Rule:
    id: str
    sentence: str
    test: str
    audit_rule: str | None = None

    def as_dict(self) -> dict[str, str]:
        out = {"id": self.id, "sentence": self.sentence, "test": self.test}
        if self.audit_rule:
            out["audit_rule"] = self.audit_rule
        return out


@dataclass(frozen=True)
class RuleSet:
    version: int
    digest: str
    retired: tuple[str, ...]
    rules: tuple[Rule, ...]
    name: str = SET_NAME


def records_digest(records: Iterable[Rule]) -> str:
    """A hash of the records in record order."""
    text = json.dumps([r.as_dict() for r in records], sort_keys=True, ensure_ascii=False, separators=(",", ":"))
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


@cache
def load() -> RuleSet:
    doc = json.loads(DATA.read_text(encoding="utf-8"))
    rules = tuple(Rule(id=str(r["id"]), sentence=str(r["sentence"]), test=str(r["test"]),
                       audit_rule=str(r["audit_rule"]) if r.get("audit_rule") else None) for r in doc["rules"])
    return RuleSet(version=int(doc["version"]), digest=str(doc["digest"]),
                   retired=tuple(str(i) for i in doc.get("retired") or ()), rules=rules)


def render(rule_set: RuleSet) -> str:
    """GDR-B6: one text from the records alone, deterministic: the version, then each rule in record order."""
    lines = [f"# Gate design rules, version {rule_set.version}", ""]
    for r in rule_set.rules:
        lines += [f"## {r.id}", "", f"- Rule: {r.sentence}", f"- Test: {r.test}"]
        if r.audit_rule:
            lines.append(f"- Audit rule: {r.audit_rule}")
        lines.append("")
    return "\n".join(lines)


def render_shipped() -> str:
    """The rendering of the shipped set, the text the skill's reference and the proposer's prompt hold."""
    return render(load())


def check_ids(rule_set: RuleSet) -> list[str]:
    """GDR-B3: an id held twice, or held and listed as retired."""
    failures: list[str] = []
    seen: set[str] = set()
    for record in rule_set.rules:
        if record.id in seen:
            failures.append(f"{rule_set.name}: the id {record.id} is held by more than one record")
        seen.add(record.id)
        if record.id in rule_set.retired:
            failures.append(f"{rule_set.name}: the id {record.id} is retired and a record holds it")
    return failures


def check_digest(rule_set: RuleSet) -> list[str]:
    """GDR-B4: the records differ from the ones the set's digest was written for."""
    want = records_digest(rule_set.rules)
    if rule_set.digest == want:
        return []
    return [f"{rule_set.name}: its records changed under version {rule_set.version}; raise the version and write "
            f"digest {want}"]


_SPAN = re.compile(r"`([^`]+)`")
_JOINED = re.compile(r"[A-Za-z0-9]+(?:[-_][A-Za-z0-9]+)+")


def _key(text: str) -> str:
    return text.strip().replace("_", "-")


def _held(text: str) -> set[str]:
    """The names a text holds: a code span, or an identifier joined by `-` or `_`, whole token."""
    return {_key(m) for m in _SPAN.findall(text)} | {_key(m) for m in _JOINED.findall(text)}


def check_names(rule_set: RuleSet, names: Mapping[str, Sequence[str]]) -> list[str]:
    """GDR-B5: one message for each record and each package name it holds."""
    keyed = {_key(n): n for n in names}
    failures: list[str] = []
    for record in rule_set.rules:
        for key in sorted(_held(record.sentence) | _held(record.test)):
            if key in keyed:
                name = keyed[key]
                failures.append(f"{record.id}: holds {name} (declared by {', '.join(names[name])})")
    return failures
