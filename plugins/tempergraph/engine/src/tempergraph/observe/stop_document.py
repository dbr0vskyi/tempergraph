"""The stop document (STD-B1 to STD-B33): why a thread is not running, what continues it and what it cost.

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
from tempergraph.observe.detail import _budgets, _Fold, _sessions_of, _snapshot, _unit_cost
from tempergraph.run.events import narrate, records, route_unit
from tempergraph.security.scrub import clip
from tempergraph.store.layout import run_dir

TEXT_CLIP = 200
SEGMENT_STARTED = "run_started"
SEGMENT_EXIT = "run_exit"
SHOWN = {"units": 4, "events": 6, "earlier": 2}  # STD-B26, STD-B27, STD-B29: the items a list shows at most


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


def _output(root: Path, tid: str, recs: list[dict[str, Any]], unit: str, item: Any, child: str | None,
            number: Any) -> str | None:
    """STD-B14, STD-B23, STD-B31: the logs command that prints this check's full output, or None when none is there or
    the folder the command reads could hold another check's output: an item's check (the logs verb reads no item's
    folder), or a unit name that a check of another scope (the parent or another child) shares."""
    if item is not None or any(r.get("kind") == "check" and r.get("unit") == unit and r.get("child") != child
                               for r in recs):
        return None
    _, task = split_thread(tid)
    base = run_dir(root, tid.partition("/")[0], task) / "checks" / unit
    if number is not None:
        folder = base / str(number)
        return f"tempergraph logs {tid} --kind check --session {unit}.{number}" \
            if folder.is_dir() and any(folder.iterdir()) else None
    held = sorted(f.name for f in base.iterdir() if f.is_dir() and any(f.rglob("*"))) if base.is_dir() else []
    if not held:
        return None
    return f"tempergraph logs {tid} --kind check --session {unit}" + (f".{held[0]}" if len(held) == 1 else "")


def _gate(g: Any) -> dict[str, Any] | None:
    """STD-B28: the gate record's verdict and the unit it routed to."""
    if not isinstance(g, Mapping) or not (g.get("verdict") or g.get("token")):
        return None
    return {"verdict": _text(g.get("verdict") or g.get("token")), "route": _text(g.get("route_target"))}


def _gate_check(root: Path, tid: str, recs: list[dict[str, Any]], scoped: list[dict[str, Any]], unit: str,
                item: str | None, child: str | None) -> dict[str, Any] | None:
    """STD-B23: the check of the unit's last visit when that visit has no attempt (a gate with no step, whose check
    record names no attempt); the attempt's number is not recorded."""
    entered = max((i for i, r in enumerate(scoped) if r.get("kind") == "unit_entered" and r.get("unit") == unit),
                  default=0)
    visit = [r for r in scoped[entered:] if r.get("unit") == unit and (item is None or r.get("item") == item)]
    for r in reversed(visit):
        if r.get("kind") == "check":
            g = next((x for x in reversed(visit) if x.get("kind") == "gate"), None)
            return {"number": None, "judge": None,
                    "check": {"result": r.get("result"), "environmental": r.get("environmental"),
                              "failed": [str(i) for i in r.get("failed") or []],
                              "evidence": _text(r.get("evidence")),
                              "output": _output(root, tid, recs, unit, item, child, None)},
                    "gate": _gate({"verdict": g.get("verdict"), "token": g.get("token"),
                                   "route_target": route_unit(g.get("route_target"))} if g else None),
                    "repeat_cause": None, "earlier": []}
    return None


def _judge(jdg: Mapping[str, Any]) -> dict[str, Any]:
    """STD-B15, STD-B32: the met count of the total; `unmet` holds no criterion marked N/A, which is counted apart."""
    rows = jdg.get("criteria") or []
    out: dict[str, Any] = {"met": jdg["met"], "total": jdg["total"],
                           "unmet": [{"id": c.get("id") if c.get("id") else c.get("n"), "status": c.get("status")}
                                     for c in rows if c.get("status") not in ("MET", "N/A")]}
    na = sum(1 for c in rows if c.get("status") == "N/A")
    if na:
        out["not_applicable"] = na
    return out


