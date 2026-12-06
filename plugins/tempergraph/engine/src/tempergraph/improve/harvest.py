"""Harvest of judge misses into calibration case candidates, and replay of judges on kept cases (LIF-B7 to LIF-B16,
JCL-B9, JCL-B10, EVS-B13, EVS-B14).

A harvested candidate is local: it is written under the state root, holds ids, paths and statuses only, and
enters a package's gold set only after a person reviewed it and wrote its labels.
"""

from __future__ import annotations

import hashlib
import json
import uuid
from collections import defaultdict
from pathlib import Path
from typing import Any

from tempergraph.contracts import WorkflowSpec
from tempergraph.docs import append_jsonl, write_json
from tempergraph.improve import calibration
from tempergraph.store.layout import now_iso, run_dir

REPLAY_CAP_USD = 20.0


def harvest_dir(root: Path, gate: str) -> Path:
    return root / "evals" / "harvest" / gate


def _workspace(root: Path, workflow: str, thread: str) -> dict[str, Any]:
    from tempergraph.run.events import records

    task = thread.split("/", 1)[-1]
    try:
        recs = records(run_dir(root, workflow, task) / "run.jsonl")
    except OSError:
        return {}
    ws: dict[str, Any] = next((r for r in reversed(recs) if r.get("kind") == "workspace"), {})
    return {k: ws.get(k) for k in ("mode", "branch", "base_commit", "path") if ws.get(k)}


def _trip_backs(root: Path, spec: WorkflowSpec, gate: str) -> dict[tuple[str, Any], list[dict[str, Any]]]:
    """LIF-B23: per thread, the attempt of `gate` that had most recently proceeded when a later gate sent the run
    back to the gate's unit or an earlier one (a gate record with the token `BACK`, whatever its verdict: a pause
    answered `BACK` has another token). Every such trip back of the attempt is kept, in log order. Ids only."""
    from tempergraph.model import flow
    from tempergraph.run.events import records

    order = list(flow.effective_order(spec))
    if gate not in order:
        return {}
    at = order.index(gate)
    g, _, _ = calibration.gate_spec(spec, gate)
    declared = {str(c.id) for c in g.criteria if c.id}
    found: dict[tuple[str, Any], list[dict[str, Any]]] = {}
    base = root / "runs" / spec.name
    for path in sorted(base.glob("*/run.jsonl")) if base.is_dir() else []:
        try:
            recs = records(path)
        except OSError:
            continue
        thread = f"{spec.name}/{path.parent.name}"
        proceeded: Any = None
        blockers: dict[str, list[str]] = {}
        judged: dict[str, Any] = {}  # per unit, the attempt of its latest `judgement` record
        for r in recs:
            unit, kind = str(r.get("unit") or ""), r.get("kind")
            if kind == "judgement":
                blockers[unit] = [str(b) for b in r.get("blockers") or ()]
                judged[unit] = r.get("attempt")
            elif kind == "gate" and unit == gate and r.get("token") in ("PROCEED", "NEXT"):
                # the engine's `gate` record names no attempt: it closes the attempt its `judgement` record named
                proceeded = r.get("attempt") if r.get("attempt") is not None else judged.get(unit)
            elif kind == "gate" and r.get("token") == "BACK" and proceeded is not None:
                target = str(r.get("route_target") or "")
                target = flow.entry_unit(target) or target
                if unit in order and target in order and order.index(unit) > at and order.index(target) <= at:
                    found.setdefault((thread, proceeded), []).append({
                        "unit": unit, "attempt": r.get("attempt") if r.get("attempt") is not None else judged.get(unit),
                        "kind": "trip_back", "source": "fact",
                        "failed": sorted(set(blockers.get(unit, ())) & declared)})
    return found


