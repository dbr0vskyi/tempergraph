"""The stop document (STD-B1 to STD-B20): why a thread is not running and what continues it.

One document model of a thread, built read-only from three sources: the status row, the checkpoint's snapshot and the
run log. The log is folded with the detail document's `_Fold`, so the placement of a record on an attempt (RDD-B10),
a contest's pick (RDD-B20) and a child's records (SWF-B8) are the detail document's. Every text is scrubbed and clipped
to 200 characters; a command is kept whole. A fact the run has not recorded is None, never zero (STD-B19, CON-B1).
Nothing is written and no process starts (STD-B3).
"""

from __future__ import annotations

import copy
import json
from collections.abc import Mapping
from datetime import UTC, datetime, timedelta
from pathlib import Path
from typing import Any

from tempergraph.contracts import WorkflowSpec
from tempergraph.durability.checkpoint import Snapshot
from tempergraph.durability.status import row as status_row
from tempergraph.durability.status import split_thread
from tempergraph.improve import params
from tempergraph.observe.detail import _Fold, _snapshot
from tempergraph.run.events import records
from tempergraph.security.scrub import clip
from tempergraph.store.layout import run_dir

TEXT_CLIP = 200
SEGMENT_STARTED = "run_started"
SEGMENT_EXIT = "run_exit"


def _text(v: Any) -> str | None:
    """STD-B20: scrubbed, one line, at most 200 characters ending in `…`."""
    return clip(str(v), TEXT_CLIP) if v not in (None, "") else None


def _when(ts: Any) -> datetime | None:
    try:
        got = datetime.fromisoformat(str(ts).replace("Z", "+00:00"))
    except ValueError:
        return None
    return got if got.tzinfo else got.replace(tzinfo=UTC)


def _reasons() -> str:
    from tempergraph.improve.pause_facts import OPERATOR_REASONS

    return "|".join(OPERATOR_REASONS)


# -- the run log ------------------------------------------------------------------------------------------


def _segment(recs: list[dict[str, Any]]) -> tuple[bool, dict[str, Any] | None]:
    """Whether the log has a segment, and the `run_exit` record of the newest one (None when it has none)."""
    start = max((i for i, r in enumerate(recs) if r.get("kind") == SEGMENT_STARTED), default=None)
    if start is None:
        return False, None
    return True, next((r for r in recs[start:] if r.get("kind") == SEGMENT_EXIT), None)


def _lost(recs: list[dict[str, Any]], alive: bool) -> bool:
    """STD-B4: the lock is free and the newest segment has a `run_started` record and no `run_exit` record."""
    has_segment, ended = _segment(recs)
    return has_segment and ended is None and not alive


def _hand_over(recs: list[dict[str, Any]], tid: str, now: datetime) -> str | None:
    """STD-B5: the verb that hands the runner to the loop, when the newest record is inside the window (IMD-B23)."""
    newest = _when(recs[-1].get("ts")) if recs else None
    days = float(params.value("lost_runner.window_days"))
    if newest is None or now - newest > timedelta(days=days):
        return None
    return f"tempergraph status {tid}"


# -- the pause ----------------------------------------------------------------------------------------------


def _payload(snap: Snapshot, first: Mapping[str, Any], rec: Mapping[str, Any] | None) -> dict[str, Any]:
    """RDD-B23: the pause's facts from the first source that holds it, never merged: the pending payload, the
    checkpoint's pause entry, the last `pause` record, the status row's pending gate."""
    if snap.interrupts:
        payload = snap.interrupts[0][1]
        return dict(payload) if isinstance(payload, Mapping) else {}
    held = (snap.values or {}).get("pause") or {}
    entry = held.get(first.get("unit")) if first.get("unit") else next((v for v in held.values() if v), None)
    if isinstance(entry, Mapping) and entry:
        return dict(entry)
    if rec:
        return {"kind": rec.get("pause_kind"), "reason": rec.get("reason"), "decisions": rec.get("decisions"),
                **{k: rec[k] for k in ("tool_access", "guard") if rec.get(k)}}
    return {"kind": first.get("kind")}


