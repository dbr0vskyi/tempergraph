"""The outcome record of a thread and the workflow's uncorrected outcome measures (OUT-B18, OUT-B19, PKG, OUT (moved)).

Model-free and metadata only: statuses and ids, never criterion text from a session. Each criterion's trust is
computed by `run/outcome_trust.py` (OUT-B13, OUT-B14): a check is `deterministic` only with its must-pass and must-fail
fixtures, and a judge is `uncalibrated` until calibration accepts it (JCL-B17).
"""

from __future__ import annotations

import json
from collections.abc import Iterable, Mapping
from pathlib import Path
from typing import Any

from tempergraph.contracts import WorkflowSpec, counts_as_met
from tempergraph.model import flow
from tempergraph.package import held as held_content
from tempergraph.run.outcome_trust import trust

CHILD_ORIGIN = "subworkflow:"  # SWF-B9: the origin of a child's outcome record from inside a parent, `subworkflow:<parent>`
PASSED = frozenset({"MET", "n_a", "signed"})
FAILED = frozenset({"UNMET", "PARTIAL", "declined"})


def _jsonl(path: Path) -> list[dict[str, Any]]:
    try:
        lines = path.read_text(encoding="utf-8").splitlines()
    except OSError:
        return []
    out = []
    for ln in lines:
        try:
            r = json.loads(ln)
        except ValueError:
            continue
        if isinstance(r, dict):
            out.append(r)
    return out


def _status(raw: Any) -> str:
    s = str(raw)
    return "n_a" if s == "N/A" else s


def _not_selected(record: Mapping[str, Any] | None) -> set[str]:
    left = (record or {}).get("not_selected")
    return {str(k) for k in left} if isinstance(left, Mapping) else set()


def rulings_of(values: Mapping[str, Any]) -> list[dict[str, Any]]:
    """Each ruling given, revoked or not, in the order of the state: its id, unit, scope, time and the caller's kind;
    never its text (RCW-AC9, RCW-AC10)."""
    out: list[dict[str, Any]] = []
    for r in (values.get("rulings") or {}).values():
        if not isinstance(r, Mapping) or not r.get("id"):
            continue
        by = r.get("by")
        kind = by.get("kind") if isinstance(by, Mapping) else None
        out.append({"id": r["id"], "given_at": r.get("given_at"), "applies_to": list(r.get("applies_to") or []),
                    "at": r.get("at"), "caller_kind": kind})
    return out