def harvest(root: Path, spec: WorkflowSpec, gate: str) -> list[dict[str, Any]]:
    """`evals harvest`: one candidate per judged attempt a recorded label disagreed with (a gate escape, a
    person's override or pushback, an audit disagreement, a rerun) or that a later gate sent the run back past
    (LIF-B23). A suggested status exists only for the criteria the origin names (LIF-B22): `UNMET` where the
    gate proceeded, `MET` where it blocked. No candidate is a label (LIF-B24)."""
    from tempergraph.improve import reliability

    g, step, _ = calibration.gate_spec(spec, gate)
    misses: dict[tuple[str, Any], list[dict[str, Any]]] = defaultdict(list)
    for lab in reliability.read_labels(root, spec.name):
        if lab.get("unit") == gate and lab.get("value") == "disagree":
            misses[(str(lab.get("thread")), lab.get("gate_record"))].append(lab)
    trips = _trip_backs(root, spec, gate)
    produced = sorted(step.produces) if step is not None else []
    blockers = sorted(calibration.judged_blockers(g))
    entries: list[tuple[str, str, str, list[dict[str, Any]], list[dict[str, Any]] | None, Any]] = []
    claimed: set[tuple[str, Any]] = set()
    for (thread, seq), labs in misses.items():
        cid = "h-" + hashlib.sha256(f"{thread}\0{seq}".encode()).hexdigest()[:10]
        trip = trips.get((thread, labs[0].get("attempt")))
        if trip is not None:
            claimed.add((thread, labs[0].get("attempt")))
        entries.append((thread, str(seq), cid, labs, trip, labs[0].get("attempt")))
    for (thread, attempt), trip in trips.items():
        if (thread, attempt) not in claimed:
            cid = "h-" + hashlib.sha256(f"{thread}\0trip_back\0{attempt}".encode()).hexdigest()[:10]
            entries.append((thread, f"~{attempt}", cid, [], trip, attempt))
    out = []
    for thread, _key, cid, labs, trip, attempt in sorted(entries, key=lambda e: (e[0], e[1])):
        proceeded = not labs or str(labs[0].get("gate_verdict")) in ("PROCEED", "NEXT")
        named = {str(x["criterion_id"]) for x in labs if x.get("criterion_id")}
        origin: dict[str, Any] = {"thread": thread, "run_id": labs[0].get("run_id") if labs else None,
                                  "attempt": attempt,
                                  "gate_verdict": labs[0].get("gate_verdict") if labs else "PROCEED",
                                  "labels": [{"label_id": x.get("label_id"), "kind": x.get("label_kind")}
                                             for x in labs]}
        if trip:
            origin["trip_back"] = trip[-1]  # the latest later gate of the attempt is the candidate's
            if len(trip) > 1:
                origin["earlier_trip_backs"] = trip[:-1]  # none is overwritten by a later one
            for t in trip:
                named |= set(t["failed"])
        suggested = [{"criterion": c, "expected": "UNMET" if proceeded else "MET"} for c in sorted(named)]
        case = {"schema_version": 1, "case_id": cid, "gate": gate, "provenance": "harvested", "state": "candidate",
                "origin": origin, "suggested": suggested,
                **({} if suggested else {"criteria": "none named"}),
                "subject": {"produces": produced, "workspace": _workspace(root, spec.name, thread)},
                "labels": [], "harvested_at": now_iso()}
        path = harvest_dir(root, gate) / cid / "case.json"
        new = not path.exists()
        if not new:
            old = read_candidate(path)
            # LIF-B23: rewritten only when the merge adds an id; LIF-B22: and when a candidate written by an
            # earlier rule holds a suggestion its origin does not give
            if (old.get("origin") != origin or old.get("suggested") != suggested
                    or old.get("criteria") != case.get("criteria")):
                case["harvested_at"] = old.get("harvested_at", case["harvested_at"])
                write_json(path, case)
        else:
            path.parent.mkdir(parents=True, exist_ok=True)
            write_json(path, case)
        out.append({"case_id": cid, "path": str(path), "new": new, "thread": thread,
                    "suggested": suggested, **({} if suggested else {"criteria": "none named"})})
    if gate == "outcome":
        out.extend(_escape_candidates(root, spec, produced, blockers))
    return out


