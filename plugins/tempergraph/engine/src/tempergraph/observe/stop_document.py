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
from collections.abc import Mapping, Sequence
from datetime import UTC, datetime, timedelta
from pathlib import Path
from typing import Any

from tempergraph.contracts import WorkflowSpec
from tempergraph.durability.checkpoint import Snapshot
from tempergraph.durability.status import row as status_row
from tempergraph.durability.status import split_thread
from tempergraph.improve import params
from tempergraph.improve.judgement_files import paused_grades
from tempergraph.observe.detail import _fill_answered, _Fold, _sessions_of, _snapshot, _unit_cost, map_list
from tempergraph.ruling_words import RULING_WORDS, continuation_command
from tempergraph.run.events import NARRATED, narrate, records
from tempergraph.security.scrub import clip, scrub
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


def _hand_over(root: Path, recs: list[dict[str, Any]], tid: str, now: datetime) -> str | None:
    """STD-B5, LRH-B5: `handover`, when the newest record is inside the window (IMD-B23) and the ledger holds no
    `runner_lost` row for the newest segment."""
    newest = _when(recs[-1].get("ts")) if recs else None
    days = float(params.value("lost_runner.window_days"))
    if newest is None or now - newest > timedelta(days=days):
        return None
    start = max((i for i, r in enumerate(recs) if r.get("kind") == SEGMENT_STARTED), default=None)
    if start is not None:
        from tempergraph.improve import lost
        from tempergraph.run import runner

        try:
            if lost._recorded(runner.ledger_rows(root), tid, recs[start]):
                return None
        except Exception:  # noqa: BLE001 - an unreadable ledger leaves the segment unrecorded for this read
            pass
    return f"tempergraph handover {tid}"


# -- the pause ----------------------------------------------------------------------------------------------


def _gate_unit(node: str) -> str:
    """The unit a pending gate names for an interrupt's node, as the status row names it."""
    return node.rsplit(".", 1)[0] if node.endswith(".human") else node


def _payload(snap: Snapshot, first: Mapping[str, Any], rec: Mapping[str, Any] | None) -> dict[str, Any]:
    """RDD-B23: the pause's facts from the first source that holds it, never merged: the pending payload, the
    checkpoint's pause entry, the last `pause` record, the status row's pending gate."""
    if snap.interrupts:  # the interrupt of this gate: the pending gates are read from the same list (MAP-B21)
        _, payload = next(((n, p) for n, p in snap.interrupts if _gate_unit(n) == first.get("unit")),
                          snap.interrupts[0])
        return dict(payload) if isinstance(payload, Mapping) else {}
    held = (snap.values or {}).get("pause") or {}
    entry = held.get(first.get("unit")) if first.get("unit") else next((v for v in held.values() if v), None)
    if isinstance(entry, Mapping) and entry:
        return dict(entry)
    if rec:
        return {"kind": rec.get("pause_kind"), "reason": rec.get("reason"), "decisions": rec.get("decisions"),
                **{k: rec[k] for k in ("tool_access", "guard", "block_repeat", "cannot_be_met") if rec.get(k)}}
    return {"kind": first.get("kind")}


def _finding_line(n: int, b: Mapping[str, Any], *, whole: bool = False) -> str:
    from tempergraph.run.gate import _finding_line as line

    if whole:  # SDF-B5: scrubbed and not clipped
        return f"{n}. {scrub(' '.join(line(dict(b)).split()))}"
    return f"{n}. {clip(line(dict(b)), TEXT_CLIP)}"


def _answered_names(root: Path | None, tid: str, unit: Any) -> set[str]:
    """The names an accepted resume answered, from the unit's answers file (names only, never values)."""
    if root is None or not unit:
        return set()
    from tempergraph.run import asking

    try:
        folder = run_dir(root, tid.partition("/")[0], split_thread(tid)[1])
        return {str(k) for k in asking.load(asking.answers_path(folder, str(unit).split(".", 1)[0]))}
    except Exception:  # noqa: BLE001 - an unreadable answers file marks nothing answered
        return set()


def _visit_number(v: Any) -> Any:
    """A visit of a `block_repeat` entry as its number (the payload gives `{visit, cost, ...}`, a record may give a number)."""
    n = v.get("visit") if isinstance(v, Mapping) else v
    return n if isinstance(n, int) else None


def _whole(v: Any) -> str | None:
    """SDF-B8: scrubbed and not clipped, None when empty."""
    return scrub(str(v)) if v not in (None, "") else None