def build(spec: WorkflowSpec, values: Mapping[str, Any], log_path: Path, child: str | None = None
          ) -> dict[str, Any] | None:
    """The `OutcomeRecord` of a thread so far; None for a workflow with no final criteria. `child` names the
    sub-workflow unit whose child `spec` and `values` are, so only that child's records of the log are read (SWF-B8); a
    parent's record keeps the record of each child that ran as `children[<unit>]` (OUT-B18)."""
    o = spec.outcome
    if o is None or not o.final:
        return None
    unit = flow.OUTCOME_UNIT
    judged = (values.get("judgements") or {}).get(unit)
    att = (values.get("attempts") or {}).get(unit) or {}
    statuses = {s["id"]: _status(s.get("status")) for s in (judged or {}).get("statuses") or [] if s.get("id")}
    left_out = _not_selected(judged)  # OUT-B36: a criterion its gate did not select counts as n_a
    check_failed = ((att.get("check") or {}).get("result")) == "FAIL"
    humans = [r for r in _jsonl(log_path) if r.get("kind") == "human" and r.get("unit") == unit
              and r.get("child") == child]
    reached = bool(att) or judged is not None
    from tempergraph.improve.calibration import accepted_for

    accepted = accepted_for(spec)  # JCL-B17: `calibrated` only for an `accepted` outcome judge
    criteria: list[dict[str, Any]] = []
    for c in o.final:
        grader: Any = None
        if not reached:
            status = "not_judged"
        elif c.verified_by in ("none", None):
            status = "not_verified"
        elif c.verified_by == "person":
            last = humans[-1] if humans else None
            word = str((last or {}).get("decision") or "")
            status = "signed" if word == "proceed" else "declined" if word == "stop" else "not_judged"
            grader = (last or {}).get("caller") if status != "not_judged" else None
        else:
            status = statuses.get(c.id) or ("n_a" if c.id in left_out else "UNMET" if check_failed else "not_judged")
            grader = (c.verifier or {}).get("check") if c.verified_by == "check" else {
                "executor": (judged or {}).get("judge_executor"), "alias": (judged or {}).get("alias")}
        criteria.append({"id": c.id, "class": c.verified_by or "none", "severity": c.severity, "trust": trust(c, "outcome", held_content.registered_root(spec), accepted),
                         "status": status, "grader": grader})
    intermediate = []
    for name, io in o.intermediate.items():
        unit_record = (values.get("judgements") or {}).get(name) or {}
        got = {s["id"]: _status(s.get("status")) for s in unit_record.get("statuses") or [] if s.get("id")}
        got.update({cid: "n_a" for cid in _not_selected(unit_record) if cid not in got})
        for c in io.criteria:
            if c.id in got:
                intermediate.append({"unit": name, "id": c.id, "status": got[c.id]})
    left: list[dict[str, Any]] = []
    if child is None:  # OUT-B37: what the continuing start left out is listed by its label and reason, never as met
        held = (((values.get("run") or {}).get("meta") or {}).get("continues") or {}).get("left_out") or []
        left = [{"label": e["label"], "reason": e["reason"], "status": "left_out"} for e in held
                if isinstance(e, Mapping) and "label" in e and "reason" in e]
    record: dict[str, Any] = {"revision": o.revision, "verdict": verdict(criteria, reached, bool(left)),
                              "criteria": criteria, "intermediate": intermediate, "later": []}
    if left:
        record["left_out"] = left
    given = rulings_of(values) if child is None else []
    if given:
        record["rulings"] = given
    if child is not None:  # SWF-B9: a child's record from inside a parent says so (`spec` carries the parent's name there)
        record["origin"] = f"{CHILD_ORIGIN}{spec.name}"
    kids = {name: c["outcome"] for name, c in ((values.get("run") or {}).get("children") or {}).items()
            if isinstance(c, Mapping) and c.get("outcome")}
    if kids:
        record["children"] = kids
    return record


def verdict(criteria: Iterable[Mapping[str, Any]], reached: bool = True, left_out: bool = False) -> str:
    """OUT-B18, OUT-B19: met, met_with_open, unmet, needs_person or not_reached. A criterion left out caps `met` at
    `met_with_open` (OUT-B38)."""
    if not reached:
        return "not_reached"
    rows = list(criteria)
    blockers = [c for c in rows if c.get("severity", "blocker") == "blocker"]
    if any(c["status"] in FAILED for c in blockers):
        return "unmet"
    if any(c["status"] == "UNVERIFIABLE" or (c["class"] == "person" and c["status"] == "not_judged")
           for c in blockers):
        return "needs_person"
    if all(c["status"] in PASSED for c in rows):
        return "met_with_open" if left_out else "met"
    return "met_with_open"


# ---------------------------------------------------------------------------------------------
# Measures per workflow version and revision (`outcome show --runs`)


def _latest(rows: Iterable[Mapping[str, Any]], workflow: str) -> dict[str, dict[str, Any]]:
    """The last `run_segment` row of each thread of the workflow that carries an outcome, and the last
    `child_outcome` row of each sub-workflow unit of a parent's thread that ran the workflow as its child (SWF-B9),
    keyed `<thread>#<unit>`."""
    from tempergraph.improve import promotion

    out: dict[str, dict[str, Any]] = {}
    for r in rows:
        if r.get("workflow") != workflow or not r.get("outcome"):
            continue
        if r.get("kind") == "run_segment":
            if promotion.trial_row(r):
                continue  # a trial is no run whose outcome is counted
            out[str(r.get("thread_id"))] = dict(r)
        elif r.get("kind") == "child_outcome":
            out[f"{r.get('thread_id')}#{r.get('child')}"] = dict(r)
    return out


def later_entries(rows: Iterable[Mapping[str, Any]]) -> dict[str, list[dict[str, Any]]]:
    """The `later[]` entries a pull request read appended (`outcome_later` rows), joined to their thread (OUT-B24)."""
    out: dict[str, list[dict[str, Any]]] = {}
    for r in rows:
        if r.get("kind") == "outcome_later" and isinstance(r.get("entry"), Mapping):
            out.setdefault(str(r.get("thread_id")), []).append(dict(r["entry"]))
    return out


