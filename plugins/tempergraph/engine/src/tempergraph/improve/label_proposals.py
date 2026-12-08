"""Proposed labels and the review sheet (LPC-B4 to LPC-B7, LPC-B9, LPC-B15).

A proposed label is a `proposals` entry in a case's `case.json`, written by `calibration.write_label` for a caller
that is no person. This module classifies a gate's proposals as waiting, answered or stale, derives the sheet a
person reads and its digest, and keeps a record of each printed sheet under the state root, never in the package.
"""

from __future__ import annotations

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
    fixture, differs from the proposal's), and the rest waiting, in judged-first order (LPC-B5)."""
    g, _, _ = cal.gate_spec(spec, gate)
    ids = {c.id: c for c in g.criteria if c.id}
    judged = cal.judged_blockers(g)
    out = Classified()
    for c in cal.cases(spec.package_root or Path("."), gate):
        fixture_now = cal.tree_digest(c.fixture)
        fixture_ok = not c.fixture_digest or c.fixture_digest == fixture_now
        for p in cal.proposals(c):
            e = _entry(c.case_id, p)
            crit = ids.get(e["criterion"])
            if crit is None or p.get("criterion_digest") != cal.criterion_digest(crit) \
                    or p.get("fixture_digest") != fixture_now:
                out.stale.append(e)
                continue
            answered = fixture_ok and any(
                x.get("criterion_id") == e["criterion"] and x.get("by_person")
                and (not x.get("criterion_digest") or x["criterion_digest"] == cal.criterion_digest(crit))
                for x in c.labels)
            (out.answered if answered else out.entries).append(e)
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