def _pause(first: Mapping[str, Any], snap: Snapshot, rec: Mapping[str, Any] | None, *, full: bool = False,
           root: Path | None = None, tid: str = "",
           recs: Sequence[Mapping[str, Any]] = ()) -> tuple[dict[str, Any], int]:
    """STD-B8 to STD-B12: the pause block of the first pending gate and the blockers the gate itself left out. With
    `full` (SDF-B5, SDF-B8) every blocker and every question is whole."""
    p = _payload(snap, first, rec)
    kind = p.get("kind") or first.get("kind")
    reason = p.get("reason") or ("breakpoint" if kind == "breakpoint" else None)
    decisions = [str(d) for d in p.get("decisions") or []]
    if not decisions and kind == "breakpoint":
        decisions = ["proceed", "stop"]
    out: dict[str, Any] = {"kind": _text(kind), "reason": _text(reason), "decisions": decisions}
    blockers = [b for b in p.get("blockers") or [] if isinstance(b, Mapping)]
    if blockers:
        out["blockers"] = [_finding_line(n, b, whole=full) for n, b in enumerate(blockers, 1)]
    if reason == "unread_place":  # JUO-B10: the question and, for each blocker, the files the judge did not open
        out["question"] = _text(p.get("question"))
        out["not_opened"] = [{"criterion": _text(e.get("criterion")), "files": [_text(f) for f in e.get("files") or []]}
                             for e in p.get("not_opened") or [] if isinstance(e, Mapping)]
    if reason == "block_repeat":  # RBP-B6: each repeating criterion, the numbers of its visits and their total cost
        out["block_repeat"] = [
            {"criterion": _text(e.get("criterion")), "visits": [_visit_number(v) for v in e.get("visits") or []],
             "cost": e.get("cost") if isinstance(e.get("cost"), int | float) else None}
            for e in p.get("block_repeat") or [] if isinstance(e, Mapping)]
    if reason == "cannot_be_met":  # CNM-B6: the question and each statement with its criterion and fact
        out["question"] = _text(p.get("question"))
        out["cannot_be_met"] = [{"criterion": _text(e.get("criterion")), "fact": _text(e.get("fact")),
                                 "source": _text(e.get("source"))}
                                for e in p.get("cannot_be_met") or [] if isinstance(e, Mapping)]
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
    if full:
        names = _answered_names(root, tid, first.get("unit"))
        unit = first.get("unit") or p.get("unit")
        kept = paused_grades(recs, run_dir(root, tid.partition("/")[0], split_thread(tid)[1]) / "evidence"
                             / "judgements", unit, p.get("item") or first.get("item")) if root is not None and unit else []
        if kept:  # SDF-B12: each grade not met, whole and scrubbed, with the words for a text left out
            out["grades"] = [
                scrub(f"{n}. [{g['criterion']}] ({g['severity']}) {g['status']}{' replaced' if g.get('replaced') else ''}: "
                      f"evidence: {' '.join(str(g['evidence']).split())}; place: {' '.join(str(g['place']).split())}; "
                      f"fix: {' '.join(str(g['fix']).split())}") for n, g in enumerate(kept, 1)]
        asked = [q for q in p.get("questions") or [] if isinstance(q, Mapping)]
        if asked:
            out["questions"] = [{"name": _whole(q.get("name")), "kind": _whole(q.get("kind")),
                                 "text": _whole(q.get("text")),
                                 "choices": [_whole(c) for c in q.get("choices") or []],
                                 "default": _whole(q.get("default")), "required": bool(q.get("required", True)),
                                 "answered": bool(q.get("answered")) or str(q.get("name")) in names}
                                for q in asked]
        return out, int(p.get("blockers_left_out") or 0)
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


COMMAND_STATES = ("run", "reused", "killed", "not_started")


def _command_counts(commands: Any) -> dict[str, int] | None:
    """STD-B28: a check's commands as counts by state; None when the record lists none."""
    if not isinstance(commands, list) or not commands:
        return None
    states = [c.get("state") for c in commands if isinstance(c, dict)]
    return {"count": len(commands), **{s: states.count(s) for s in COMMAND_STATES}}


def _outside_calls(commands: Any) -> list[dict[str, Any]]:
    """ORD-B4: one entry for each command of a check that names an outside source, with its closed word."""
    if not isinstance(commands, list):
        return []
    return [{"prefix": c.get("prefix"), "source": c["source"], "outside_result": c.get("outside_result")}
            for c in commands if isinstance(c, dict) and c.get("source")]