def _signals(entries: Iterable[Mapping[str, Any]]) -> list[str]:
    found: list[str] = []
    for e in entries:
        if int((e.get("reviews") or {}).get("changes_requested") or 0) and "changes_requested" not in found:
            found.append("changes_requested")
        if int(e.get("files") or 0) and "follow_up_commit" not in found:
            found.append("follow_up_commit")
    return found


def escape_threads(latest: Mapping[str, Mapping[str, Any]], rows: Iterable[Mapping[str, Any]],
                   reruns: set[str]) -> set[str]:
    """OUT-B19, OUT-B26: the threads of `latest` (keyed like `_latest`, each holding its `outcome`) that are escapes: a
    `met` or `met_with_open` run that was rerun, or a `met` run whose `later[]` holds a `changes_requested` review or a
    follow-up commit that changed a file the run wrote. The one escape function."""
    entries = later_entries(rows)
    out: set[str] = set()
    for t, r in latest.items():
        base = t.partition("#")[0]
        verdict_ = (r.get("outcome") or {}).get("verdict")
        rerun = verdict_ in ("met", "met_with_open") and base in reruns
        if rerun or (verdict_ == "met" and _signals(entries.get(base, ()))):
            out.add(t)
    return out


def escape_records(spec: WorkflowSpec, ledger: Path) -> list[dict[str, Any]]:
    """For harvest: each escape's thread, recorded pull request, last `later[]` entry, entry count and signals."""
    rows = _jsonl(ledger)
    latest = _latest(rows, spec.name)
    reruns = {str(r.get("thread_id")) for r in rows if r.get("kind") == "intervention" and r.get("cause") == "rerun"}
    entries = later_entries(rows)
    pulls = {str(r.get("thread_id")): r["pull_request"] for r in rows
             if r.get("kind") == "run_segment" and r.get("workflow") == spec.name
             and isinstance(r.get("pull_request"), Mapping)}
    out: list[dict[str, Any]] = []
    for t in sorted(escape_threads(latest, rows, reruns)):
        base = t.partition("#")[0]
        ents = entries.get(base, [])
        signals = _signals(ents)
        if base in reruns:
            signals.insert(0, "rerun")
        out.append({"thread": t, "pull_request": dict(pulls.get(base) or {}), "entry": ents[-1] if ents else None,
                    "entries": len(ents), "signals": signals})
    return out


def measures(spec: WorkflowSpec, ledger: Path, since: str | None = None) -> dict[str, Any]:
    """OUT-B18, OUT-B19 measures, uncorrected, per revision; a revision is never pooled with another (OUT-B7)."""
    rows = _jsonl(ledger)
    if since:
        rows = [r for r in rows if str(r.get("ts", "")) >= since]
    latest = _latest(rows, spec.name)
    reruns = {str(r.get("thread_id")) for r in rows if r.get("kind") == "intervention" and r.get("cause") == "rerun"}
    escaped = escape_threads(latest, rows, reruns)
    waits: dict[str, list[float]] = {}
    for r in rows:
        if (r.get("kind") == "intervention" and r.get("unit") == flow.OUTCOME_UNIT and r.get("wait_s") is not None
                and r.get("pause_kind") == "approval"):
            waits.setdefault(str(r.get("thread_id")), []).append(float(r["wait_s"]))
    serving: dict[str, list[tuple[str, str]]] = {}
    if spec.outcome is not None:
        for name, io in spec.outcome.intermediate.items():
            for c in io.criteria:
                for f in c.serves:
                    serving.setdefault(f, []).append((name, str(c.id)))
    by_rev: dict[int, list[tuple[str, dict[str, Any]]]] = {}
    for tid, r in latest.items():
        by_rev.setdefault(int(r["outcome"].get("revision") or 0), []).append((tid, r["outcome"]))
    out = []
    for rev, runs in sorted(by_rev.items()):
        graded = [(t, o) for t, o in runs if o.get("verdict") != "not_reached"]
        met = [(t, o) for t, o in graded if counts_as_met(o)]
        escapes = [t for t, _ in met if t in escaped]
        not_verified = [t for t, o in graded if any(c.get("status") == "not_verified" for c in o.get("criteria", []))]
        weak = sorted({c["id"] for _, o in graded for c in o.get("criteria", [])
                       if c.get("severity") == "blocker" and c.get("trust") in ("unverified", "uncalibrated")})
        upstream = {}
        for fid, serves in serving.items():
            passed_up = failed_after = 0
            for _, o in graded:
                inter = {(i["unit"], i["id"]): i["status"] for i in o.get("intermediate", [])}
                if serves and all(inter.get(s) == "MET" for s in serves):
                    passed_up += 1
                    final = next((c for c in o.get("criteria", []) if c["id"] == fid), None)
                    failed_after += bool(final and final["status"] in FAILED)
            upstream[fid] = {"n": passed_up, "failed_after_upstream_passed": failed_after}
        person = [c for _, o in graded for c in o.get("criteria", []) if c.get("class") == "person"]
        out.append({
            "revision": rev, "n": len(runs), "reached": len(graded),
            "met_rate": round(len(met) / len(graded), 3) if graded else None,
            "escape_rate": round(len(escapes) / len(met), 3) if met else None, "escapes": len(escapes),
            "unverified_share": round(len(not_verified) / len(graded), 3) if graded else None,
            "weak_blockers": weak, "upstream_agreement": upstream,
            "sign_off": {"per_run": round(len(person) / len(graded), 2) if graded else None,
                         "wait_s": round(sum(sum(v) for v in waits.values()), 1)},
            "corrected": None})  # judge-error correction waits on calibration (EVS-B15)
    return {"schema_version": 1, "workflow": spec.name, "revisions": out}