def _escape_candidates(root: Path, spec: WorkflowSpec, produced: list[str], blockers: list[str]
                       ) -> list[dict[str, Any]]:
    """LIF-B17: one candidate per escape of the outcome gate; ids, counts and kinds only, never text."""
    from tempergraph.run import outcome_record

    out = []
    for rec in outcome_record.escape_records(spec, root / "ledger.jsonl"):
        thread = str(rec["thread"])
        cid = "h-" + hashlib.sha256(f"{thread}\0escape".encode()).hexdigest()[:10]
        pull = {k: v for k, v in (rec.get("pull_request") or {}).items() if k in ("host", "repo", "number")}
        case = {"schema_version": 1, "case_id": cid, "gate": "outcome", "provenance": "harvested",
                "state": "candidate",
                "origin": {"thread": thread, "pull_request": pull, "entry": rec.get("entry"),
                           "entries": rec.get("entries"), "signals": rec.get("signals")},
                "suggested": [], "criteria": "none named",  # LIF-B22: an escape names no criterion
                "subject": {"produces": produced, "workspace": _workspace(root, spec.name, thread)},
                "labels": [], "harvested_at": now_iso()}
        path = harvest_dir(root, "outcome") / cid / "case.json"
        new = not path.exists()
        if new:
            path.parent.mkdir(parents=True, exist_ok=True)
            write_json(path, case)
        else:
            old = read_candidate(path)
            if old.get("suggested") != case["suggested"] or old.get("criteria") != case["criteria"]:
                case["harvested_at"] = old.get("harvested_at", case["harvested_at"])  # LIF-B22: refresh a stale one
                write_json(path, case)
        out.append({"case_id": cid, "path": str(path), "new": new, "thread": thread,
                    "suggested": case["suggested"], "criteria": "none named"})
    return out


def replay(spec: WorkflowSpec, root: Path, executor: Any, *, cap_usd: float | None = None,
           write: bool = True) -> dict[str, Any]:
    """`evals replay`: each judged gate's judge once on every kept case, compared with the statuses its latest
    complete score recorded. Judge sessions only; a cap reached keeps the record `partial`."""
    from tempergraph.improve import suites

    suites.refuse_live("judge", executor)
    cap = REPLAY_CAP_USD if cap_usd is None else float(cap_usd)
    spent, partial = 0.0, False
    gates = []
    for gate in calibration.judged_gates(spec):
        if spec.package_root is None:
            break
        g, _, _ = calibration.gate_spec(spec, gate)
        us, _ = calibration.usable(spec, gate)
        complete = [s for s in calibration.scores(spec.package_root, gate) if not s.get("partial")
                    and not s.get("level")]
        if not us or not complete:
            continue
        recorded = {r["case"]: r for r in complete[-1].get("results") or []
                    if r.get("variant") == "base" and r.get("repeat") == 1}
        same = compared = verdict_same = cases = 0
        flips = []
        for u in us:
            was = recorded.get(u.case.case_id)
            if was is None:
                continue
            if spent >= cap:
                partial = True
                break
            jd = calibration.judge_once(spec, gate, calibration.base_subject(u.case, g.criteria), executor,
                                        f"replay.{u.case.case_id}")
            spent += jd.cost
            cases += 1
            verdict_same += int(jd.verdict == was.get("verdict"))
            for cid, status in sorted(jd.statuses.items()):
                before = (was.get("statuses") or {}).get(cid)
                compared += 1
                same += int(status == before)
                if status != before:
                    flips.append({"case": u.case.case_id, "criterion": cid, "was": before, "now": status})
        gates.append({"gate": gate, "score_id": complete[-1].get("score_id"), "cases": cases,
                      "statuses_compared": compared, "agreement": round(same / compared, 4) if compared else None,
                      "verdict_agreement": round(verdict_same / cases, 4) if cases else None, "flips": flips})
    rec = {"schema_version": 1, "replay_id": uuid.uuid4().hex[:12], "at": now_iso(), "workflow": spec.name,
           "partial": partial, "cost_usd": round(spent, 6), "cap_usd": cap, "gates": gates}
    if write:
        append_jsonl(root / "evals" / "replays.jsonl", rec)
    return rec


def read_candidate(path: Path) -> dict[str, Any]:
    return dict(json.loads(path.read_text(encoding="utf-8")))