def _gate_check(root: Path, tid: str, recs: list[dict[str, Any]], scoped: list[dict[str, Any]], unit: str,
                item: str | None, child: str | None) -> dict[str, Any] | None:
    """STD-B23: the check of the unit's last visit when that visit has no attempt (a gate with no step, whose check
    record names no attempt); the attempt's number is not recorded, and the logs command is that of the check's first
    folder when the check ran a command."""
    entered = max((i for i, r in enumerate(scoped) if r.get("kind") == "unit_entered" and r.get("unit") == unit),
                  default=0)
    for r in reversed(scoped[entered:]):
        if r.get("kind") == "check" and r.get("unit") == unit and (item is None or r.get("item") == item):
            check = {"result": r.get("result"), "environmental": r.get("environmental"),
                     "failed": [str(i) for i in r.get("failed") or []],
                     "evidence": _text(r.get("evidence")),
                     "output": _check_output(root, tid, recs, unit, 1, child)}
            counts = _command_counts(r.get("commands"))
            if counts:
                check["commands"] = counts
            if _outside_calls(r.get("commands")):
                check["outside"] = _outside_calls(r.get("commands"))
            return {"number": None, "judge": None, "gate": None, "repeat_cause": None, "earlier": [], "check": check}
    return None


def _earlier(fold: _Fold, unit: str, att: dict[str, Any], recs: list[dict[str, Any]], child: str | None
             ) -> tuple[list[dict[str, Any]], int]:
    """SDH-B3: the two attempts directly before the newest in its visit and slot (a skipped contest slot left out),
    newest first, one entry each, and how many older ones there are."""
    held = fold.units.get(unit)
    if not held or not held["visits"]:
        return [], 0
    same = [a for a in held["visits"][-1]["attempts"] if not a.get("skipped") and a.get("item") == att.get("item")]
    at = next((i for i, a in enumerate(same) if a is att), None)
    if at is None:
        return [], 0
    before = same[:at]
    entries = []
    for a in reversed(before[-2:]):
        chk, jdg, gate = a.get("check"), a.get("judge"), a.get("gate")
        judged = bool(jdg) and "met" in jdg
        entries.append({"number": a.get("attempt"), "check": chk.get("result") if chk else None,
                        "failed": _failed_ids(recs, unit, a.get("item"), a.get("attempt"), child) if chk else None,
                        "met": jdg["met"] if judged else None, "total": jdg["total"] if judged else None,
                        "gate": gate.get("verdict") if gate else None})
    return entries, max(0, len(before) - 2)


def _attempt(root: Path, tid: str, recs: list[dict[str, Any]], spec: WorkflowSpec, unit: str, item: str | None,
             ) -> tuple[dict[str, Any] | None, int]:
    """The newest attempt of the unit and the number of attempts before it that the document does not list."""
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
    gate = att.get("gate")
    earlier, older = _earlier(fold, unit, att, recs, child)
    out: dict[str, Any] = {"number": number, "check": None, "judge": None,
                           "gate": ({"verdict": gate.get("verdict"), "route_target": gate.get("route_target")}
                                    if gate else None),
                           "repeat_cause": att.get("repeat_cause") if gate else None, "earlier": earlier}
    chk = att.get("check")
    if chk:
        out["check"] = {"result": chk.get("result"), "environmental": chk.get("environmental"),
                        "failed": _failed_ids(recs, unit, att.get("item"), number, child),
                        "evidence": _text(chk.get("evidence")),
                        "output": _check_output(root, tid, recs, unit, number, child)}
        counts = _command_counts(chk.get("commands"))
        if counts:
            out["check"]["commands"] = counts
        if _outside_calls(chk.get("commands")):
            out["check"]["outside"] = _outside_calls(chk.get("commands"))
    jdg = att.get("judge")
    if jdg and "met" in jdg:
        graded = jdg.get("criteria") or []
        out["judge"] = {"met": jdg["met"], "total": jdg["total"],  # STD-B15: N/A is counted apart, never listed
                        "not_applicable": sum(1 for c in graded if c.get("status") == "N/A"),
                        "unmet": [{"id": c.get("id") if c.get("id") else c.get("n"), "status": c.get("status")}
                                  for c in graded if c.get("status") not in ("MET", "N/A")]}
        if jdg.get("gap") is True and jdg.get("confidence_source") != "engine_placeholder":
            out["judge"]["gap_statement"] = _text(_gap_statement(recs, unit, att.get("item"), number, child))
    return out, older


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


EVENTS_SHOWN = 6
UNITS_SHOWN = 4


