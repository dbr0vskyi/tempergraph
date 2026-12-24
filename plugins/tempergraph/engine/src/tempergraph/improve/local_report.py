"""The local report of one loop finding (LFR-B1 to LFR-B8): the facts its record holds and the text the run kept on this
machine, printed by `improve reports show`. The one reader of that text: no module that builds or sends a report
imports it. It reads only (the findings document, the judge files under `evidence/judgements`, the run log and the
saved state through the read-only opener) and writes, queues and sends nothing."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from tempergraph import identity
from tempergraph.contracts import WorkflowSpec
from tempergraph.improve import record
from tempergraph.improve.judgement_files import kept_folder
from tempergraph.store.layout import run_dir

NOT_RECORDED = "not recorded"
NONE = "none"
UNKNOWN_THREAD = "unknown thread"
UNKNOWN_FINDING = "unknown finding"
OTHER_MACHINE = "finding of another machine"


class Refused(Exception):
    """LFR-B7: the verb exits 2 with this message before it prints a fact or a text."""


def _words(value: Any) -> str:
    return NOT_RECORDED if value in (None, "") else str(value)


def _slot(unit: str, item: Any) -> str:
    return f"{unit}.{item}" if item else unit


def _fold(spec: WorkflowSpec, recs: list[dict[str, Any]], child: Any) -> Any:
    from tempergraph.observe.detail import _Fold  # the placement of a record on an attempt (RDD-B10)

    class Reading(_Fold):
        def _on_check(self, r: Any, unit: str | None) -> None:
            super()._on_check(r, unit)
            att = self._open(unit, r.get("item"), r.get("attempt")) if unit else None
            if att is not None and att.get("check") is not None:
                att["check"]["failed"] = [str(i) for i in r.get("failed") or []]
                att["check"]["whole"] = r.get("evidence")  # the record's evidence, not the detail's clip (EVT-B28)

    fold = Reading(spec.units)
    for r in recs:
        if r.get("child") == child:
            fold.feed(r)
    return fold


def _judge_file(run: Path, unit: str, item: Any, visit: Any, attempt: Any, child: Any) -> dict[str, dict[str, Any]]:
    path = kept_folder(run / "evidence" / "judgements", unit, item, str(child or "")) / f"{visit}.{attempt}.json"
    try:
        doc = json.loads(path.read_text(encoding="utf-8"))
        rows = doc.get("blockers") or []
        return {str(b.get("criterion")): b for b in rows if isinstance(b, dict)}
    except (OSError, ValueError, AttributeError):
        return {}


def _judge_part(run: Path, unit: str, fold: Any, child: Any = None) -> list[dict[str, Any]]:
    out: list[dict[str, Any]] = []
    for v in (fold.units.get(unit) or {"visits": []})["visits"]:
        for a in v["attempts"]:
            ids = [str(b["id"]) for b in ((a.get("judge") or {}).get("blockers") or [])]
            if not ids:
                continue
            kept = _judge_file(run, unit, a.get("item"), v["visit"], a.get("attempt"), child)
            rows = []
            for cid in ids:
                src = kept.get(cid) or {}
                rows.append({"id": cid, "status": _words(src.get("status")),
                             "evidence": _words(src.get("evidence") or src.get("problem")),
                             "place": _words(src.get("place")), "fix": _words(src.get("fix"))})
            out.append({"visit": v["visit"], "attempt": a.get("attempt"), "item": a.get("item"), "criteria": rows})
    return out


def _last_check(spec: WorkflowSpec, root: Path, thread: str, unit: str, item: Any) -> dict[str, Any]:
    """The unit's last check as the saved state holds it; {} when it cannot be read."""
    from tempergraph.durability import engine_file
    from tempergraph.durability.checkpoint import observer_graph, open_readonly, snapshot

    workflow, _, task = thread.partition("/")
    try:
        with open_readonly(engine_file.checkpoint_of(root, workflow, task)) as saver:
            if saver is None:
                return {}
            values = snapshot(observer_graph(spec, saver), thread).values or {}
    except Exception:  # noqa: BLE001 - a text that cannot be read reads `not recorded`
        return {}
    attempts = values.get("attempts") or {}
    held = attempts.get(_slot(unit, item)) or attempts.get(unit) or {}
    check = held.get("check") if isinstance(held, dict) else None
    return check if isinstance(check, dict) else {}