UPSTREAM_LOW = 0.2  # failed after its serving criteria passed on at least this share of runs (release 1 default)
UPSTREAM_MIN_N = 5


def candidates(spec: WorkflowSpec, ledger: Path, since: str | None = None) -> dict[str, Any]:
    """OUT-B20, OUT-B21 revision candidates, model-free: signals with thread ids and counts, never text."""
    rows = _jsonl(ledger)
    if since:
        rows = [r for r in rows if str(r.get("ts", "")) >= since]
    latest = _latest(rows, spec.name)
    graded = {t: r["outcome"] for t, r in latest.items() if r["outcome"].get("verdict") != "not_reached"}
    reruns = {str(r.get("thread_id")) for r in rows if r.get("kind") == "intervention" and r.get("cause") == "rerun"}
    out: list[dict[str, Any]] = []

    def add(signal: str, threads: Iterable[str], **extra: Any) -> None:
        ts = sorted(set(threads))
        out.append({"signal": signal, **extra, "threads": ts, "count": len(ts)})

    rulings: dict[str, set[str]] = {}
    for r in rows:
        if r.get("kind") == "intervention" and r.get("workflow") == spec.name and r.get("ruling"):
            rulings.setdefault(str(r.get("unit")), set()).add(str(r.get("thread_id")))
    for unit, ts in sorted(rulings.items()):
        if len(ts) >= 3:
            add("recurring_ruling", ts, unit=unit)
    escaped = escape_threads(latest, rows, reruns)
    esc = [t for t in graded if t in escaped]
    if esc:
        add("escape", esc)
    final = spec.outcome.final if spec.outcome else ()
    for c in final:
        def having(pred: Any, cid: str | None = c.id) -> list[str]:
            return [t for t, o in graded.items() if any(x["id"] == cid and pred(x) for x in o.get("criteria", []))]

        declined = having(lambda x: x["status"] == "declined")
        if declined:
            add("declined_sign_off", declined, criterion=c.id)
        weak = having(lambda x: x.get("trust") == "unverified")
        if graded and len(weak) * 2 > len(graded):
            add("unverified", weak, criterion=c.id)
        signed = having(lambda x: x["status"] == "signed")
        if c.verified_by == "person" and len(graded) >= 20 and len(signed) == len(graded):
            add("climb_ladder", signed, criterion=c.id)  # OUT-B6: calibration cases to collect
    for rev in measures(spec, ledger, since)["revisions"]:
        for fid, up in rev["upstream_agreement"].items():
            if up["n"] >= UPSTREAM_MIN_N and up["failed_after_upstream_passed"] / up["n"] >= UPSTREAM_LOW:
                add("low_upstream_agreement", [], criterion=fid, revision=rev["revision"], n=up["n"],
                    failed=up["failed_after_upstream_passed"])
    return {"schema_version": 1, "workflow": spec.name, "candidates": out}