def _budgets(spec: WorkflowSpec, snap: Snapshot, recorded: Mapping[str, Mapping[str, Any]]) -> list[dict[str, Any]]:
    """SDR-B1: each counter charged above 0, once, in the order the workflow declares its units: the checkpoint's
    counters with their limits, then the `budget` records (`<unit>.loops:<target>` is `<unit>.loops.<target>`), which
    give the cause and any counter the checkpoint lacks."""
    counters = (snap.values or {}).get("counters") or {}
    held: dict[str, tuple[str, dict[str, Any]]] = {}
    for unit, u in spec.units.items():
        c = counters.get(unit) or {}
        gate = getattr(u, "gate", None)
        if "retries" in c:
            held[f"{unit}.retries"] = (unit, {"used": c.get("retries"), "limit": getattr(gate, "retry_budget", None),
                                              "cause": None})
        for target, used in (c.get("loops") or {}).items():
            held[f"{unit}.loops.{target}"] = (unit, {"used": used, "limit": getattr(gate, "loop_budget", None),
                                                    "cause": None})
    for raw, r in recorded.items():
        name = raw.replace(".loops:", ".loops.", 1)
        entry = dict(held[name][1]) if name in held else {"used": None, "limit": None, "cause": None}
        entry.update({k: r[k] for k in ("used", "limit", "cause") if r.get(k) is not None})
        held[name] = (raw.split(".", 1)[0], entry)
    order = {u: i for i, u in enumerate(spec.units)}
    charged = [(unit, name, e) for name, (unit, e) in held.items() if isinstance(e["used"], int) and e["used"] > 0]
    charged.sort(key=lambda t: order.get(t[0], len(order)))
    return [{"name": name, "used": e["used"], "limit": e["limit"], "cause": _text(e["cause"])} for _, name, e in charged]


def _unit_costs(spec: WorkflowSpec, fold: _Fold) -> tuple[list[dict[str, Any]], int]:
    """SDR-B2: the four costliest units that ran a session, largest first, and how many others ran one."""
    ran: list[dict[str, Any]] = []
    for name in [*spec.units, *(n for n in fold.units if n not in spec.units)]:
        sessions = _sessions_of(fold.units[name]) if name in fold.units else []
        if sessions:
            cost = _unit_cost(sessions)
            ran.append({"name": name, "figure": cost["figure"], "completeness": cost["completeness"]})
    ran.sort(key=lambda e: -e["figure"])  # a stable sort: equal figures stay in the order the workflow declares
    return ran[:UNITS_SHOWN], max(0, len(ran) - UNITS_SHOWN)


def _events(recs: list[dict[str, Any]], tid: str) -> tuple[list[str], str | None]:
    """SDR-B6, SDR-B7: the last six narrated records newest first, and the command that prints the oldest of them first."""
    last = [r for r in recs if r.get("kind") in NARRATED and isinstance(r.get("seq"), int)][-EVENTS_SHOWN:]
    if not last:
        return [], None
    lines = [str(_text(narrate(r))) for r in reversed(last)]
    return lines, f"tempergraph events {tid} --since {int(last[0]['seq']) - 1}"


def _pause_rec(recs: list[dict[str, Any]], gate: Mapping[str, Any]) -> dict[str, Any] | None:
    """The newest `pause` record of this gate's unit and item that no `human` record has answered since (RDD-B23)."""
    base = str(gate.get("unit") or "").split(".", 1)[0]
    found = None
    for r in recs:
        if r.get("kind") == "pause" and (not gate or (str(r.get("unit")) in (base, str(gate.get("unit")))
                                                       and r.get("item") == gate.get("item"))):
            found = r
        elif r.get("kind") == "human" and (not gate or (str(r.get("unit")) in (base, str(gate.get("unit")))
                                                         and r.get("item") == gate.get("item"))):
            found = None
    return found


def _last_pause(recs: list[dict[str, Any]]) -> dict[str, Any] | None:
    """SDR-B8: the pause the newest `human` record answered, paired with the newest earlier pause of its unit (and
    child); a child's unit reads `<child>/<unit>`."""
    pending: dict[tuple[Any, Any], dict[str, Any]] = {}
    answered: dict[str, Any] | None = None
    for r in recs:
        key = (r.get("child"), r.get("unit"))
        if r.get("kind") == "pause":
            pending[key] = r
        elif r.get("kind") == "human" and key in pending:
            answered = pending.pop(key)
    if answered is None:
        return None
    unit, child = answered.get("unit"), answered.get("child")
    return {"unit": f"{child}/{unit}" if child else unit, "item": answered.get("item"),
            "kind": _text(answered.get("pause_kind") or answered.get("session_kind")),
            "reason": _text(answered.get("reason"))}


