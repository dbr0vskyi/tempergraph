"""Proposed labels and the review sheet (LPC-B4 to LPC-B7, LPC-B9, LPC-B15).

A proposed label is a `proposals` entry in a case's `case.json`, written by `calibration.write_label` for a caller
that is no person. This module classifies a gate's proposals as waiting, answered or stale, derives the sheet a
person reads and its digest, and keeps a record of each printed sheet under the state root, never in the package.
"""

from __future__ import annotations

import json
from collections.abc import Mapping, Sequence
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

from tempergraph.contracts import WorkflowSpec
from tempergraph.docs import write_json
from tempergraph.improve import calibration as cal
from tempergraph.store.layout import now_iso

FIXED_LINE = ("The engine cannot see which cases you read: a person who edits the gate's brief, stance or criteria "
              "after reading this sheet has seen the holdout cases it names, and the authoring skill marks the "
              "cases it shows `tune`.")


@dataclass(kw_only=True)
class Classified:
    entries: list[dict[str, Any]] = field(default_factory=list)  # waiting for a person
    answered: list[dict[str, Any]] = field(default_factory=list)
    stale: list[dict[str, Any]] = field(default_factory=list)


def _entry(case_id: str, p: dict[str, Any]) -> dict[str, Any]:
    return {"case": case_id, "criterion": str(p.get("criterion_id")), "expected": p.get("expected"),
            "reason": p.get("reason"), "proposer": p.get("proposer") or {},
            "criterion_digest": p.get("criterion_digest"), "fixture_digest": p.get("fixture_digest")}


def entry_hash(e: dict[str, Any]) -> str:
    return cal._sha([e["case"], e["criterion"], e["expected"], e["reason"], e["proposer"],
                     e["criterion_digest"], e["fixture_digest"]])


def classify(spec: WorkflowSpec, gate: str) -> Classified:
    """LPC-B4: answered (a person's label that is not stale), stale (criterion text or check method, or the case's
    fixture, differs from the proposal's), and the rest waiting, in judged-first order (LPC-B5): a criterion the
    gate's judge grades, of any severity, comes ahead of one a check, a person or nothing verifies."""
    g, _, _ = cal.gate_spec(spec, gate)
    ids = {c.id: c for c in g.criteria if c.id}
    judged = {i for i, c in ids.items() if not c.mechanical and c.verified_by not in ("check", "person", "none")}
    out = Classified()
    for c in cal.cases(spec.package_root or Path("."), gate):
        fixture_now = cal.tree_digest(c.fixture)
        fixture_ok = not c.fixture_digest or c.fixture_digest == fixture_now
        for p in cal.proposals(c):
            e = _entry(c.case_id, p)
            crit = ids.get(e["criterion"])
            if crit is None:
                out.stale.append(e)
                continue
            answered = fixture_ok and any(
                x.get("criterion_id") == e["criterion"] and x.get("by_person")
                and (not x.get("criterion_digest") or x["criterion_digest"] == cal.criterion_digest(crit))
                for x in c.labels)
            if answered:  # answered before stale: a person's label that is not stale answers the criterion
                out.answered.append(e)
            elif p.get("criterion_digest") != cal.criterion_digest(crit) or p.get("fixture_digest") != fixture_now:
                out.stale.append(e)
            else:
                out.entries.append(e)
    key = lambda e: (e["criterion"] not in judged, e["case"], e["criterion"])  # noqa: E731
    out.entries.sort(key=key)
    out.stale.sort(key=key)
    out.answered.sort(key=key)
    return out


def sheet(spec: WorkflowSpec, gate: str) -> dict[str, Any]:
    """LPC-B5, LPC-B6, LPC-B7, LPC-B15: the entries, the stale ones apart and outside the digest, the digest and
    the fixed line, which is the last key."""
    got = classify(spec, gate)
    show = lambda e: {k: e[k] for k in ("case", "criterion", "expected", "reason", "proposer")}  # noqa: E731
    return {"schema_version": 1, "workflow": spec.name, "gate": gate,
            "entries": [{**show(e), "hash": entry_hash(e)} for e in got.entries],
            "stale": [{k: e[k] for k in ("case", "criterion", "proposer")} for e in got.stale],
            "digest": cal._sha([entry_hash(e) for e in got.entries]), "line": FIXED_LINE}


def _recorded(state_root: Path | None, workflow: str, gate: str, digest: str) -> dict[str, Any] | None:
    if state_root is None:
        return None
    path = state_root / "evals" / "sheets" / workflow / gate / f"{digest}.json"
    try:
        doc = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return None
    return doc if isinstance(doc, dict) else None


def printed_at(state_root: Path | None, workflow: str, gate: str, digest: str) -> str | None:
    """LPC-B17: when the sheet of `digest` was last printed; None with no state root, no record or no time."""
    rec = _recorded(state_root, workflow, gate, digest)
    at = rec.get("at") if rec else None
    return at if isinstance(at, str) and at else None