def _finding_line(n: int, b: Mapping[str, Any]) -> str:
    from tempergraph.run.gate import _finding_line as line

    return f"{n}. {clip(line(dict(b)), TEXT_CLIP)}"


def _pause(first: Mapping[str, Any], snap: Snapshot, rec: Mapping[str, Any] | None
           ) -> tuple[dict[str, Any], int]:
    """STD-B8 to STD-B12: the pause block of the first pending gate and the blockers the gate itself left out."""
    p = _payload(snap, first, rec)
    kind = p.get("kind") or first.get("kind")
    reason = p.get("reason") or ("breakpoint" if kind == "breakpoint" else None)
    decisions = [str(d) for d in p.get("decisions") or []]
    if not decisions and kind == "breakpoint":
        decisions = ["proceed", "stop"]
    out: dict[str, Any] = {"kind": _text(kind), "reason": _text(reason), "decisions": decisions}
    blockers = [b for b in p.get("blockers") or [] if isinstance(b, Mapping)]
    if blockers:
        out["blockers"] = [_finding_line(n, b) for n, b in enumerate(blockers, 1)]
    access = []
    for t in p.get("tool_access") or []:
        if isinstance(t, Mapping):
            access.append({k: _text(t[k]) for k in ("name", "class", "path_class", "prefix") if t.get(k) is not None})
    if access:
        out["tool_access"] = access
    g = p.get("guard")
    if isinstance(g, Mapping) and g:
        out["guard"] = {k: (g[k] if isinstance(g[k], bool) else _text(g[k]))
                        for k in ("reason", "tool", "subagent", "prefix") if g.get(k) is not None}
    open_questions = [q for q in p.get("questions") or [] if isinstance(q, Mapping) and not q.get("answered")]
    if open_questions:
        out["questions"] = [{"name": _text(q.get("name")), "text": _text(q.get("text")),
                             "choices": [_text(c) for c in q.get("choices") or []],
                             "default": _text(q.get("default")), "required": bool(q.get("required", True))}
                            for q in open_questions]
    return out, int(p.get("blockers_left_out") or 0)


# -- the newest attempt -------------------------------------------------------------------------------------------


def _newest(fold: _Fold, unit: str, item: str | None) -> dict[str, Any] | None:
    """STD-B13: the last attempt of the unit's last visit; of the item the stop names; for a contest, the one of the
    slot the last pick kept, or of the first slot when it kept none."""
    held = fold.units.get(unit)
    if not held or not held["visits"]:
        return None
    attempts = [a for a in held["visits"][-1]["attempts"] if not a.get("skipped")]
    if fold._contest(unit):
        picked = [a for a in attempts if a.get("_round")]
        if picked:
            last = max(a["_round"] for a in picked)
            entries = [a for a in picked if a["_round"] == last]
            return next((a for a in entries if a.get("winner")), entries[0])
    if item is not None:
        attempts = [a for a in attempts if a.get("item") == item]
    return attempts[-1] if attempts else None


def _failed_ids(recs: list[dict[str, Any]], unit: str, item: Any, number: Any, child: str | None) -> list[str]:
    for r in reversed(recs):
        if r.get("kind") != "check" or r.get("unit") != unit or r.get("child") != child:
            continue
        if r.get("attempt") not in (number, None) or (item is not None and r.get("item") != item):
            continue
        return [str(i) for i in r.get("failed") or []]
    return []


def _gap_statement(recs: list[dict[str, Any]], unit: str, item: Any, number: Any, child: str | None) -> Any:
    """STD-B25: the statement of the newest `judgement` record of the attempt (None when it holds none)."""
    for r in reversed(recs):
        if r.get("kind") != "judgement" or r.get("unit") != unit or r.get("child") != child:
            continue
        if r.get("attempt") not in (number, None) or (item is not None and r.get("item") != item):
            continue
        return r.get("gap_statement")
    return None