def _earlier(att: Mapping[str, Any], recs: list[dict[str, Any]], unit: str, child: str | None) -> dict[str, Any]:
    """STD-B29: one attempt before the newest, as one line's facts."""
    chk, jdg, g = att.get("check") or {}, att.get("judge") or {}, att.get("gate")
    number = att.get("attempt")
    return {"number": number, "check": chk.get("result"),
            "failed": _failed_ids(recs, unit, att.get("item"), number, child) if chk else [],
            "met": jdg.get("met") if "met" in jdg else None, "total": jdg.get("total") if "met" in jdg else None,
            "gate": (g or {}).get("verdict"), "route": (g or {}).get("route_target"),
            "repeat_cause": att.get("repeat_cause")}


def _attempt(root: Path, tid: str, recs: list[dict[str, Any]], spec: WorkflowSpec, unit: str, item: str | None,
             ) -> tuple[dict[str, Any] | None, int]:
    """STD-B13 to STD-B16, STD-B23, STD-B28, STD-B29, STD-B31, STD-B32: the newest attempt and the earlier ones it does not show."""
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
        return _gate_check(root, tid, recs, scoped, unit, item, child), 0
    number = att.get("attempt")
    g = att.get("gate")
    out: dict[str, Any] = {"number": number, "check": None, "judge": None,
                           "gate": _gate(g),
                           "repeat_cause": _text(att.get("repeat_cause")), "earlier": []}
    chk = att.get("check")
    if chk:
        out["check"] = {"result": chk.get("result"), "environmental": chk.get("environmental"),
                        "failed": _failed_ids(recs, unit, att.get("item"), number, child),
                        "evidence": _text(chk.get("evidence")),
                        "output": _output(root, tid, recs, unit, att.get("item"), child, number)}
    jdg = att.get("judge")
    if jdg and "met" in jdg:
        out["judge"] = _judge(jdg)
        if jdg.get("gap") is True and jdg.get("confidence_source") != "engine_placeholder":
            out["judge"]["gap_statement"] = _text(_gap_statement(recs, unit, att.get("item"), number, child))
    before = [] if fold._contest(unit) else [
        a for a in fold.units[unit]["visits"][-1]["attempts"] if a.get("item") == att.get("item")]
    at = next((i for i, a in enumerate(before) if a is att), None)
    before = before[:at] if at is not None else []
    out["earlier"] = [_earlier(a, recs, unit, child) for a in reversed(before)][:SHOWN["earlier"]]
    return out, max(0, len(before) - SHOWN["earlier"])


# -- the document ---------------------------------------------------------------------------------------------


def _unit_item(row: Mapping[str, Any], recs: list[dict[str, Any]], spec: WorkflowSpec, snap: Snapshot
               ) -> tuple[str | None, str | None]:
    """STD-B7: the unit (and the map's item) the thread stopped at; for a stopped thread the unit its checkpoint's
    stop names, whatever unit a later record names (a parallel block), and the newest record's only when it names none."""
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
    stopped = ((snap.values or {}).get("run") or {}).get("stopped") if state == "stopped" else None
    if isinstance(stopped, Mapping) and stopped.get("unit"):
        return str(stopped["unit"]), None
    fold = _Fold(spec.units)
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
    unit, item = _unit_item(row, recs, spec, snap)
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
    attempt, earlier_left = _attempt(root, tid, recs, spec, unit, item) if unit else (None, 0)
    fold = _Fold(spec.units)
    for r in recs:
        fold.feed(r)
    units, sessions, spent = _units(fold)
    events = [str(_text(narrate(r))) for r in recs[-SHOWN["events"]:]]
    for name, n in (("units", len(units) - SHOWN["units"]), ("events", len(recs) - len(events)),
                    ("earlier", earlier_left)):
        if n > 0:
            left_out[name] = n
    return {**base,
            "exit_code": code if isinstance(code, int) else None,
            "exit_reason": _text(ended.get("reason")),
            "unit": unit, "item": item, "runner_lost": lost,
            "hand_over": _hand_over(recs, tid, now) if lost else None,
            "pause": pause,
            "last_pause": None if row.get("state") == "paused" else _last_pause(recs),
            "attempt": attempt,
            "cost": {"reported": cost.get("reported"), "estimated": cost.get("estimated"),
                     "incomplete": cost.get("incomplete"), "sessions": sessions if recs else None},
            "units": units[:SHOWN["units"]],
            "budgets": _budget_list(spec, snap, fold, spent),
            "run": _run(row, recs, tid),
            "events": events,
            "resume": _resume(row, tid, unit), "left_out": left_out}


