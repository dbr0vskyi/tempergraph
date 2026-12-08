"""The stop document (STD-B1 to STD-B32): why a thread is not running, what continues it and what the operator reports.

One document model of a thread, built read-only from three sources: the status row, the checkpoint's snapshot and the
run log. The log is folded with the detail document's `_Fold`, so the placement of a record on an attempt (RDD-B10),
a contest's pick (RDD-B20), a gate's verdict and repeat cause and a child's records (SWF-B8) are the detail document's.
Every text is scrubbed and clipped to 200 characters; a command is kept whole. A fact the run has not recorded is None,
never zero (STD-B19, CON-B1). Nothing is written and no process starts (STD-B3).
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
from tempergraph.observe.detail import _Fold, _snapshot, _usage_cost
from tempergraph.run.events import NARRATED, narrate, records, route_unit
from tempergraph.security.scrub import clip
from tempergraph.store.layout import run_dir

TEXT_CLIP = 200
SEGMENT_STARTED = "run_started"
SEGMENT_EXIT = "run_exit"
UNITS_SHOWN = 4  # STD-B17: the costliest units
EVENTS_SHOWN = 6  # STD-B28: the newest narrated records
EARLIER_SHOWN = 2  # STD-B30: the attempts before the newest one
NOT_APPLICABLE = "N/A"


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


class _StopFold(_Fold):
    """The detail document's fold; each check placed on an attempt also keeps the criterion ids its record names as
    failed (CHK-B26). The detail document itself is not changed."""

    def _on_check(self, r: Mapping[str, Any], unit: str | None) -> None:
        super()._on_check(r, unit)
        att = self._open(unit, r.get("item"), r.get("attempt")) if unit else None
        if att is not None and isinstance(att.get("check"), dict):
            att["check"]["failed"] = [str(i) for i in r.get("failed") or []]


def _visit_attempts(fold: _Fold, unit: str, item: str | None) -> list[dict[str, Any]]:
    held = fold.units.get(unit)
    if not held or not held["visits"]:
        return []
    attempts = [a for a in held["visits"][-1]["attempts"] if not a.get("skipped")]
    return [a for a in attempts if a.get("item") == item] if item is not None else attempts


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


def _gap_statement(recs: list[dict[str, Any]], unit: str, item: Any, number: Any, child: str | None) -> Any:
    """STD-B25: the statement of the newest `judgement` record of the attempt (None when it holds none)."""
    for r in reversed(recs):
        if r.get("kind") != "judgement" or r.get("unit") != unit or r.get("child") != child:
            continue
        if r.get("attempt") not in (number, None) or (item is not None and r.get("item") != item):
            continue
        return r.get("gap_statement")
    return None


def _mtime_after(folder: Path, since: Any) -> bool:
    """The folder holds a file written at or after `since` (a record's time): output of this attempt or visit, never
    a file an earlier one left under the same name."""
    files = [f for f in folder.rglob("*") if f.is_file()] if folder.is_dir() else []
    if not files:
        return False
    at = _when(since) if since else None
    return at is None or max(f.stat().st_mtime for f in files) >= at.timestamp()


def _own_folder(spec: WorkflowSpec, recs: list[dict[str, Any]], unit: str, child: str | None) -> bool:
    """STD-B14: the check folder `checks/<unit>` is the unit's alone. A child's unit writes its output under its own
    name in the parent's run folder (SWF-B8), so the folder is the child's only when no unit of the parent and no other
    child's unit has that name."""
    if child is None:
        return True
    if unit in spec.units:
        return False
    return not {r.get("child") for r in recs if r.get("unit") == unit} - {child}


def _output(root: Path, spec: WorkflowSpec, tid: str, recs: list[dict[str, Any]], unit: str, child: str | None,
            number: Any, since: Any) -> str | None:
    """STD-B14, STD-B23: the logs command that prints the check's full output; None when no output of this check is
    available. With no attempt number (a gate with no step), the newest numbered folder of the unit written during
    the visit."""
    if not _own_folder(spec, recs, unit, child):
        return None
    workflow, task = split_thread(tid)
    base = run_dir(root, workflow, task) / "checks" / unit
    if number is None:
        names = sorted((int(d.name) for d in base.iterdir() if d.is_dir() and d.name.isdigit()), reverse=True) \
            if base.is_dir() else []
        number = names[0] if names else None
    if number is None or not _mtime_after(base / str(number), since):
        return None
    return f"tempergraph logs {tid} --kind check --session {unit}.{number}"


def _check_of(chk: Mapping[str, Any], output: str | None) -> dict[str, Any]:
    return {"result": chk.get("result"), "environmental": chk.get("environmental"),
            "failed": [str(i) for i in chk.get("failed") or []], "evidence": _text(chk.get("evidence")),
            "output": output}


def _gate_of(g: Any) -> dict[str, Any] | None:
    """STD-B29: the gate verdict and where it routed."""
    if not isinstance(g, Mapping):
        return None
    return {"verdict": _text(g.get("verdict")), "route": _text(g.get("route_target"))}


def _repeat(verdict: Any, check: Mapping[str, Any] | None) -> str | None:
    """The repeat cause of a gate with no attempt, as RDD-B10 gives it on an attempt."""
    if verdict != "RETRY":
        return None
    return "check:FAIL" if (check or {}).get("result") == "FAIL" else "retry"


def _gate_check(root: Path, spec: WorkflowSpec, tid: str, recs: list[dict[str, Any]], scoped: list[dict[str, Any]],
                unit: str, item: str | None, child: str | None) -> dict[str, Any] | None:
    """STD-B23: the check of the unit's last visit when that visit has no attempt (a gate with no step, whose check
    record names no attempt); the attempt's number is not recorded."""
    entered = max((i for i, r in enumerate(scoped) if r.get("kind") == "unit_entered" and r.get("unit") == unit),
                  default=0)
    visit = scoped[entered:]
    since = scoped[entered].get("ts") if scoped and scoped[entered].get("kind") == "unit_entered" else None
    for r in reversed(visit):
        if r.get("kind") == "check" and r.get("unit") == unit and (item is None or r.get("item") == item):
            gate = next((g for g in reversed(visit) if g.get("kind") == "gate" and g.get("unit") == unit), None)
            check = _check_of(r, _output(root, spec, tid, recs, unit, child, None, since))
            verdict = (gate or {}).get("verdict") or (gate or {}).get("token")
            return {"number": None, "judge": None, "check": check,
                    "gate": _gate_of({"verdict": verdict, "route_target": route_unit((gate or {}).get("route_target"))})
                    if gate else None,
                    "repeat_cause": _repeat(verdict, check), "earlier": []}
    return None


def _judge_of(jdg: Any) -> dict[str, Any] | None:
    """STD-B15: met of total; the criteria not met, a criterion the judge marked N/A counted apart."""
    if not isinstance(jdg, Mapping) or "met" not in jdg:
        return None
    rows = jdg.get("criteria") or []
    out: dict[str, Any] = {"met": jdg["met"], "total": jdg["total"],
                           "unmet": [{"id": c.get("id") if c.get("id") else c.get("n"), "status": c.get("status")}
                                     for c in rows if c.get("status") not in ("MET", NOT_APPLICABLE)]}
    na = sum(1 for c in rows if c.get("status") == NOT_APPLICABLE)
    if na:
        out["not_applicable"] = na
    return out


def _earlier_line(a: Mapping[str, Any]) -> dict[str, Any]:
    """STD-B30: one earlier attempt: its check result and failed ids, the judge's met count, the gate verdict."""
    chk = a.get("check") or {}
    jdg = _judge_of(a.get("judge"))
    return {"number": a.get("attempt"), "check": chk.get("result"), "failed": [str(i) for i in chk.get("failed") or []],
            "met": (jdg or {}).get("met"), "total": (jdg or {}).get("total"),
            "gate": _text((a.get("gate") or {}).get("verdict"))}


def _attempt(root: Path, tid: str, recs: list[dict[str, Any]], spec: WorkflowSpec, unit: str, item: str | None,
             ) -> tuple[dict[str, Any] | None, int]:
    """STD-B13 to STD-B16, STD-B23, STD-B29, STD-B30: the newest attempt and the count of earlier ones not shown."""
    child: str | None = None
    if "/" in unit:  # SWF-B2, SWF-B8: a child's unit reads `<child path>/<child unit>`; its records carry `child`
        child, unit = unit.rsplit("/", 1)
        fold: _Fold = _StopFold({})
        scoped = [r for r in recs if r.get("child") == child]
    else:
        fold = _StopFold(spec.units)
        scoped = [r for r in recs if not r.get("child")]
    for r in scoped:
        fold.feed(r)
    att = _newest(fold, unit, item)
    if att is None:
        return _gate_check(root, spec, tid, recs, scoped, unit, item, child), 0
    number = att.get("attempt")
    out: dict[str, Any] = {"number": number, "check": None, "judge": _judge_of(att.get("judge"))}
    chk = att.get("check")
    if chk:
        out["check"] = _check_of(chk, _output(root, spec, tid, recs, unit, child, number, att.get("started_at")))
    if out["judge"] is not None and att["judge"].get("gap") is True \
            and att["judge"].get("confidence_source") != "engine_placeholder":
        out["judge"]["gap_statement"] = _text(_gap_statement(recs, unit, att.get("item"), number, child))
    out["gate"] = _gate_of(att.get("gate"))
    out["repeat_cause"] = _text(att.get("repeat_cause"))
    attempts = _visit_attempts(fold, unit, att.get("item") if item is not None else None)
    before = attempts[:next((i for i, a in enumerate(attempts) if a is att), 0)]
    out["earlier"] = [_earlier_line(a) for a in reversed(before[-EARLIER_SHOWN:])]  # newest first
    return out, max(0, len(before) - EARLIER_SHOWN)


# -- what the operator reports: budgets, cost by unit, the run's place, the last records, the last pause ----------------


def _where(r: Mapping[str, Any]) -> str | None:
    unit = r.get("unit")
    if not isinstance(unit, str) or not unit:
        return None
    return f"{r['child']}/{unit}" if r.get("child") else unit


def _budgets(spec: WorkflowSpec, snap: Snapshot, recs: list[dict[str, Any]], spent: float | None
             ) -> list[dict[str, Any]]:
    """STD-B26: each budget counter with a use, its limit and the cause its last `budget` record names (BUD-B8); the
    checkpoint's counter holds the use now; the run cost cap (BUD-B9) when the workflow sets one."""
    out: dict[str, dict[str, Any]] = {}
    for r in recs:
        if r.get("kind") == "budget" and r.get("counter"):
            name = ".".join(x for x in (_where(r), str(r["counter"]).replace(":", ".")) if x)
            out[name] = {"name": name, "used": r.get("used"), "limit": r.get("limit"), "cause": _text(r.get("cause"))}
    for unit, c in ((snap.values or {}).get("counters") or {}).items():
        u = spec.units.get(unit)
        if u is None or not isinstance(c, Mapping):
            continue
        held = [("retries", c["retries"], u.gate.retry_budget)] if "retries" in c else []
        held += [(f"loops.{t}", n, u.gate.loop_budget) for t, n in (c.get("loops") or {}).items()]
        for counter, used, limit in held:
            name = f"{unit}.{counter}"
            out[name] = {"name": name, "used": used, "limit": limit, "cause": (out.get(name) or {}).get("cause")}
    rows = [b for b in out.values() if b["used"] != 0]
    if spec.run_cost_cap_usd is not None:
        rows.append({"name": "run_cost_cap", "used": spent, "limit": spec.run_cost_cap_usd, "cause": None})
    return rows


def _unit_costs(recs: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """STD-B17: each unit's cost from its sessions' runs (the reported figure, else the estimate) and its session
    count, the largest first; a unit whose runs reported no figure has its cost not recorded."""
    held: dict[str, dict[str, Any]] = {}
    for r in recs:
        if r.get("kind") != "agent_run" or not _where(r):
            continue
        u = held.setdefault(str(_where(r)), {"unit": _where(r), "cost": None, "keys": set()})
        u["keys"].add(r.get("session_key"))
        rep, est = _usage_cost(r.get("usage"))
        figure = rep if rep is not None else est
        if figure is not None:
            u["cost"] = round((u["cost"] or 0.0) + figure, 6)
    rows = [{"unit": u["unit"], "cost": u["cost"], "sessions": len(u["keys"])} for u in held.values()]
    return sorted(rows, key=lambda u: (u["cost"] is None, -(u["cost"] or 0.0)))


def _run(row: Mapping[str, Any], recs: list[dict[str, Any]]) -> dict[str, Any]:
    """STD-B27: the engine version of the newest segment, the segment and the sequence number of the newest record."""
    start = next((r for r in reversed(recs) if r.get("kind") == SEGMENT_STARTED), None) or {}
    seqs = [r["seq"] for r in recs if isinstance(r.get("seq"), int)]
    return {"engine": _text(start.get("engine_version") or row.get("engine")),
            "segment": start.get("segment") if isinstance(start.get("segment"), int) else None,
            "last_seq": seqs[-1] if seqs else None}


def _events(tid: str, recs: list[dict[str, Any]]) -> tuple[list[str], str | None, int]:
    """STD-B28: the newest narrated records (newest first), the `events --since` command that prints the log from just
    before the first of them, and the count of narrated records not shown."""
    told = [r for r in recs if r.get("kind") in NARRATED and isinstance(r.get("seq"), int)]
    shown = told[-EVENTS_SHOWN:]
    first = shown[0] if shown else next((r for r in reversed(recs) if r.get("kind") == SEGMENT_STARTED), None)
    since = first.get("seq") if first else None
    cmd = f"tempergraph events {tid} --since {since - 1}" if isinstance(since, int) else None
    return [str(_text(narrate(r))) for r in reversed(shown)], cmd, len(told) - len(shown)


def _last_pause(recs: list[dict[str, Any]]) -> dict[str, Any] | None:
    """STD-B31: the unit, kind and reason of the last pause a decision answered; None when none was."""
    pending: Mapping[str, Any] | None = None
    last: Mapping[str, Any] | None = None
    for r in recs:
        if r.get("kind") == "pause":
            pending = r
        elif r.get("kind") == "human" and pending is not None:
            last, pending = pending, None
    if last is None:
        return None
    return {"unit": _text(_where(last)), "kind": _text(last.get("pause_kind")), "reason": _text(last.get("reason"))}


# -- the document ---------------------------------------------------------------------------------------------


def _unit_item(row: Mapping[str, Any], snap: Snapshot, recs: list[dict[str, Any]], spec: WorkflowSpec
               ) -> tuple[str | None, str | None]:
    """STD-B7: the unit (and the map's item) the thread stopped at; for a stopped thread the one its checkpoint's stop
    names, which a later record of a parallel block may not."""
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
    stopped = ((snap.values or {}).get("run") or {}).get("stopped") or {}
    if state == "stopped" and isinstance(stopped, Mapping) and stopped.get("unit"):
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
    raw_counted = cost.get("counters")
    sessions = raw_counted.get("sessions") if isinstance(raw_counted, Mapping) else None
    code = ended.get("exit_code")
    attempt, earlier_left_out = _attempt(root, tid, recs, spec, unit, item) if unit else (None, 0)
    units = _unit_costs(recs)
    spent = round(sum(u["cost"] for u in units if u["cost"] is not None), 6) if units else None
    events, since, events_left_out = _events(tid, recs)
    for name, n in (("units", len(units) - UNITS_SHOWN), ("earlier", earlier_left_out), ("events", events_left_out)):
        if n > 0:
            left_out[name] = n
    return {**base,
            "exit_code": code if isinstance(code, int) else None,
            "exit_reason": _text(ended.get("reason")),
            "unit": unit, "item": item, "runner_lost": lost,
            "hand_over": _hand_over(recs, tid, now) if lost else None,
            "pause": pause,
            "attempt": attempt,
            "cost": {"reported": cost.get("reported"), "estimated": cost.get("estimated"),
                     "incomplete": cost.get("incomplete"), "sessions": sessions if isinstance(sessions, int) else None},
            "resume": _resume(row, tid, unit), "left_out": left_out,
            "run": _run(row, recs),
            "budgets": _budgets(spec, snap, recs, spent),
            "units": units[:UNITS_SHOWN],
            "events": events, "events_since": since,
            "last_pause": _last_pause(recs)}


# -- the two forms and the size bound (STD-B18, STD-B21, STD-B22) ------------------------------------------------------

BOUND = 4000
LISTS = ("resume", "failed", "unmet", "blockers", "tool_access", "questions", "budgets", "units", "earlier",
         "events")  # the order of STD-B21
TOP_LISTS = frozenset({"resume", "budgets", "units", "events"})  # the lists the document itself holds
NOT_RECORDED = "not recorded"


def _holder(model: Mapping[str, Any], name: str) -> dict[str, Any] | None:
    """The dict that holds the list `name` in the model, or None when the model has no such place."""
    if name in TOP_LISTS:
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
    if name == "budgets":
        return f"{item['name']}: {_shown(item['used'])} of {_shown(item['limit'])}, cause {_shown(item['cause'])}"
    if name == "units":
        return f"{item['unit']}: {_shown(item['cost'])} USD, {item['sessions']} sessions"
    if name == "earlier":
        failed = f" failed {', '.join(item['failed'])}" if item["failed"] else ""
        judged = f"judged {item['met']} of {item['total']} met" if item["met"] is not None else "nothing was judged"
        return (f"attempt {_shown(item['number'])}: check {_shown(item['check'])}{failed}; {judged}; "
                f"gate {_shown(item['gate'])}")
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

    def listed(title: str, name: str) -> list[str]:
        return [title, *(f"  {_item(name, i)}" for i in _items(model, name))] if _items(model, name) else []

    if model.get("state") == "unreadable":
        return [f"{model['thread_id']} ({model['workflow']}) is unreadable: {model.get('error')}: no stop document"]
    run = model.get("run") or {}
    out = [f"thread: {model['thread_id']} ({model['workflow']})", f"state: {model['state']}",
           f"exit: {_shown(model.get('exit_code'))} reason: {_shown(model.get('exit_reason'))}",
           f"run: engine {_shown(run.get('engine'))}, segment {_shown(run.get('segment'))}, "
           f"newest record {_shown(run.get('last_seq'))}"]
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
    if "last_pause" in model:
        last = model.get("last_pause")
        out.append("last answered pause: " + (f"{_shown(last.get('unit'))}, kind {_shown(last.get('kind'))}, "
                                              f"reason {_shown(last.get('reason'))}" if last else "none"))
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
                out.append(f"output: {check['output']}" if check.get("output") else "output: none available")
            judge = attempt.get("judge")
            if judge is None:
                out.append("nothing was judged")
            else:
                na = f", {judge['not_applicable']} not applicable" if judge.get("not_applicable") else ""
                out.append(f"judged: {judge['met']} of {judge['total']} met{na}")
                out += listed("unmet criteria:", "unmet")
                if "gap_statement" in judge:
                    out.append(f"gap statement: {_shown(judge['gap_statement'])}")
            if "gate" in attempt:
                gate = attempt.get("gate")
                cause = f"; repeat cause {attempt['repeat_cause']}" if attempt.get("repeat_cause") else ""
                out.append(f"gate: {_shown(gate.get('verdict'))}, routed to {_shown(gate.get('route'))}{cause}"
                           if gate else "gate: not recorded")
                out += listed("earlier attempts of the visit, newest first:", "earlier")
    if "budgets" in model:
        out += listed("budgets used:", "budgets") or ["budgets used: none"]
    cost = model.get("cost") or {}
    out.append(f"cost: reported {_shown(cost.get('reported'))}, estimated {_shown(cost.get('estimated'))}, "
               f"incomplete {_shown(cost.get('incomplete'))}"
               + (f", sessions {_shown(cost.get('sessions'))}" if "sessions" in cost else ""))
    if "units" in model:
        out += listed("cost by unit, largest first:", "units") or ["cost by unit: not recorded"]
    if "events" in model:
        out += listed("last records, newest first:", "events") or ["last records: none"]
        out.append(f"read on with: {_shown(model.get('events_since'))}")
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
    except Exception as exc:  # noqa: BLE001 - STD-B32: a checkpoint that cannot be read is reported as `status` does
        return {"thread_id": tid, "workflow": spec.name, "state": "unreadable", "error": type(exc).__name__}
    log = run_dir(root, spec.name, split_thread(tid)[1]) / "run.jsonl"
    try:
        recs = records(log) if log.exists() else []
    except Exception:  # noqa: BLE001 - STD-B19: an unreadable log leaves its facts not recorded
        recs = []
    return assemble(root, spec, tid, row, snap, recs, now or datetime.now(UTC))