def _why_not_current(spec: WorkflowSpec, gate: str, digest: str, got: Classified, state_root: Path | None) -> str:
    """LPC-B12: each pair added, changed, made stale, answered or removed since the sheet of `digest` was printed."""
    rec = _recorded(state_root, spec.name, gate, digest)
    if rec is None:
        return f"no sheet of that digest was printed in this state root ({digest})"
    then = {(str(e["case"]), str(e["criterion"])): e.get("hash") for e in rec.get("entries") or []}
    now = {(e["case"], e["criterion"]): entry_hash(e) for e in got.entries}
    answered = {(e["case"], e["criterion"]) for e in got.answered}
    stale = {(e["case"], e["criterion"]) for e in got.stale}
    named: list[str] = []
    for pair, h in sorted(then.items()):
        if pair in now:
            if now[pair] != h:
                named.append(f"{pair[0]}:{pair[1]} changed")
        elif pair in answered:
            named.append(f"{pair[0]}:{pair[1]} answered")
        elif pair in stale:
            named.append(f"{pair[0]}:{pair[1]} made stale")
        else:
            named.append(f"{pair[0]}:{pair[1]} removed")
    named += [f"{p[0]}:{p[1]} added" for p in sorted(now) if p not in then]
    return (f"the sheet is not the one of digest {digest}; since it was printed: " + "; ".join(named)
            if named else f"the sheet is not the one of digest {digest}")


def _names(values: Sequence[str], entries: Sequence[dict[str, Any]], what: str) -> set[tuple[str, str]]:
    """The pairs of the entries that each value names (`case` or `case:criterion`); a value no entry holds is refused."""
    out: set[tuple[str, str]] = set()
    for v in values:
        case, _, crit = v.partition(":")
        hit = {(e["case"], e["criterion"]) for e in entries if e["case"] == case and (not crit or e["criterion"] == crit)}
        if not hit:
            raise cal.CalibrationError(f"{what} {v!r} matches no entry of the sheet")
        out |= hit
    return out


def confirm(spec: WorkflowSpec, gate: str, digest: str, cases: Sequence[str], excepts: Sequence[str], reviewer: str,
            caller: Mapping[str, Any], state_root: Path | None) -> dict[str, Any]:
    """LPC-B10 to LPC-B14: writes each waiting proposal of the set as the person's label, `confirmed` `bulk`, and
    nothing at all when the digest is not the current sheet's or a name matches no entry. The split and the
    reviews are never touched; the state rule is `write_label`'s."""
    got = classify(spec, gate)
    now = sheet(spec, gate)
    if digest != now["digest"]:
        raise cal.CalibrationError(_why_not_current(spec, gate, digest, got, state_root))
    entries = got.entries
    chosen = _names(cases, entries, "--case") if cases else {(e["case"], e["criterion"]) for e in entries}
    chosen -= _names(excepts, entries, "--except")
    if not chosen:
        named = [f"--case {v}" for v in cases] + [f"--except {v}" for v in excepts]
        raise cal.CalibrationError("no entry is left to confirm"
                                   + (f" with {' '.join(named)}" if named else ": the sheet holds none"))
    root = spec.package_root or Path(".")
    by_case: dict[str, list[dict[str, Any]]] = {}
    for e in entries:
        if (e["case"], e["criterion"]) in chosen:
            by_case.setdefault(e["case"], []).append(e)
    written: list[str] = []
    for case_id, es in sorted(by_case.items()):
        fresh = {(e["case"], e["criterion"]): entry_hash(e) for e in classify(spec, gate).entries}
        if any(fresh.get((e["case"], e["criterion"])) != entry_hash(e) for e in es):
            left = [c for c in sorted(by_case) if c not in written]
            raise cal.CalibrationError(
                f"case {case_id} changed while confirming; cases written: {', '.join(written) or 'none'}; "
                f"cases not written: {', '.join(left)}")
        for e in es:
            cal.write_label(spec, gate, case_id, e["criterion"], str(e["expected"]), str(e["reason"]), reviewer,
                            person=True, caller=caller, confirmed="bulk", prepared_by=e["proposer"])
        written.append(case_id)
    g, _, _ = cal.gate_spec(spec, gate)
    declared = [c.id for c in g.criteria if c.id]
    out = []
    for c in cal.cases(root, gate):
        if c.case_id not in by_case:
            continue
        held = {x.get("criterion_id") for x in c.labels if x.get("by_person")}
        out.append({"case": c.case_id, "state": c.state, "written": sorted(e["criterion"] for e in by_case[c.case_id]),
                    "lacking": [i for i in declared if i not in held]})
    return {"schema_version": 1, "workflow": spec.name, "gate": gate, "digest": digest, "cases": out}


def record_sheet(state_root: Path | None, doc: dict[str, Any]) -> Path | None:
    """LPC-B9, LPC-B12: what was printed, pairs and hashes and no text, under the state root; nothing without one."""
    if state_root is None:
        return None
    path = state_root / "evals" / "sheets" / str(doc["workflow"]) / str(doc["gate"]) / f"{doc['digest']}.json"
    rec = {"schema_version": 1, "workflow": doc["workflow"], "gate": doc["gate"], "digest": doc["digest"],
           "at": now_iso(),
           "entries": [{"case": e["case"], "criterion": e["criterion"], "hash": e["hash"]} for e in doc["entries"]],
           "stale": [{"case": e["case"], "criterion": e["criterion"]} for e in doc["stale"]]}
    write_json(path, rec, mode=0o644)
    return path