def _check_output(root: Path, tid: str, recs: list[dict[str, Any]], unit: str, number: Any, child: str | None
                  ) -> str | None:
    """STD-B14, STD-B23, STD-B27: the `logs` command that prints the check folder `checks/<unit>/<number>`, when the
    check ran a command. A child's folder is the parent thread's, shared by name: when a check record of another scope
    (the parent's own, or another child's) names the same unit, whose output the folder holds is not known: None."""
    _, task = split_thread(tid)
    folder = run_dir(root, tid.partition("/")[0], task) / "checks" / unit / str(number)
    if not (folder.is_dir() and any(folder.iterdir())):
        return None
    if child is not None and any(r.get("kind") == "check" and r.get("unit") == unit and r.get("child") != child
                                 for r in recs):
        return None
    return f"tempergraph logs {tid} --kind check --session {unit}.{number}"


def _gate_check(root: Path, tid: str, recs: list[dict[str, Any]], scoped: list[dict[str, Any]], unit: str,
                item: str | None, child: str | None) -> dict[str, Any] | None:
    """STD-B23: the check of the unit's last visit when that visit has no attempt (a gate with no step, whose check
    record names no attempt); the attempt's number is not recorded, and the logs command is that of the check's first
    folder when the check ran a command."""
    entered = max((i for i, r in enumerate(scoped) if r.get("kind") == "unit_entered" and r.get("unit") == unit),
                  default=0)
    for r in reversed(scoped[entered:]):
        if r.get("kind") == "check" and r.get("unit") == unit and (item is None or r.get("item") == item):
            return {"number": None, "judge": None,
                    "check": {"result": r.get("result"), "environmental": r.get("environmental"),
                              "failed": [str(i) for i in r.get("failed") or []],
                              "evidence": _text(r.get("evidence")),
                              "output": _check_output(root, tid, recs, unit, 1, child)}}
    return None


def _attempt(root: Path, tid: str, recs: list[dict[str, Any]], spec: WorkflowSpec, unit: str, item: str | None,
             ) -> dict[str, Any] | None:
    child: str | None = None
    if "/" in unit:  # SWF-B2, SWF-B8: a child's unit reads `<unit>/<child unit>`; its records carry `child`
        child, unit = unit.split("/", 1)
        fold = _Fold({})
        scoped = [r for r in recs if r.get("child") == child]
    else:
        fold = _Fold(spec.units)
        scoped = [r for r in recs if not r.get("child")]
    for r in scoped:
        fold.feed(r)
    att = _newest(fold, unit, item)
    if att is None:
        return _gate_check(root, tid, recs, scoped, unit, item, child)
    number = att.get("attempt")
    out: dict[str, Any] = {"number": number, "check": None, "judge": None}
    chk = att.get("check")
    if chk:
        out["check"] = {"result": chk.get("result"), "environmental": chk.get("environmental"),
                        "failed": _failed_ids(recs, unit, att.get("item"), number, child),
                        "evidence": _text(chk.get("evidence")),
                        "output": _check_output(root, tid, recs, unit, number, child)}
    jdg = att.get("judge")
    if jdg and "met" in jdg:
        graded = jdg.get("criteria") or []
        out["judge"] = {"met": jdg["met"], "total": jdg["total"],  # STD-B15: N/A is counted apart, never listed
                        "not_applicable": sum(1 for c in graded if c.get("status") == "N/A"),
                        "unmet": [{"id": c.get("id") if c.get("id") else c.get("n"), "status": c.get("status")}
                                  for c in graded if c.get("status") not in ("MET", "N/A")]}
        if jdg.get("gap") is True and jdg.get("confidence_source") != "engine_placeholder":
            out["judge"]["gap_statement"] = _text(_gap_statement(recs, unit, att.get("item"), number, child))
    return out


# -- the document ---------------------------------------------------------------------------------------------