def _answered_pause(fold: _Fold, root: Path, spec: WorkflowSpec, tid: str, unit: Any) -> dict[str, Any] | None:
    """SDF-B6: the last answered pause of the unit, its blockers whole as the detail document's history holds them
    (None when the payload cannot be read). The history is read once, only when the log shows an answered pause."""
    if not unit or not fold.answered.get(str(unit)):
        return None
    _fill_answered(fold, root, spec, tid, split_thread(tid)[1], str(unit), whole=True)
    held = fold.answered[str(unit)][-1]
    blockers = held.get("blockers")
    return {"unit": str(unit), "item": held.get("item"), "kind": _text(held.get("kind")),
            "reason": held.get("reason"),
            "blockers": None if blockers is None else
            [_finding_line(n, b, whole=True) for n, b in enumerate(blockers, 1)]}


def _statement(snap: Snapshot, unit: str | None, item: str | None, attempt: Mapping[str, Any] | None,
               pause: Mapping[str, Any] | None) -> dict[str, Any] | None:
    """SDF-B7, SDF-B11: the step's own words of the newest attempt that ended with a blocked line or a claim, from the
    attempt record in the checkpoint (already scrubbed and cut at 8,000 characters); None for another stop."""
    if not unit:
        return None
    child = "/" in unit
    held = ((snap.values or {}).get("attempts") or {}).get(f"{unit}.{item}" if item else unit)
    held = held if isinstance(held, Mapping) and not child else {}
    claim = held.get("upstream")
    blocked = str(held.get("blocked") or "")
    reason = (pause or {}).get("reason")
    if not (blocked or claim or reason in ("blocked", "upstream")):
        return None
    number = (attempt or {}).get("number")
    mine = held.get("attempt") is not None and held.get("attempt") == number and (held.get("item") or None) == item
    text = " ".join(str(held.get("text") or "").split()) if mine else ""
    claimed = None
    if isinstance(claim, list | tuple) and claim:
        claimed = str(claim[0])
    elif blocked.startswith("upstream claim on ") and ":" in blocked:
        claimed = blocked[len("upstream claim on "):].split(":", 1)[0].strip() or None
    return {"source": "step", "unit": unit, "attempt": number, "text": scrub(text) if text else None,
            "claimed_unit": claimed}