def _check_part(spec: WorkflowSpec, root: Path, thread: str, unit: str, fold: Any) -> list[dict[str, Any]]:
    visits = (fold.units.get(unit) or {"visits": []})["visits"]
    attempts = [(v["visit"], a) for v in visits for a in v["attempts"] if not a.get("skipped")]
    out: list[dict[str, Any]] = []
    for n, (visit, a) in enumerate(attempts):
        chk = a.get("check") or {}
        if chk.get("result") != "FAIL":
            continue
        later = any(b.get("item") == a.get("item") for _, b in attempts[n + 1:])
        saved = {} if later else _last_check(spec, root, thread, unit, a.get("item"))
        rows = {str(f.get("criterion")): f for f in saved.get("findings") or []
                if isinstance(f, dict) and f.get("status") == "fail"} if saved.get("result") == "FAIL" else {}
        failed = []
        for cid in chk.get("failed") or []:
            src = rows.get(cid) or {}
            failed.append({"id": cid, "message": _words(src.get("message")), "place": _words(src.get("place")),
                           "fix": _words(src.get("fix"))})
        out.append({"visit": visit, "attempt": a.get("attempt"), "item": a.get("item"), "failed": failed,
                    "evidence": _words(chk.get("whole"))})
    return out


def build(root: Path, spec: WorkflowSpec, thread: str, fingerprint: str) -> dict[str, Any]:
    """The local report of the finding `fingerprint` of `thread`; raises `Refused` for an id the thread has no finding
    of and for a finding that names another machine (LFR-B7). Reads only."""
    workflow, _, task = thread.partition("/")
    if not run_dir(root, workflow, task).is_dir():
        raise Refused(f"{UNKNOWN_THREAD}: {thread} names no run of this state root")
    mine = [f for f in record.read_findings(root, workflow, task) if str(f.get("fingerprint")) == fingerprint]
    if not mine:
        raise Refused(f"{UNKNOWN_FINDING}: thread {thread} holds no finding {fingerprint}")
    rec = mine[-1]  # the newest record of the id
    if rec.get("machine") not in (None, "") and rec.get("machine") != identity.machine_id():
        raise Refused(f"{OTHER_MACHINE}: {fingerprint} was recorded on another machine, whose text this machine does "
                      "not hold")
    facts = {k: v for k, v in rec.items() if k != "kind"}
    unit = str(rec.get("unit") or "")
    run = run_dir(root, workflow, task)
    judge: Any
    check: Any
    try:
        from tempergraph.run.events import records

        log = run / "run.jsonl"
        recs = records(log) if log.exists() else None
    except Exception:  # noqa: BLE001 - an unreadable log leaves the attempts unknown
        recs = None
    if recs is None:
        judge = check = NOT_RECORDED
    else:
        fold = _fold(spec, recs, rec.get("child"))
        judge = _judge_part(run, unit, fold, rec.get("child")) or NONE
        check = _check_part(spec, root, thread, unit, fold) or NONE
    return {"schema_version": 1, "thread": thread, "finding": fingerprint, "facts": facts, "judge": judge,
            "check": check}


def _value(v: Any, indent: int = 4) -> str:
    """A value on one or more lines; a continuation line keeps the indent, so a heading stays at column 0."""
    return (v if isinstance(v, str) else json.dumps(v, default=str)).replace("\n", "\n" + " " * indent)


def text(doc: dict[str, Any]) -> str:
    """The report as text: the facts first, then the judge's part, then the check's (LFR-B2 to LFR-B6)."""
    lines = [f"local report of finding {doc['finding']} of thread {doc['thread']}", "facts"]
    lines += [f"  {k}: {_value(v, 4)}" for k, v in doc["facts"].items()]
    lines.append("judge")
    if isinstance(doc["judge"], str):
        lines.append(f"  {doc['judge']}")
    for a in doc["judge"] if isinstance(doc["judge"], list) else []:
        lines.append(f"  attempt {_words(a['attempt'])} (visit {a['visit']}{_item(a)})")
        for c in a["criteria"]:
            lines += [f"    criterion {c['id']}", f"      status: {c['status']}",
                      f"      evidence: {_value(c['evidence'], 8)}", f"      place: {_value(c['place'], 8)}",
                      f"      fix: {_value(c['fix'], 8)}"]
    lines.append("check")
    if isinstance(doc["check"], str):
        lines.append(f"  {doc['check']}")
    for a in doc["check"] if isinstance(doc["check"], list) else []:
        lines.append(f"  attempt {_words(a['attempt'])} (visit {a['visit']}{_item(a)})")
        lines.append(f"    evidence: {_value(a['evidence'], 6)}")
        for c in a["failed"]:
            lines += [f"    criterion {c['id']}", f"      message: {_value(c['message'], 8)}",
                      f"      place: {_value(c['place'], 8)}", f"      fix: {_value(c['fix'], 8)}"]
    return "\n".join(lines) + "\n"


def _item(a: dict[str, Any]) -> str:
    return f", item {a['item']}" if a.get("item") else ""