def _unit_item(row: Mapping[str, Any], snap: Snapshot, recs: list[dict[str, Any]], spec: WorkflowSpec
               ) -> tuple[str | None, str | None]:
    """STD-B7: the unit (and the map's item) the thread stopped at."""
    state = row.get("state")
    gates = row.get("pending_gates") or []
    if state == "paused" and gates:
        g = gates[0]
        unit = g.get("unit")
        return (str(unit).split(".", 1)[0] if unit else None), g.get("item")
    if state == "finished":
        return None, None
    if state == "unfinished":
        nxt = (row.get("next") or [None])[0]
        return (str(nxt).split(".", 1)[0] if nxt else None), None
    if state == "stopped":  # the checkpoint's stop, then the last unit of the path as `resume` falls back
        run = (snap.values or {}).get("run") or {}
        unit = (run.get("stopped") or {}).get("unit")
        if not unit:
            path = (run.get("path") or {}).get("units") or []
            unit = path[-1] if path else None
        return (str(unit), None) if unit else (None, None)
    fold = _Fold(spec.units)  # the other states (a paused thread with no pending gate): the log's last unit
    for r in recs:
        if not r.get("child"):
            fold.feed(r)
    return fold.last_unit, None


def _resume(row: Mapping[str, Any], tid: str, unit: str | None) -> list[str]:
    """STD-B9: each exact command that continues the thread."""
    state = row.get("state")
    if state == "paused":
        return [str(g["resume"]) for g in row.get("pending_gates") or [] if g.get("resume")]
    if state == "unfinished":
        return [str(row["resume"])] if row.get("resume") else []
    if state == "stopped":
        workflow, task = split_thread(tid)
        return [f"tempergraph resume {workflow} {task} --decision <retry|back:<unit>|rewind:<unit>> "
                f"--reason <{_reasons()}>"]
    return []


def assemble(root: Path, spec: WorkflowSpec, tid: str, row: Mapping[str, Any], snap: Snapshot,
             recs: list[dict[str, Any]], now: datetime) -> dict[str, Any]:
    """The document model from the three sources taken as values."""
    base = {"thread_id": tid, "workflow": spec.name, "state": row.get("state")}
    if row.get("state") == "running":  # STD-B2: no pause, check or judgement fact
        waits = row.get("turn_wait")  # STD-B24: a running thread that waits for the machine's turn says so
        if isinstance(waits, Mapping):
            keys = ("prefix", "cwd", "since")
            extra = tuple(k for k in ("place", "ahead", "holder", "holder_prefix") if k in waits)
            return {**base, "turn_wait": {k: waits.get(k) for k in (*keys, *extra)}}
        return base
    _, found = _segment(recs)
    ended: Mapping[str, Any] = found or {}
    lost = _lost(recs, bool(row.get("alive")))
    unit, item = _unit_item(row, snap, recs, spec)
    pause_rec = None
    for r in recs:
        if r.get("kind") == "pause":
            pause_rec = r
        elif r.get("kind") == "human":
            pause_rec = None
    pause: dict[str, Any] | None = None
    left_out: dict[str, int] = {}
    gates = row.get("pending_gates") or []
    if row.get("state") == "paused":
        pause, gate_left_out = _pause(gates[0] if gates else {}, snap, pause_rec)
        if gate_left_out:
            left_out["blockers"] = gate_left_out
    raw_cost = row.get("cost")
    cost: Mapping[str, Any] = raw_cost if isinstance(raw_cost, Mapping) else {}
    code = ended.get("exit_code")
    return {**base,
            "exit_code": code if isinstance(code, int) else None,
            "exit_reason": _text(ended.get("reason")),
            "unit": unit, "item": item, "runner_lost": lost,
            "hand_over": _hand_over(recs, tid, now) if lost else None,
            "pause": pause,
            "attempt": _attempt(root, tid, recs, spec, unit, item) if unit else None,
            "cost": {"reported": cost.get("reported"), "estimated": cost.get("estimated"),
                     "incomplete": cost.get("incomplete")},
            "resume": _resume(row, tid, unit), "left_out": left_out}