def assemble(root: Path, spec: WorkflowSpec, tid: str, row: Mapping[str, Any], snap: Snapshot,
             recs: list[dict[str, Any]] | None, now: datetime, *, full: bool = False) -> dict[str, Any]:
    """The document model from the three sources taken as values; `recs` is None when the run log cannot be read.
    With `full` (SDF-B1) the pause's blockers and questions are whole."""
    base = {"thread_id": tid, "workflow": spec.name, "state": row.get("state")}
    if row.get("state") == "running":  # STD-B2: no pause, check or judgement fact
        waits = row.get("turn_wait")  # STD-B24: a running thread that waits for the machine's turn says so
        if isinstance(waits, Mapping):
            keys = ("prefix", "cwd", "since")
            extra = tuple(k for k in ("place", "ahead", "holder", "holder_prefix", "holder_no_live_command")
                          if k in waits)
            return {**base, "turn_wait": {k: waits.get(k) for k in (*keys, *extra)}}
        return base
    readable = recs is not None
    recs = list(recs or [])
    fold = _Fold(spec.units)  # the main thread's records; a child's are read by `_attempt` with its own fold
    for r in recs:
        if not r.get("child"):
            fold.feed(r)
    _, found = _segment(recs)
    ended: Mapping[str, Any] = found or {}
    lost = _lost(recs, bool(row.get("alive")))
    unit, item = _unit_item(row, snap, recs, spec)
    pause: dict[str, Any] | None = None
    left_out: dict[str, int] = {}
    gates = row.get("pending_gates") or []
    others: list[dict[str, Any]] = []
    if row.get("state") == "paused":
        pause, gate_left_out = _pause(gates[0] if gates else {}, snap, _pause_rec(recs, gates[0] if gates else {}),
                                      full=full, root=root, tid=tid, recs=recs)
        if gate_left_out:
            left_out["blockers"] = gate_left_out
        for g in gates[1:]:  # MAP-B21: every other pending gate, with its own blockers and its own command
            more, cut = _pause(g, snap, _pause_rec(recs, g), full=full, root=root, tid=tid)
            others.append({"unit": g.get("unit"), "item": g.get("item"), "kind": more.get("kind"),
                           "reason": more.get("reason"),
                           "blockers": more.get("blockers") or [], "resume": g.get("resume")})
            if cut:
                left_out["blockers"] = left_out.get("blockers", 0) + cut
    last_pause = _last_pause(recs) if row.get("state") != "paused" else None
    whole: dict[str, Any] = {}
    if full and row.get("state") != "paused":  # SDF-B6: the newest answered pause of the unit the stop names
        answered = _answered_pause(fold, root, spec, tid, unit or (last_pause or {}).get("unit"))
        if answered is not None:
            whole["answered_pause"] = answered
    raw_cost = row.get("cost")
    cost: Mapping[str, Any] = raw_cost if isinstance(raw_cost, Mapping) else {}
    code = ended.get("exit_code")
    attempt, older = _attempt(root, tid, recs, spec, unit, item) if unit else (None, 0)
    if full:  # SDF-B7: the step's statement of a blocked or claimed attempt
        said = _statement(snap, unit, item, attempt, pause)
        if said is not None:
            whole["statement"] = said
    if older:
        left_out["earlier"] = older
    units, more_units = _unit_costs(spec, fold) if readable else (None, 0)
    if more_units:
        left_out["units"] = more_units
    events, events_command = _events(recs, tid) if readable else (None, None)
    counters = cost.get("counters")
    listed = {"map_list": map_list(spec, unit, recs)} if ended.get("reason") == "map" else {}  # STD-B29
    if listed.get("map_list") is None:
        listed = {}
    return {**base, **listed,
            "workflow_version": row.get("workflow_version"),
            "registered_version": row.get("registered_version"),
            "exit_code": code if isinstance(code, int) else None,
            "exit_reason": _text(ended.get("reason")),
            "unit": unit, "item": item, "runner_lost": lost,
            "hand_over": _hand_over(root, recs, tid, now) if lost else None,
            "pause": pause,
            **({"also_pending": others} if others else {}),
            "last_pause": last_pause,
            **whole,
            "attempt": attempt,
            "cost": {"reported": cost.get("reported"), "estimated": cost.get("estimated"),
                     "incomplete": cost.get("incomplete"),
                     "sessions": counters.get("sessions") if isinstance(counters, Mapping) else None},
            "budgets": _budgets(spec, snap, fold.budgets),
            "units": units,
            "run": {"engine": row.get("engine"),
                    "segment": (fold.segment_start or {}).get("segment") if readable else None,
                    "last_seq": recs[-1].get("seq") if recs else None},
            "events": events, "events_command": events_command,
            "resume": _resume(row, tid, unit),
            "continue_with": continuation_command(tid),  # RCW-B5, RCW-B6: every state that reaches here can be continued
            **({"ruling_words": RULING_WORDS} if row.get("state") == "paused" else {}),  # RCW-B3
            "left_out": left_out}


# -- the two forms and the size bound (STD-B18, STD-B21, STD-B22) ------------------------------------------------------

BOUND = 4000
LISTS = ("resume", "failed", "unmet", "blockers", "tool_access", "questions", "block_repeat", "cannot_be_met",
         "also_pending", "budgets", "earlier", "units", "events")  # the order of STD-B21
COUNTED = LISTS  # every name `left_out` may hold, in that order
NOT_RECORDED = "not recorded"


def _holder(model: Mapping[str, Any], name: str) -> dict[str, Any] | None:
    """The dict that holds the list `name` in the model, or None when the model has no such place."""
    if name in ("resume", "also_pending", "budgets", "units", "events"):
        return model if isinstance(model, dict) else None
    attempt = model.get("attempt") or {}
    place = {"failed": attempt.get("check"), "unmet": attempt.get("judge"),
             "earlier": attempt}.get(name, model.get("pause"))
    return place if isinstance(place, dict) else None


def _items(model: Mapping[str, Any], name: str) -> list[Any]:
    held = _holder(model, name)
    return held[name] if held is not None and isinstance(held.get(name), list) else []