def _units(fold: _Fold) -> tuple[list[dict[str, Any]], int, float]:
    """STD-B26: each unit that ran a session with its cost and its session count, the largest cost first (a unit
    whose sessions reported no figure last, its cost not recorded); the run's session count; the figure spent."""
    out: list[dict[str, Any]] = []
    sessions = 0
    spent = 0.0
    for name, held in fold.units.items():
        ran = _sessions_of(held)
        if not ran:
            continue
        c = _unit_cost(ran)
        known = c["reported"] is not None or c["estimated"] is not None
        out.append({"unit": name, "cost": c["figure"] if known else None, "sessions": len(ran)})
        sessions += len(ran)
        spent += c["figure"]
    out.sort(key=lambda u: (u["cost"] is None, -(u["cost"] or 0.0)))
    return out, sessions, spent


def _budget_list(spec: WorkflowSpec, snap: Snapshot, fold: _Fold, spent: float) -> list[dict[str, Any]]:
    """STD-B26: each budget counter with what it used, its limit and the cause its record names; the run cost cap."""
    held = _budgets(spec, snap.values or {}, fold.budgets, spent)
    out = [{"name": name, "used": c.get("used"), "limit": c.get("limit"), "cause": _text(c.get("cause"))}
           for name, c in held["counters"].items()]
    cap = held["run_cost_cap"]
    if cap.get("limit") is not None:
        out.append({"name": "run_cost_cap", "used": round(spent, 6), "limit": cap["limit"], "cause": None})
    return out


def _run(row: Mapping[str, Any], recs: list[dict[str, Any]], tid: str) -> dict[str, Any]:
    """STD-B27: the engine version of the newest segment, its number, the newest record's sequence number and the
    command that prints the records from the first one the document shows."""
    started: Mapping[str, Any] = next((r for r in reversed(recs) if r.get("kind") == SEGMENT_STARTED), {})
    seq = recs[-1].get("seq") if recs else None
    first = recs[max(0, len(recs) - SHOWN["events"])].get("seq") if recs else None
    return {"engine": _text(started.get("engine_version") or row.get("engine")),
            "segment": started.get("segment") if isinstance(started.get("segment"), int) else None,
            "last_seq": seq if isinstance(seq, int) else None,
            "read_on": f"tempergraph events {tid} --since {max(0, first - 1)}" if isinstance(first, int) else None}


def _last_pause(recs: list[dict[str, Any]]) -> dict[str, Any] | None:
    """STD-B30: the unit, kind and reason of the last pause a decision answered; None when no pause was answered."""
    held: Mapping[str, Any] | None = None
    answered: Mapping[str, Any] | None = None
    for r in recs:
        if r.get("kind") == "pause":
            held = r
        elif r.get("kind") == "human" and held is not None:
            answered, held = held, None
    if answered is None:
        return None
    unit = answered.get("unit")
    if unit and answered.get("child"):
        unit = f"{answered['child']}/{unit}"
    return {"unit": _text(unit), "kind": _text(answered.get("pause_kind")), "reason": _text(answered.get("reason"))}


# -- the two forms and the size bound (STD-B18, STD-B21, STD-B22) ------------------------------------------------------

BOUND = 4000
LISTS = ("resume", "failed", "unmet", "blockers", "tool_access", "questions", "budgets", "units", "earlier",
         "events")  # the order of STD-B21
NOT_RECORDED = "not recorded"