# -- the two forms and the size bound (STD-B18, STD-B21, STD-B22) ------------------------------------------------------

BOUND = 4000
LISTS = ("resume", "failed", "unmet", "blockers", "tool_access", "questions")  # the order of STD-B21
NOT_RECORDED = "not recorded"


def _holder(model: Mapping[str, Any], name: str) -> dict[str, Any] | None:
    """The dict that holds the list `name` in the model, or None when the model has no such place."""
    if name == "resume":
        return model if isinstance(model, dict) else None
    attempt = model.get("attempt") or {}
    place = {"failed": attempt.get("check"), "unmet": attempt.get("judge")}.get(name, model.get("pause"))
    return place if isinstance(place, dict) else None


def _items(model: Mapping[str, Any], name: str) -> list[Any]:
    held = _holder(model, name)
    return held[name] if held is not None and isinstance(held.get(name), list) else []


def _item(name: str, item: Any) -> str:
    """One item of a list as the text form prints it (one line)."""
    if name == "unmet":
        return f"{item['id']} {item['status']}"
    if name == "tool_access":
        return " ".join(f"{k}={v}" for k, v in item.items())
    if name == "questions":
        choices = f" choices: {', '.join(str(c) for c in item['choices'])};" if item.get("choices") else ""
        default = f" default: {item['default']};" if item.get("default") is not None else ""
        return (f"{item['name']}: {item['text']};{choices}{default} "
                f"{'required' if item.get('required') else 'optional'}")
    return str(item)


def _shown(v: Any) -> str:
    return NOT_RECORDED if v is None else str(v)


def _lines(model: Mapping[str, Any]) -> list[str]:
    if model.get("state") == "running":
        w = model.get("turn_wait")
        if isinstance(w, Mapping):
            where = f" in {w['cwd']}" if w.get("cwd") else ""
            at = ""
            if w.get("place") is not None:
                at = f", place {w['place']}"
                if w.get("ahead") is not None:
                    at += f" ({w['ahead']} ahead)"
            if w.get("holder"):
                at += f", held by {w['holder']}"
                if w.get("holder_prefix"):
                    at += f" ({w['holder_prefix']})"
            return [f"{model['thread_id']} ({model['workflow']}) is running and waits for the machine's turn "
                    f"for {w.get('prefix')}{where} since {w.get('since')}{at}: no stop document"]
        return [f"{model['thread_id']} ({model['workflow']}) is running: no stop document"]

    if model.get("state") == "unreadable":
        return [f"{model['thread_id']} ({model['workflow']}) is unreadable: {model.get('error')}"]

    def listed(title: str, name: str) -> list[str]:
        return [title, *(f"  {_item(name, i)}" for i in _items(model, name))] if _items(model, name) else []

    out = [f"thread: {model['thread_id']} ({model['workflow']})", f"state: {model['state']}",
           f"exit: {_shown(model.get('exit_code'))} reason: {_shown(model.get('exit_reason'))}"]
    stop = f"stopped at: {model['unit']}" + (f" item {model['item']}" if model.get("item") else "") \
        if model.get("unit") else "stopped at: no unit"
    out.append(stop)
    if model.get("runner_lost"):
        out.append("runner lost: yes" + (f"; hand over with: {model['hand_over']}" if model.get("hand_over") else ""))
    pause = model.get("pause")
    if pause:
        out.append(f"pause: {_shown(pause.get('kind'))}, reason {_shown(pause.get('reason'))}")
        out.append(f"decisions: {', '.join(pause.get('decisions') or [])}")
        out += listed("blockers:", "blockers") + listed("tool access:", "tool_access")
        if pause.get("guard"):
            out.append("guard: " + " ".join(f"{k}={v}" for k, v in pause["guard"].items() if not isinstance(v, bool))
                       + (f" subagent={str(pause['guard']['subagent']).lower()}" if "subagent" in pause["guard"] else ""))
        out += listed("questions:", "questions")
    if model.get("unit"):
        attempt = model.get("attempt")
        if attempt is None:
            out.append("attempt: none recorded")
        else:
            out.append(f"attempt: {_shown(attempt.get('number'))}")
            check = attempt.get("check")
            if check is None:
                out.append("no check recorded")
            else:
                out.append(f"check: {_shown(check.get('result'))}, environmental {_shown(check.get('environmental'))}")
                out += listed("failed criteria:", "failed")
                if check.get("evidence"):
                    out.append(f"evidence: {check['evidence']}")
                if check.get("output"):
                    out.append(f"output: {check['output']}")
                elif "/" in str(model.get("unit")):  # STD-B27: a child's check with no command to name
                    out.append(f"output: {NOT_RECORDED}")
            judge = attempt.get("judge")
            if judge is None:
                out.append("nothing was judged")
            else:
                out.append(f"judged: {judge['met']} of {judge['total']} met, "
                           f"{judge.get('not_applicable', 0)} not applicable")
                out += listed("unmet criteria:", "unmet")
                if "gap_statement" in judge:
                    out.append(f"gap statement: {_shown(judge['gap_statement'])}")
    cost = model.get("cost") or {}
    out.append(f"cost: reported {_shown(cost.get('reported'))}, estimated {_shown(cost.get('estimated'))}, "
               f"incomplete {_shown(cost.get('incomplete'))}")
    out += listed("resume:", "resume")
    left = model.get("left_out") or {}
    counts = [f"{n} {left[n]}" for n in LISTS if left.get(n)]
    if counts:
        out.append("left out: " + ", ".join(counts))
    return out