def _item(name: str, item: Any) -> str:
    """One item of a list as the text form prints it (one line)."""
    if name == "unmet":
        return f"{item['id']} {item['status']}"
    if name == "budgets":
        return f"{item['name']}: used {_shown(item['used'])} of {_shown(item['limit'])}, cause {_shown(item['cause'])}"
    if name == "units":
        return f"{item['name']}: {_shown(item['figure'])} ({_shown(item['completeness'])})"
    if name == "earlier":
        failed = (f"{', '.join(item['failed']) or 'none'}" if item.get("failed") is not None else NOT_RECORDED)
        judged = f"{item['met']} of {item['total']} met" if item.get("met") is not None else "judged not recorded"
        return (f"attempt {_shown(item.get('number'))}: check {_shown(item.get('check'))}, failed {failed}, "
                f"{judged}, gate {_shown(item.get('gate'))}")
    if name == "block_repeat":
        visits = ", ".join(_shown(v) for v in item.get("visits") or [])
        return f"block repeat, {_shown(item.get('criterion'))}: visits {visits}, cost {_shown(item.get('cost'))}"
    if name == "cannot_be_met":
        return (f"cannot be met, {_shown(item.get('criterion'))}: {_shown(item.get('fact'))} "
                f"(source {_shown(item.get('source'))})")
    if name == "also_pending":  # MAP-B21: one waiting gate, its own blockers beneath it
        head = (f"{_shown(item.get('unit'))}" + (f" item {item['item']}" if item.get("item") else "")
                + f": {_shown(item.get('kind'))}, reason {_shown(item.get('reason'))}")
        return "\n    ".join([head, *(f"  {b}" for b in item.get("blockers") or []),
                              *([f"  resume: {item['resume']}"] if item.get("resume") else [])])
    if name == "tool_access":
        return " ".join(f"{k}={v}" for k, v in item.items())
    if name == "questions":
        choices = f" choices: {', '.join(str(c) for c in item['choices'])};" if item.get("choices") else ""
        default = f" default: {item['default']};" if item.get("default") is not None else ""
        if "answered" in item:  # SDF-B8: the full form's question line
            return (f"{item['name']} ({item.get('kind')}, {'answered' if item['answered'] else 'open'}, "
                    f"{'required' if item.get('required') else 'optional'}): {_shown(item.get('text'))};"
                    f"{choices}{default}")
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
           f"version: {_shown(model.get('workflow_version'))} registered: {_shown(model.get('registered_version'))}",
           f"exit: {_shown(model.get('exit_code'))} reason: {_shown(model.get('exit_reason'))}"]
    stop = f"stopped at: {model['unit']}" + (f" item {model['item']}" if model.get("item") else "") \
        if model.get("unit") else "stopped at: no unit"
    out.append(stop)
    if model.get("map_list"):
        ml = model["map_list"]
        out.append(f"map list: {ml['publisher']}, {ml['value']}, {_shown(ml.get('problem'))}")
    if model.get("runner_lost"):
        out.append("runner lost: yes" + (f"; hand over with: {model['hand_over']}" if model.get("hand_over") else ""))
    pause = model.get("pause")
    if pause:
        out.append(f"pause: {_shown(pause.get('kind'))}, reason {_shown(pause.get('reason'))}")
        out.append(f"decisions: {', '.join(pause.get('decisions') or [])}")
        if pause.get("question"):
            out.append(f"question: {pause['question']}")
        out += listed("blockers:", "blockers")
        if pause.get("grades"):  # SDF-B12: the full form's grades, one line each
            out += ["grades:", *(f"  {g}" for g in pause["grades"])]
        for e in pause.get("not_opened") or []:
            out.append(f"not opened, {e['criterion']}: {', '.join(e['files']) or 'no file cited'}")
        out += listed("tool access:", "tool_access")
        if pause.get("guard"):
            out.append("guard: " + " ".join(f"{k}={v}" for k, v in pause["guard"].items() if not isinstance(v, bool))
                       + (f" subagent={str(pause['guard']['subagent']).lower()}" if "subagent" in pause["guard"] else ""))
        out += [f"  {_item('block_repeat', e)}" for e in _items(model, "block_repeat")]
        out += [f"  {_item('cannot_be_met', e)}" for e in _items(model, "cannot_be_met")]
        out += listed("questions:", "questions")
    out += listed("also waiting:", "also_pending")
    if model.get("ruling_words"):
        out.append(f"ruling: {model['ruling_words']}")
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
                if check.get("commands"):
                    counts = check["commands"]
                    shown = ", ".join(f"{counts[s]} {s.replace('_', ' ')}" for s in COMMAND_STATES if counts.get(s))
                    out.append(f"commands: {counts['count']} ({shown})")
                for call in check.get("outside") or []:
                    out.append(f"outside: {call['prefix']} asked {call['source']}: {call['outside_result']}")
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
            gate = attempt.get("gate")
            if gate is None:
                out.append("no gate verdict recorded")
            else:
                to = f" -> {gate['route_target']}" if gate.get("route_target") else ""
                out.append(f"gate: {_shown(gate.get('verdict'))}{to}")
                if attempt.get("repeat_cause"):
                    out.append(f"repeat cause: {attempt['repeat_cause']}")
            if attempt.get("earlier"):
                out.append("earlier attempts:")
                out += [f"  attempt {_shown(e.get('number'))}: check {_shown(e.get('check'))}, failed "
                        f"{', '.join(e['failed']) or 'none' if e.get('failed') is not None else NOT_RECORDED}, "
                        + (f"{e['met']} of {e['total']} met" if e.get("met") is not None else "judged not recorded")
                        + f", gate {_shown(e.get('gate'))}" for e in attempt["earlier"]]
    if model.get("state") != "paused" and "last_pause" in model:
        held = model["last_pause"]
        if held is None:
            out.append("last answered pause: none recorded")
        else:
            at = f"{_shown(held.get('unit'))}" + (f" item {held['item']}" if held.get("item") else "")
            out.append(f"last answered pause: {at}, {_shown(held.get('kind'))}, reason {_shown(held.get('reason'))}")
    if model.get("answered_pause"):  # SDF-B6
        held = model["answered_pause"]
        at = f"{held['unit']}" + (f" item {held['item']}" if held.get("item") else "")
        out.append(f"answered pause: {at}, {_shown(held.get('kind'))}, reason {_shown(held.get('reason'))}")
        if held.get("blockers") is None:
            out.append(f"  blockers: {NOT_RECORDED}")
        else:
            out += [f"  {b}" for b in held["blockers"]]
    if model.get("statement"):  # SDF-B7, SDF-B11
        said = model["statement"]
        claims = f", claims a fault of {said['claimed_unit']}" if said.get("claimed_unit") else ""
        out.append(f"statement (the step's own words), {said['unit']} attempt {_shown(said.get('attempt'))}{claims}:")
        out.append(f"  {_shown(said.get('text'))}")
    if "budgets" in model:
        if model["budgets"]:
            out.append("budgets:")
            out += [f"  {b['name']}: used {_shown(b['used'])} of {_shown(b['limit'])}, cause {_shown(b['cause'])}"
                    for b in model["budgets"]]
        else:
            out.append("budgets: none charged")
    if "units" in model:
        if model["units"] is None:
            out.append(f"units by cost: {NOT_RECORDED}")
        elif not model["units"]:
            out.append("units by cost: none recorded")
        else:
            out.append("units by cost:")
            out += [f"  {u['name']}: {_shown(u['figure'])} ({_shown(u['completeness'])})" for u in model["units"]]
    cost = model.get("cost") or {}
    out.append(f"cost: reported {_shown(cost.get('reported'))}, estimated {_shown(cost.get('estimated'))}, "
               f"incomplete {_shown(cost.get('incomplete'))}, sessions {_shown(cost.get('sessions'))}")
    if "run" in model:
        run = model["run"]
        out.append(f"run: engine {_shown(run.get('engine'))}, segment {_shown(run.get('segment'))}, "
                   f"last seq {_shown(run.get('last_seq'))}")
    if "events" in model:
        if model["events"] is None:
            out.append(f"last records: {NOT_RECORDED}")
        elif not model["events"]:
            out.append("last records: none recorded")
        else:
            out += ["last records:", *(f"  {line}" for line in model["events"])]
            out.append(f"read on with: {model['events_command']}")
    out += listed("resume:", "resume")
    if model.get("continue_with"):
        out.append(f"continue with: {model['continue_with']}")
    left = model.get("left_out") or {}
    counts = [f"{n} {left[n]}" for n in COUNTED if left.get(n)]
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


def build(root: Path, spec: WorkflowSpec, tid: str, *, now: datetime | None = None, full: bool = False
          ) -> dict[str, Any]:
    """STD-B1: the stop document model of one thread; read-only (STD-B3)."""
    try:
        row = status_row(root, spec, tid)
        snap = _snapshot(root, spec, tid)
    except Exception as exc:  # noqa: BLE001 - STD-B26: a checkpoint that cannot be read is a state, not a crash
        return {"thread_id": tid, "workflow": spec.name, "state": "unreadable", "error": type(exc).__name__}
    log = run_dir(root, spec.name, split_thread(tid)[1]) / "run.jsonl"
    recs: list[dict[str, Any]] | None
    try:
        recs = records(log) if log.exists() else []
    except Exception:  # noqa: BLE001 - STD-B19, SDR-B2: an unreadable log leaves its facts not recorded
        recs = None
    return assemble(root, spec, tid, row, snap, recs, now or datetime.now(UTC), full=full)