def _holder(model: Mapping[str, Any], name: str) -> dict[str, Any] | None:
    """The dict that holds the list `name` in the model, or None when the model has no such place."""
    if name in ("resume", "budgets", "units", "events"):
        return model if isinstance(model, dict) else None
    attempt = model.get("attempt") or {}
    place = {"failed": attempt.get("check"), "unmet": attempt.get("judge"), "earlier": attempt}.get(
        name, model.get("pause"))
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
    if name == "budgets":
        return f"{item['name']}: {_shown(item['used'])} of {_shown(item['limit'])}, cause {_shown(item['cause'])}"
    if name == "units":
        return f"{item['unit']}: {_shown(item['cost'])} in {item['sessions']} sessions"
    if name == "earlier":
        failed = f" failed {', '.join(item['failed'])}" if item.get("failed") else ""
        judged = f"judged {item['met']} of {item['total']} met" if item.get("met") is not None else "nothing was judged"
        route = f" -> {item['route']}" if item.get("route") else ""
        cause = f", repeat cause {item['repeat_cause']}" if item.get("repeat_cause") else ""
        return (f"#{_shown(item['number'])}: check {_shown(item['check'])}{failed}; {judged}; "
                f"gate {_shown(item['gate'])}{route}{cause}")
    if name == "questions":
        choices = f" choices: {', '.join(str(c) for c in item['choices'])};" if item.get("choices") else ""
        default = f" default: {item['default']};" if item.get("default") is not None else ""
        return (f"{item['name']}: {item['text']};{choices}{default} "
                f"{'required' if item.get('required') else 'optional'}")
    return str(item)


def _shown(v: Any) -> str:
    return NOT_RECORDED if v is None else str(v)


def _lines(model: Mapping[str, Any]) -> list[str]:
    if model.get("state") == "unreadable":  # STD-B33
        return [f"{model['thread_id']} ({model['workflow']}) is unreadable ({model.get('error')}): no stop document"]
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

    def listed(title: str, name: str) -> list[str]:
        return [title, *(f"  {_item(name, i)}" for i in _items(model, name))] if _items(model, name) else []

    out = [f"thread: {model['thread_id']} ({model['workflow']})", f"state: {model['state']}",
           f"exit: {_shown(model.get('exit_code'))} reason: {_shown(model.get('exit_reason'))}"]
    stop = f"stopped at: {model['unit']}" + (f" item {model['item']}" if model.get("item") else "") \
        if model.get("unit") else "stopped at: no unit"
    out.append(stop)
    run = model.get("run") or {}
    out.append(f"engine: {_shown(run.get('engine'))}, segment {_shown(run.get('segment'))}, "
               f"last record {_shown(run.get('last_seq'))}")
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
    elif model.get("state") != "paused":
        last = model.get("last_pause")
        out.append("last answered pause: " + (f"{_shown(last.get('unit'))}, {_shown(last.get('kind'))}, reason "
                                              f"{_shown(last.get('reason'))}" if last else "none"))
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
            judge = attempt.get("judge")
            if judge is None:
                out.append("nothing was judged")
            else:
                na = f", {judge['not_applicable']} not applicable" if judge.get("not_applicable") else ""
                out.append(f"judged: {judge['met']} of {judge['total']} met{na}")
                out += listed("unmet criteria:", "unmet")
                if "gap_statement" in judge:
                    out.append(f"gap statement: {_shown(judge['gap_statement'])}")
            gate = attempt.get("gate")
            out.append("gate: " + (f"{_shown(gate.get('verdict'))}"
                                   + (f" -> {gate['route']}" if gate.get("route") else "") if gate else NOT_RECORDED)
                       + (f", repeat cause {attempt['repeat_cause']}" if attempt.get("repeat_cause") else ""))
            out += listed("earlier attempts of this visit:", "earlier")
    cost = model.get("cost") or {}
    out.append(f"cost: reported {_shown(cost.get('reported'))}, estimated {_shown(cost.get('estimated'))}, "
               f"incomplete {_shown(cost.get('incomplete'))}, sessions {_shown(cost.get('sessions'))}")
    out += listed("cost by unit:", "units") + listed("budgets:", "budgets")
    out += listed("last records:", "events")
    if run.get("read_on"):
        out.append(f"read on: {run['read_on']}")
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
    if out.get("state") == "running":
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
    row = status_row(root, spec, tid)
    snap = _snapshot(root, spec, tid)
    log = run_dir(root, spec.name, split_thread(tid)[1]) / "run.jsonl"
    try:
        recs = records(log) if log.exists() else []
    except Exception:  # noqa: BLE001 - STD-B19: an unreadable log leaves its facts not recorded
        recs = []
    return assemble(root, spec, tid, row, snap, recs, now or datetime.now(UTC))