def to_text(model: Mapping[str, Any]) -> str:
    """The text form: a line for each fact; the last line gives the left-out counts when there are any."""
    return "\n".join(_lines(model))


def to_json(model: Mapping[str, Any]) -> str:
    """The JSON form: `schema_version` first, then the model's keys."""
    from tempergraph.constants import SCHEMA

    return json.dumps({"schema_version": SCHEMA["stop"], **model}, ensure_ascii=False, indent=2)


def fit(model: Mapping[str, Any]) -> dict[str, Any]:
    """STD-B22: leave items out, one at a time from the end of the list that takes most characters in the text form
    (the one named last in STD-B21 among equals), until the text form has at most 4,000 characters; count them."""
    out: dict[str, Any] = copy.deepcopy(dict(model))
    if out.get("state") in ("running", "unreadable"):
        return out
    out["left_out"] = dict(out.get("left_out") or {})
    while len(to_text(out)) > BOUND:
        size = {n: sum(len(_item(n, i)) + 1 for i in _items(out, n)) for n in LISTS if _items(out, n)}
        if not size:
            break
        top = max(size.values())
        name = [n for n in LISTS if size.get(n) == top][-1]
        _items(out, name).pop()
        out["left_out"][name] = out["left_out"].get(name, 0) + 1
    return out


def build(root: Path, spec: WorkflowSpec, tid: str, *, now: datetime | None = None) -> dict[str, Any]:
    """STD-B1: the stop document model of one thread; read-only (STD-B3)."""
    try:
        row = status_row(root, spec, tid)
        snap = _snapshot(root, spec, tid)
    except Exception as exc:  # noqa: BLE001 - STD-B26: a checkpoint that cannot be read is a state, not a crash
        return {"thread_id": tid, "workflow": spec.name, "state": "unreadable", "error": type(exc).__name__}
    log = run_dir(root, spec.name, split_thread(tid)[1]) / "run.jsonl"
    try:
        recs = records(log) if log.exists() else []
    except Exception:  # noqa: BLE001 - STD-B19: an unreadable log leaves its facts not recorded
        recs = []
    return assemble(root, spec, tid, row, snap, recs, now or datetime.now(UTC))

