"""The run detail document (RDD-B7 to RDD-B15): one thread in full, built on demand, never stored.

Sources, all opened read-only: the diagram model, the run log, the checkpoint (through the status row and
an observer graph) and each running session's live file. It calls no model and creates nothing (contract
C13). Text is scrubbed and clipped; paths are local. Facts the run has not recorded are left out or null,
never zero (CON-B14, CON-B1, CON-B15).
"""

from __future__ import annotations

import json
from collections.abc import Mapping, Sequence
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

from tempergraph.constants import SCHEMA
from tempergraph.contracts import WorkflowSpec
from tempergraph.durability import engine_file
from tempergraph.durability.checkpoint import Snapshot, observer_graph, open_readonly, pause_history, snapshot
from tempergraph.durability.status import row as status_row
from tempergraph.durability.status import split_thread
from tempergraph.improve import loop_summary
from tempergraph.improve.judgement_files import grade_rows, kept_folder, paused_grades, same_criteria
from tempergraph.model import flow
from tempergraph.model.diagram import diagram_model
from tempergraph.ruling_words import continuation_command
from tempergraph.run.events import records, route_unit, tail
from tempergraph.security.scrub import clip, scrub
from tempergraph.store.layout import now_iso, run_dir, session_dir

TEXT_CLIP = 200
EVIDENCE_CLIP = 400
MAX_BYTES = 1_000_000
STEP_KINDS = frozenset({"step", "retry"})
JUDGE_KINDS = frozenset({"judge", "judge_reask", "judge_reread", "reader"})
ENTERED_WORDS = ("start", "proceed", "retry", "resume", "rerun")


def _ts(value: Any) -> datetime | None:
    if not isinstance(value, str):
        return None
    try:
        return datetime.fromisoformat(value.replace("Z", "+00:00"))
    except ValueError:
        return None


def _secs(a: Any, b: Any) -> float | None:
    ta, tb = (_ts(a) if not isinstance(a, datetime) else a), (_ts(b) if not isinstance(b, datetime) else b)
    if ta is None or tb is None:
        return None
    return round((tb - ta).total_seconds(), 3)


def _text(v: Any, limit: int = TEXT_CLIP) -> str | None:
    return clip(scrub(str(v)), limit) if v not in (None, "") else None


def _entered_from(value: Any, units: Mapping[str, Any]) -> str:
    """The run log's `entered_from`, in the words of EVT-B10 to EVT-B16 (a bare unit name is a trip back from it)."""
    v = str(value or "start")
    if v in ENTERED_WORDS or ":" in v:
        return v
    return f"back:{v}" if v in units else v


def _unit_of(node: Any) -> str | None:
    if not isinstance(node, str) or not node:
        return None
    if node in (flow.FINALIZER, flow.END):
        return node
    return node.split(".", 1)[0]


# -- plan ----------------------------------------------------------------------------------------------


def _plan(spec: WorkflowSpec, model: Mapping[str, Any]) -> list[dict[str, Any]]:
    by_unit: dict[str, list[dict[str, Any]]] = {}
    for a, b, token in model.get("edges") or []:
        if not a.endswith(".gate"):
            continue  # a human node's edges are its decision words, shown on the pause
        src, dst = a.split(".", 1)[0], route_unit(b)
        if dst is None or (dst == src and token == "RETRY"):
            continue
        by_unit.setdefault(src, [])
        edge = {"target": dst, "on": token}
        if edge not in by_unit[src]:
            by_unit[src].append(edge)
    out = []
    for u in model.get("units") or []:
        name = u["name"]
        us = spec.units.get(name)
        gated = bool(us is not None and (us.gate.judge is not None or us.gate.check is not None or us.gate.approval))
        step = us.step if us is not None else None
        judge = us.gate.judge if us is not None else None
        out.append({"name": name, "kind": u.get("kind"), "gated": gated,
                    "executor": (step.executor if step else None) or (spec.default_executor if step else None),
                    "judge_executor": (judge.executor if judge else None) or (spec.default_executor if judge else None),
                    "alias": _alias(step.model if step else None), "edges": by_unit.get(name, []), "items": None})
    out.append({"name": flow.FINALIZER, "kind": "finalizer", "gated": False, "executor": None,
                "judge_executor": None, "alias": None, "edges": [], "items": None})
    return out


def _alias(model: Any) -> str | None:
    if isinstance(model, str):
        return model
    if isinstance(model, tuple | list) and model:
        return str(model[0])
    return None


# -- folding the run log -------------------------------------------------------------------------------


class _Fold:
    """Walks the records once and builds units, sessions, budgets, touches and the open pause."""

    def __init__(self, units: Mapping[str, Any]) -> None:
        self.units_spec = units
        self.units: dict[str, dict[str, Any]] = {}
        self.sessions: dict[str, dict[str, Any]] = {}
        self.current: dict[str, dict[str, Any]] = {}  # unit -> its open attempt
        self._round: dict[str, int] = {}  # contest unit -> the picks recorded so far
        self.budgets: dict[str, dict[str, Any]] = {}
        self.touches: list[dict[str, Any]] = []
        self.pause: dict[str, Any] | None = None
        self.open_pauses: dict[str, list[dict[str, Any]]] = {}  # pause key -> its `pause` records not yet answered
        self.answered: dict[str, list[dict[str, Any]]] = {}  # unit -> its answered pauses, in the order asked
        self.supervision: dict[str, Any] | None = None
        self.segment_start: dict[str, Any] | None = None
        self.segment_exit: dict[str, Any] | None = None
        self.last_unit: str | None = None
        self.plan_digest: str | None = None
        self.repairs: dict[str, dict[str, int]] = {}  # NRM-B13: kind name -> repaired lines and refusals

    def _on_repair(self, r: Mapping[str, Any], unit: str | None) -> None:
        name = r.get("session_kind")  # the log keeps a record field named `kind` as `session_kind`
        if not isinstance(name, str):
            return
        fig = self.repairs.setdefault(name, {"repaired": 0, "refused": 0})
        if r.get("outcome") == "repaired":
            fig["repaired"] += int(r.get("count") or 0)
        elif r.get("outcome") == "refused":
            fig["refused"] += 1

    def _unit(self, name: str) -> dict[str, Any]:
        return self.units.setdefault(name, {"visits": []})

    def _visit(self, unit: str, entered_from: str = "resume") -> dict[str, Any]:
        u = self._unit(unit)
        if not u["visits"]:
            u["visits"].append({"visit": 1, "entered_from": entered_from, "attempts": []})
        return u["visits"][-1]

    def _contest(self, unit: str) -> bool:
        u = self.units_spec.get(unit)
        return u is not None and getattr(u, "kind", None) == "contest"

    def _entry(self, unit: str, number: Any, item: Any, ts: Any) -> dict[str, Any]:
        att: dict[str, Any] = {"attempt": number, "item": item, "started_at": ts, "ended_at": None, "step": None,
                               "check": None, "self_checks": [], "judge": None, "gate": None, "repeat_cause": None}
        if self._contest(unit):  # RDD-B19, RDD-B20: a slot's verdict, keys, `skipped` and `winner` come with the pick
            att.update(verdict=None, keys=None, skipped=False, winner=None)
        return att

    def _attempt(self, unit: str, number: Any, item: Any, ts: Any) -> dict[str, Any]:
        visit = self._visit(unit)
        for a in visit["attempts"]:
            if a["attempt"] == number and a["item"] == item:
                return a
        att = self._entry(unit, number, item, ts)
        visit["attempts"].append(att)
        self.current[unit] = att
        return att

    def _open(self, unit: str, item: Any = None, attempt: Any = None) -> dict[str, Any] | None:
        """RDD-B10: the attempt a record belongs to: the one of the `item` it names (and its `attempt` when it names one),
        else the unit's open attempt; interleaved slots or items of a unit keep their own records."""
        held = self.units.get(unit)
        if item is not None and held and held["visits"]:
            mine = [a for a in held["visits"][-1]["attempts"] if a["item"] == item]
            if attempt is not None:
                exact = [a for a in mine if a["attempt"] == attempt]
                mine = exact or mine
            if mine:
                return mine[-1]
        return self.current.get(unit)

    def feed(self, r: Mapping[str, Any]) -> None:
        kind = r.get("kind")
        unit = r.get("unit") if isinstance(r.get("unit"), str) else None
        handler = getattr(self, f"_on_{kind}", None)
        if handler is not None:
            handler(r, unit)
        if unit:
            self.last_unit = unit

    def _on_run_started(self, r: Mapping[str, Any], unit: str | None) -> None:
        self.segment_start, self.segment_exit = dict(r), None
        if isinstance(r.get("plan_digest"), str):
            self.plan_digest = r["plan_digest"]

    def _on_run_exit(self, r: Mapping[str, Any], unit: str | None) -> None:
        self.segment_exit = dict(r)

    def _on_unit_entered(self, r: Mapping[str, Any], unit: str | None) -> None:
        if not unit:
            return
        u = self._unit(unit)
        u["visits"].append({"visit": r.get("visit") or len(u["visits"]) + 1,
                            "entered_from": _entered_from(r.get("entered_from"), self.units_spec), "attempts": []})
        self.current.pop(unit, None)

    def _on_attempt_start(self, r: Mapping[str, Any], unit: str | None) -> None:
        key = r.get("session_key")
        if not unit or not isinstance(key, str):
            return
        kind = r.get("session_kind")
        att = self._attempt(unit, r.get("attempt"), r.get("item"), r.get("ts"))
        s = self.sessions.get(key)
        if s is None:
            s = {"session_key": key, "kind": kind, "executor": r.get("executor"), "alias": r.get("alias"),
                 "model": None, "session_id": None, "transcript": None, "activity_path": None, "live_path": None,
                 "usage": None, "tool_calls": None, "outcome": None, "started_at": r.get("ts"), "ended_at": None,
                 "timeout_s": r.get("timeout_s"), "idle_s": r.get("idle_s"), "infra_tries": 0}
            self.sessions[key] = s
            if kind in JUDGE_KINDS:
                att["judge"] = att["judge"] or {"sessions": []}
                att["judge"]["sessions"].append(s)
            else:
                att["step"] = att["step"] or {"sessions": []}
                att["step"]["sessions"].append(s)
        else:  # an infra retry of the same session (BUD-B1): the same folder, a new process
            s["infra_tries"] += 1
            s["ended_at"] = None

    def _on_session_opened(self, r: Mapping[str, Any], unit: str | None) -> None:
        s = self.sessions.get(str(r.get("session_key")))
        if s is not None:
            s.update(model=r.get("model"), session_id=r.get("session_id"), transcript=r.get("transcript"),
                     pgid=r.get("pgid"))

    def _on_agent_run(self, r: Mapping[str, Any], unit: str | None) -> None:
        s = self.sessions.get(str(r.get("session_key")))
        if s is None:
            return
        tools = r.get("tools")
        s.update(usage=r.get("usage"), tool_calls=len(tools) if isinstance(tools, list) else None,
                 session_id=s.get("session_id") or r.get("session_id"), ended_at=r.get("ts"),
                 outcome={"ok": r.get("ok"), "timed_out": r.get("timed_out"), "stalled": r.get("stalled"),
                          "partial": r.get("partial"), "infra_cause": r.get("infra_cause"),
                          "error_kind": r.get("error_kind")})
        s.update({k: r[k] for k in ("not_shipped", "weaker", "ran_model", "family_mismatch") if k in r})  # EAD-B9, EAM-B7

    def _council(self, r: Mapping[str, Any], unit: str | None) -> dict[str, Any] | None:
        """The `council` field of the attempt a council record names: it exists on a council attempt only (RDD-B9)."""
        if not unit or r.get("attempt") is None:
            return None
        att = self._attempt(unit, r.get("attempt"), None, r.get("ts"))
        return att.setdefault("council", {"members": [], "rounds": [], "tally": None, "outcome": None})

    def _on_council_round(self, r: Mapping[str, Any], unit: str | None) -> None:
        c = self._council(r, unit)
        if c is None:
            return
        c["members"] = [str(m) for m in r.get("labels") or c["members"]]
        c["rounds"] = [x for x in c["rounds"] if x["round"] != r.get("round")] + [
            {k: r.get(k) for k in ("round", "answered", "spoiled", "missing", "changed")}]

    def _on_council_tally(self, r: Mapping[str, Any], unit: str | None) -> None:
        c = self._council(r, unit)
        if c is None:
            return
        c["tally"] = {k: r.get(k) for k in ("mode", "rule", "counts", "chosen_by")}
        c["outcome"] = r.get("outcome")

    def _on_script(self, r: Mapping[str, Any], unit: str | None) -> None:
        if not unit:
            return
        if r.get("phase") in (None, "unit"):
            visit = self._visit(unit)
            att = self._attempt(unit, len(visit["attempts"]) + 1, r.get("item"), r.get("ts"))
            att["ended_at"] = r.get("ts")
        else:
            att = self._open(unit) or self._attempt(unit, 1, r.get("item"), r.get("ts"))
        att.setdefault("scripts", []).append({k: r.get(k) for k in (
            "name", "phase", "exit_code", "duration_s", "cached", "environmental")})

    def _on_contest(self, r: Mapping[str, Any], unit: str | None) -> None:
        """EVT-B15, RDD-B19, RDD-B20: a pick. Each slot it names gets its verdict and keys, and `winner` true on the slot the
        pick kept and false on the others, null when it kept none; a slot the cost cap kept from starting is an entry of its
        own with `skipped` true. The pick's entries are one round, the order the slots are declared in."""
        if not unit or not self._contest(unit):
            return
        self._round[unit] = self._round.get(unit, 0) + 1
        place = r.get("winner") if isinstance(r.get("winner"), int) else None
        visit = self._visit(unit)
        entries: list[dict[str, Any]] = []
        for row in r.get("slots") or []:
            if not isinstance(row, Mapping):
                continue
            name = row.get("name")
            if row.get("skipped"):
                entry = self._entry(unit, None, name, r.get("ts"))
                entry["skipped"] = True
                visit["attempts"].append(entry)
            else:
                entry = self._attempt(unit, row.get("attempt"), name, r.get("ts"))
                entry["verdict"] = row.get("verdict")
                entry["keys"] = dict(row["keys"]) if isinstance(row.get("keys"), Mapping) else None
            entry["winner"] = None if place is None else row.get("slot") == place
            entry["_round"] = self._round[unit]
            entries.append(entry)
        kept = next((e for e in entries if e["winner"]), None) or (entries[0] if entries else None)
        if kept is not None:
            self.current[unit] = kept  # the unit's own gate record, which names no item, lands on the winner's entry

    def _on_check(self, r: Mapping[str, Any], unit: str | None) -> None:
        att = self._open(unit, r.get("item"), r.get("attempt")) if unit else None
        if att is not None:
            att["check"] = {"result": r.get("result"), "environmental": r.get("environmental"),
                            "duration_s": r.get("duration_s"), "output_path": r.get("output_path"),
                            "evidence": _text(r.get("evidence"), EVIDENCE_CLIP)}
            for key in ("commands", "command_count", "command_digest", "evidence_omitted"):
                if key in r:
                    att["check"][key] = r[key]

    def _on_self_check(self, r: Mapping[str, Any], unit: str | None) -> None:
        """RDD-B30: one entry for each preview call, in the order the records came."""
        att = self._open(unit, r.get("item"), r.get("attempt")) if unit else None
        if att is not None:
            failed = r.get("failed")
            att["self_checks"].append({"result": r.get("result"), "failed": list(failed) if isinstance(failed, list) else None,
                                       "findings": r.get("findings"), "duration_s": r.get("duration_s")})

    def _on_judgement(self, r: Mapping[str, Any], unit: str | None) -> None:
        att = self._open(unit, r.get("item"), r.get("attempt")) if unit else None
        if att is None:
            return
        statuses = [{"n": s.get("n"), "id": s.get("id"), "status": s.get("status")}
                    for s in r.get("statuses") or [] if isinstance(s, Mapping)]
        met = r.get("met") if isinstance(r.get("met"), int) else sum(1 for s in statuses if s["status"] == "MET")
        total = r.get("total") if isinstance(r.get("total"), int) else len(statuses)
        att["_child"] = str(r.get("child") or "")  # whose kept file the attempt reads (GJF-B1)
        att["judge"] = att["judge"] or {"sessions": []}
        att["judge"].update(criteria=statuses, met=met, total=total, gap=r.get("gap"),
                            blockers=[{"id": b, "evidence": None, "fix": None} for b in r.get("blockers") or []],
                            confidence=r.get("confidence"), confidence_source=r.get("confidence_source"),
                            guard=r.get("guard"))
        left = r.get("not_selected")  # RDD-B31: each criterion the gate left out, with the condition that left it out
        att["judge"].pop("not_selected", None)
        if isinstance(left, Mapping) and left:
            att["judge"]["not_selected"] = {str(k): v for k, v in left.items()}

    def _on_gate(self, r: Mapping[str, Any], unit: str | None) -> None:
        att = self._open(unit, r.get("item")) if unit else None
        if att is None:
            return
        verdict = r.get("verdict") or r.get("token")
        target = route_unit(r.get("route_target"))
        att["gate"] = {"verdict": verdict, "route_target": target, "token": r.get("token"),
                       "guard": (att.get("judge") or {}).get("guard")}
        att["ended_at"] = r.get("ts")
        if verdict == "RETRY":
            blockers = (att.get("judge") or {}).get("blockers") or []
            chk = att.get("check") or {}
            if blockers:
                att["repeat_cause"] = f"blocker:{blockers[0]['id']}"
            elif chk.get("result") == "FAIL":
                att["repeat_cause"] = "check:FAIL"
            else:
                att["repeat_cause"] = "retry"

    @staticmethod
    def _pause_key(r: Mapping[str, Any], unit: str | None) -> str | None:
        if not unit:
            return None
        child = r.get("child")
        return f"{child}/{unit}" if isinstance(child, str) and child else unit

    def _on_pause(self, r: Mapping[str, Any], unit: str | None) -> None:
        self.pause = dict(r)
        key = self._pause_key(r, unit)
        if key is not None:
            self.open_pauses.setdefault(key, []).append(dict(r))

    def _answer_pause(self, r: Mapping[str, Any], unit: str | None) -> None:
        """RDD-B27, RDD-B28: the `human` record answers the open `pause` record of its unit and item (the oldest when it names
        no item); one with no open pause of its unit is ignored. The four texts stay null until the checkpoint history is read."""
        key = self._pause_key(r, unit)
        if key is None:
            return
        if not self.open_pauses.get(key):
            key = next((k for k, v in self.open_pauses.items() if v and k.endswith(f"/{unit}")), key)
        queue = self.open_pauses.get(key)
        if not queue:
            return
        item = r.get("item")  # the `human` record names the item it answered; an older record names none (oldest pause)
        at = next((i for i, held in enumerate(queue) if held.get("item") == item), None) if item is not None else 0
        if at is None:
            return
        p = queue.pop(at)
        name = key.split("/", 1)[0] if "/" in key else key
        reason = r.get("operator_reason")
        self.answered.setdefault(name, []).append({
            "kind": p.get("pause_kind"), "reason": _text(p.get("reason")), "item": p.get("item"),
            "decisions": [str(d) for d in p.get("decisions") or []], "blockers": None, "tool_access": None,
            "guard": None, "questions": None,
            "answer": {"decision": r.get("decision"), "operator_reason": _text(reason)},
            "_key": key})

    def _on_human(self, r: Mapping[str, Any], unit: str | None) -> None:
        self._answer_pause(r, unit)
        raw = r.get("caller")
        caller: Mapping[str, Any] = raw if isinstance(raw, Mapping) else {}
        waited = _secs((self.pause or {}).get("ts"), r.get("ts")) if self.pause else None
        self.touches.append({"ts": r.get("ts"), "unit": unit, "class": r.get("touch_class") or (
            (self.pause or {}).get("pause_kind")), "action": r.get("decision"), "caller_kind": caller.get("kind"),
            "decider": r.get("decider") or caller.get("decider"), "relay": caller.get("relay"),
            "wait_s": waited, "feedback": bool(r.get("feedback"))})
        self.pause = None

    def _on_budget(self, r: Mapping[str, Any], unit: str | None) -> None:
        name = f"{unit}.{r.get('counter')}" if unit else str(r.get("counter"))
        self.budgets[name] = {"used": r.get("used"), "limit": r.get("limit"), "cause": r.get("cause")}

    def _on_supervision(self, r: Mapping[str, Any], unit: str | None) -> None:
        self.supervision = dict(r)


# -- live sessions ---------------------------------------------------------------------------------------


def _read_live(path: Path, now: datetime) -> dict[str, Any] | None:
    """The live block of RDD-B12; a file mid-replace is never read partially (writes are atomic)."""
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return None
    if not isinstance(data, dict) or data.get("ended"):
        return None
    tool = data.get("open_tool") if isinstance(data.get("open_tool"), dict) else None
    open_tool = None
    if tool is not None:
        open_tool = {"name": tool.get("name"), "capability": tool.get("capability"),
                     "input_summary": _text(tool.get("input_summary")),
                     "elapsed": _elapsed(tool.get("started_at"), now)}
    recent = [{"name": c.get("name"), "input_summary": _text(c.get("input_summary")), "ok": c.get("ok"),
               "duration_s": c.get("duration_s")} for c in (data.get("recent") or [])[-10:] if isinstance(c, dict)]
    return {"open_tool": open_tool, "recent": recent, "last_text": _text(data.get("last_text")),
            "tokens_so_far": data.get("tokens_so_far"), "turns_so_far": data.get("turns_so_far"),
            "pgid": data.get("pgid"), "last_event_age_s": _elapsed(data.get("last_event_at"), now)}


def _elapsed(ts: Any, now: datetime) -> float | None:
    t = _ts(ts)
    return None if t is None else round(max(0.0, (now - t).total_seconds()), 1)


# -- the document ------------------------------------------------------------------------------------------


def _usage_cost(usage: Any) -> tuple[float | None, float | None]:
    if not isinstance(usage, Mapping):
        return None, None
    rep, est = usage.get("reported_cost_usd"), usage.get("estimated_cost_usd")
    return (float(rep) if isinstance(rep, int | float) else None, float(est) if isinstance(est, int | float) else None)


def _unit_cost(sessions: list[dict[str, Any]]) -> dict[str, Any]:
    rep = est = 0.0
    n_rep = n_est = unmeasured = 0
    for s in sessions:
        r, e = _usage_cost(s.get("usage"))
        if r is not None:
            rep, n_rep = rep + r, n_rep + 1
        if e is not None:
            est, n_est = est + e, n_est + 1
        if r is None and e is None and s.get("usage") is not None:
            unmeasured += 1
    figure = rep + sum(e for s in sessions for r, e in [_usage_cost(s.get("usage"))] if r is None and e is not None)
    flag = "incomplete" if unmeasured else ("complete" if sessions and n_rep == len(sessions) else "estimated")
    return {"reported": round(rep, 6) if n_rep else None, "estimated": round(est, 6) if n_est else None,
            "figure": round(figure, 6), "completeness": flag if sessions else None}


def _sessions_of(unit: dict[str, Any]) -> list[dict[str, Any]]:
    out: list[dict[str, Any]] = []
    for v in unit["visits"]:
        for a in v["attempts"]:
            for part in ("step", "judge"):
                out.extend((a.get(part) or {}).get("sessions") or [])
    return out


def _state(name: str, unit: dict[str, Any] | None, row: Mapping[str, Any], current: str | None,
           contest: bool = False) -> str:
    if name in {g.get("unit") for g in row.get("pending_gates") or []}:
        return "paused"
    attempts = [a for v in reversed((unit or {}).get("visits") or []) for a in reversed(v["attempts"])]
    last = next((a for a in attempts if a.get("gate")), None) if contest else None  # the unit's gate record, on one entry
    last = last or next(iter(attempts), None)
    if last is None:
        return "skipped" if row.get("state") == "finished" else "not_reached"
    verdict = (last.get("gate") or {}).get("verdict")
    live_here = bool(row.get("alive")) and name == current
    if live_here and verdict in (None, "RETRY"):
        return "running"
    if verdict == "PROCEED":
        return "passed"
    if verdict is None and last.get("scripts") and all(sc.get("exit_code") == 0 for sc in last["scripts"]):
        return "passed"
    return "running" if live_here else "failed"


def _public_session(s: dict[str, Any], root: Path, workflow: str, task: str, live: dict[str, Any] | None
                    ) -> dict[str, Any]:
    sdir = session_dir(root, workflow, task, s["session_key"])
    out = {k: s.get(k) for k in ("session_key", "kind", "executor", "alias", "model", "session_id", "transcript",
                                  "usage", "tool_calls", "outcome", "started_at", "ended_at")}
    out["activity_path"] = str(sdir / "activity.jsonl")
    out["live_path"] = str(sdir / "live.json")
    if s.get("infra_tries"):
        out["infra_tries"] = s["infra_tries"]
    out.update({k: s[k] for k in ("not_shipped", "weaker", "ran_model", "family_mismatch") if k in s})
    if live is not None:
        out["live"] = live
    return out


def _snapshot(root: Path, spec: WorkflowSpec, tid: str) -> Snapshot:
    with open_readonly(engine_file.checkpoint_of(root, spec.name, tid.partition("/")[2])) as saver:
        if saver is None:
            return Snapshot(exists=False)
        return snapshot(observer_graph(spec, saver), tid)


def map_list(spec: WorkflowSpec, unit: str | None, recs: list[dict[str, Any]]) -> dict[str, Any] | None:
    """RDD-B26, STD-B29: the unit that publishes the stopped map's list, the value the map reads and the problem from
    the newest `map_items` record of the map (`map_list_missing` is `missing`, any other word `unusable`; None when the
    log holds no such record). None when `unit` is no map."""
    u = spec.units.get(unit) if unit else None
    m = getattr(u, "map", None)
    if m is None:
        return None
    error = next((r.get("error") for r in reversed(recs)
                  if r.get("kind") == "map_items" and r.get("unit") == unit and not r.get("child")), None)
    problem = None if not error else ("missing" if error == "map_list_missing" else "unusable")
    return {"publisher": m.items_from[0], "value": m.items_from[1], "problem": problem}


def detail(root: Path, spec: WorkflowSpec, tid: str, *, unit: str | None = None, with_live: bool = True,
           now: datetime | None = None) -> dict[str, Any] | None:
    """`status --detail <selector> --json` (RDD-B7 to RDD-B15). None when `unit` names no unit of the workflow."""
    now = now or datetime.now(UTC)
    _, task = split_thread(tid)
    model = diagram_model(spec)
    if unit is not None and unit not in {u["name"] for u in model["units"]}:
        return None
    row = status_row(root, spec, tid)
    snap = _snapshot(root, spec, tid)
    values = snap.values or {}
    log = run_dir(root, spec.name, task) / "run.jsonl"
    truncated: list[str] = []
    try:
        recs = records(log) if log.exists() else None
    except Exception:  # noqa: BLE001 - RDD-B16, RDD-B8, RDD-B12
        recs = None
    if recs is None:
        truncated.append("run_log_unreadable")
        recs = []
    fold = _Fold(spec.units)
    for r in recs:
        fold.feed(r)

    _fill_answered(fold, root, spec, tid, task, unit)
    current = fold.last_unit
    alive = bool(row.get("alive"))
    open_keys = {k for k, s in fold.sessions.items() if s.get("ended_at") is None}
    units_out = []
    total_figure = 0.0
    per_unit: list[tuple[dict[str, Any], dict[str, Any]]] = []
    judgements = values.get("judgements") or {}
    for p in model["units"]:
        name = p["name"]
        u = fold.units.get(name, {"visits": []})
        _add_evidence(u, judgements.get(name) or {}, run_dir(root, spec.name, task) / "evidence" / "judgements", name)
        sessions = _sessions_of(u)
        cost = _unit_cost(sessions)
        total_figure += cost["figure"]
        durations = [d for v in u["visits"] for a in v["attempts"]
                     for d in [_secs(a.get("started_at"), a.get("ended_at"))] if d is not None]
        visits = []
        contest = fold._contest(name)
        slots = flow.slot_names(spec, name) if contest else ()
        for v in u["visits"]:
            attempts = []
            held = v["attempts"]
            if contest:  # RDD-B19: each pick's slots in the order they are declared; slots whose pick has not run, last
                held = sorted(held, key=lambda a: (a.get("_round") or 10**9,
                                                   slots.index(a["item"]) if a.get("item") in slots else len(slots)))
            for a in held:
                out = {k: x for k, x in a.items() if k not in ("_round", "_child")}
                if contest:
                    out["cost"] = _unit_cost([s for part in ("step", "judge") for s in (a.get(part) or {}).get("sessions") or []])
                for part in ("step", "judge"):
                    if out.get(part):
                        out[part] = {**out[part], "sessions": [
                            _public_session(s, root, spec.name, task,
                                            _read_live(session_dir(root, spec.name, task, s["session_key"]) /
                                                       "live.json", now)
                                            if with_live and alive and s["session_key"] in open_keys else None)
                            for s in out[part].get("sessions") or []]}
                attempts.append(out)
            visits.append({**v, "attempts": attempts})
        entry = {"name": name, "state": _state(name, u, row, current, contest), "visits": visits, "cost": cost,
                 "duration_s": round(sum(durations), 3) if durations else None, "share": None,
                 "answered_pauses": [{k: x for k, x in p.items() if k != "_key"} for p in fold.answered.get(name, [])]}
        per_unit.append((entry, cost))
        units_out.append(entry)
    for entry, cost in per_unit:
        entry["share"] = round(cost["figure"] / total_figure, 4) if total_figure > 0 else None

    doc: dict[str, Any] = {
        "schema_version": SCHEMA["detail"], "generated_at": now_iso(),
        "run": {**row, "segment": (fold.segment_start or {}).get("segment"),
                "last_seq": recs[-1]["seq"] if recs else None, "run_dir": str(run_dir(root, spec.name, task)),
                "plan_digest": model["digest"]},
        "plan": _plan(spec, model),
        "plan_stale": bool(fold.plan_digest and fold.plan_digest != model["digest"]),
        "units": units_out,
        "pause": _pause(spec, row, snap, fold.pause, now, run_dir(root, spec.name, task) / "evidence" / "judgements",
                        recs),
        "budgets": _budgets(spec, values, fold.budgets, total_figure),
        "health": _health(row, recs, fold, units_out, spec, now, root, task),
        "supervision": {"touches": fold.touches, "record": fold.supervision,
                        "hosts": (fold.supervision or {}).get("hosts")
                        or ((fold.supervision or {}).get("supervisors") or {}).get("hosts"),
                        "level": (fold.supervision or {}).get("level"),
                        "level_by": (fold.supervision or {}).get("level_by"),
                        "designed_by": (fold.supervision or {}).get("designed_by"),
                        "cost": _closed_cost(root, f"{spec.name}/{task}")
                        or (fold.supervision or {}).get("supervision_cost", (fold.supervision or {}).get("cost"))},
        "loop": loop_summary.thread_newest(root, spec.name, task),  # RDD-B7: null until a loop child has ended
        "events_tail": tail(recs),
        "truncated": truncated,
    }
    if row.get("state") in ("paused", "stopped", "unfinished", "finished"):  # RCW-B7: the stop document's command
        doc["run"]["continue_with"] = continuation_command(tid)
    if fold.repairs:  # NRM-B13: absent for a thread with no `repair` record
        doc["repairs"] = fold.repairs
    if (fold.segment_exit or {}).get("reason") == "map":  # RDD-B26
        stopped = ((values.get("run") or {}).get("stopped") or {}).get("unit") or fold.last_unit
        listed = map_list(spec, str(stopped) if stopped else None, recs)
        if listed is not None:
            doc["run"]["map_list"] = listed
    if unit is not None:
        doc["units"] = [u for u in units_out if u["name"] == unit]
        doc["plan"] = [p for p in doc["plan"] if p["name"] == unit]
        return doc
    return cut(doc)


def _clipped(v: Any) -> Any:
    """RDD-B27: a text of an answered pause, scrubbed and clipped to 200 characters wherever it stands in the value."""
    if isinstance(v, str):
        return clip(scrub(v), TEXT_CLIP)
    if isinstance(v, Mapping):
        return {str(k): _clipped(x) for k, x in v.items()}
    if isinstance(v, list | tuple):
        return [_clipped(x) for x in v]
    return v


def _scrubbed(v: Any) -> Any:
    """SDF-B6: the twin of `_clipped` that scrubs and does not clip."""
    if isinstance(v, str):
        return scrub(v)
    if isinstance(v, Mapping):
        return {str(k): _scrubbed(x) for k, x in v.items()}
    if isinstance(v, list | tuple):
        return [_scrubbed(x) for x in v]
    return v


def _fill_answered(fold: _Fold, root: Path, spec: WorkflowSpec, tid: str, task: str, only: str | None,
                   *, whole: bool = False) -> None:
    """RDD-B27, RDD-B29: the blockers, refused tool access, guard and questions of each answered pause, from the checkpoint
    history (read once, and only when the run log shows an answered pause of a unit that is returned). Each pause takes the
    payload that came in the same order for its unit. Null when the history cannot be read or holds none for it."""
    wanted = {name: held for name, held in fold.answered.items() if held and (only is None or name == only)}
    if not wanted:
        return
    history = pause_history(engine_file.checkpoint_of(root, spec.name, task), spec, tid)
    if history is None:
        return
    seen: dict[tuple[str, Any], int] = {}
    cut = _scrubbed if whole else _clipped
    for held in wanted.values():
        for p in held:
            key = p["_key"]
            mine = [e["payload"] for e in history if isinstance(e["payload"], Mapping) and (
                e["payload"].get("unit") == key or e["unit"] == key or ("/" in key and e["unit"] == key.rpartition("/")[2]))
                and (p["item"] is None or e["payload"].get("item") in (None, p["item"]))]  # the pause of this item
            n = seen.get((key, p["item"]), 0)
            seen[(key, p["item"])] = n + 1
            if n >= len(mine):
                continue
            payload = mine[n]
            p["blockers"] = [cut(b) for b in payload.get("blockers") or [] if isinstance(b, Mapping)]
            p["tool_access"] = [cut(t) for t in payload.get("tool_access") or [] if isinstance(t, Mapping)]
            p["guard"] = cut(payload["guard"]) if payload.get("guard") else None
            p["questions"] = [cut(q) for q in payload.get("questions") or [] if isinstance(q, Mapping)]


def _add_evidence(unit: dict[str, Any], judged: Mapping[str, Any], folder: Path | None = None, name: str = "") -> None:
    """Evidence and fix lines per judged attempt from `evidence/judgements/<unit>/<visit>.<attempt>.json` (`folder` is
    the run's `judgements` folder; an item's files are beside the unit's in `<unit>.<item>`, and those of a unit of a
    sub-workflow child under the child's path, GJF-B1); the unit's last judged attempt falls back to the checkpoint's
    local judgement (RDD-B7 to RDD-B11, RDD-B13, RDD-B15)."""
    last = next((a for v in reversed(unit["visits"]) for a in reversed(v["attempts"]) if a.get("judge")), None)
    for v in unit["visits"]:
        for a in v["attempts"]:
            if not a.get("judge"):
                continue
            kept: dict[str, Any] = {}
            if folder is not None:
                try:
                    held = kept_folder(folder, name, a.get("item"), str(a.get("_child") or ""))
                    doc = json.loads((held / f"{v['visit']}.{a['attempt']}.json").read_text(encoding="utf-8"))
                    kept = {str(b.get("criterion")): b for b in doc.get("blockers") or [] if isinstance(b, Mapping)}
                    rows = grade_rows(doc)
                    if not same_criteria(rows, a["judge"].get("criteria")):  # a file of the old shared folder: not this attempt's
                        raise ValueError("another attempt's file")
                    grades = [_grade_view(g) for g in rows]
                    if grades:  # GJF-B12: each grade not met, a replaced first grade included
                        a["judge"]["grades"] = grades
                except (OSError, ValueError, AttributeError, KeyError):
                    kept = {}
            if not a["judge"].get("blockers"):
                continue
            if not kept and a is last:
                kept = {str(b.get("criterion")): b for b in judged.get("blockers") or [] if isinstance(b, Mapping)}
            for b in a["judge"]["blockers"]:
                src = kept.get(str(b["id"]))
                if src is not None:
                    b["evidence"] = _text(src.get("evidence") or src.get("problem"), EVIDENCE_CLIP)
                    b["fix"] = _text(src.get("fix"), EVIDENCE_CLIP)


def _artifact_path(spec: WorkflowSpec, values: Mapping[str, Any], unit: Any, key: str) -> str | None:
    """The local path of a file artifact, resolved against the run's workspace; None for a value."""
    us = spec.units.get(str(unit))
    if us is None or us.step is None or us.step.produces.get(key) != "file":
        return None
    v = ((values.get("artifacts") or {}).get(unit) or {}).get(key)
    path = v.get("path") if isinstance(v, Mapping) else v
    if not isinstance(path, str) or not path:
        return None
    ws = (values.get("workspace") or {}).get("path")
    p = Path(path)
    return str(p if p.is_absolute() or not ws else Path(ws) / p)


def _clip_place(text: str, limit: int = TEXT_CLIP) -> str:
    """RDD-B15: a place cut at an entry of its list, never inside a path, with the number of entries left out; the first
    entry stays whole whatever its length."""
    entries = text.split()
    if len(" ".join(entries)) <= limit:
        return " ".join(entries)
    kept = 1
    while kept < len(entries) and len(" ".join(entries[:kept + 1])) + len(f" (+{len(entries) - kept - 1} left out)") <= limit:
        kept += 1
    return f"{' '.join(entries[:kept])} (+{len(entries) - kept} left out)"


def _grade_view(g: Mapping[str, Any]) -> dict[str, Any]:
    """GJF-B12: one kept grade as the detail document shows it, scrubbed and clipped as RDD-B15 says: an evidence and a
    fix to 400 characters, every other text to 200."""
    return {**{k: clip(scrub(str(g.get(k))), EVIDENCE_CLIP if k in ("evidence", "fix") else TEXT_CLIP)
               for k in ("criterion", "severity", "status", "evidence", "fix")},
            "place": _clip_place(scrub(str(g.get("place")))),
            **({"replaced": True} if g.get("replaced") else {})}


def _pause(spec: WorkflowSpec, row: Mapping[str, Any], snap: Snapshot, rec: Mapping[str, Any] | None, now: datetime,
           judgements: Path | None = None, records: Sequence[Mapping[str, Any]] = ()) -> dict[str, Any] | None:
    """RDD-B22 to RDD-B24: the whole block comes from the first source that holds the pause (the pending payload,
    the checkpoint's pause entry, the last `pause` record, the status row's pending gate), never merged."""
    from tempergraph.run.gate import _finding_line

    if row.get("state") != "paused":
        return None
    gate = (row.get("pending_gates") or [{}])[0]
    values = snap.values or {}
    p: Mapping[str, Any] | None = None
    unit: Any = None
    payload_source = True
    if snap.interrupts:
        node, payload = snap.interrupts[0]
        p = payload if isinstance(payload, Mapping) else {}
        unit = p.get("unit") or _unit_of(node)
    else:
        held = values.get("pause") or {}
        entry = held.get(gate.get("unit")) if gate.get("unit") else next((v for v in held.values() if v), None)
        if isinstance(entry, Mapping) and entry:
            p = entry
            unit = p.get("unit") or gate.get("unit")
    if p is None and rec:
        payload_source = False
        p = {"kind": rec.get("pause_kind"), "unit": rec.get("unit"), "item": rec.get("item"),
             "reason": rec.get("reason"), "decisions": rec.get("decisions"), "resume": rec.get("resume"),
             "question": rec.get("question"),
             **{k: rec[k] for k in ("tool_access", "guard", "escalation", "command_killed", "block_repeat",
                                    "cannot_be_met") if rec.get(k)},
             **({"usage_limit_resets_at": rec["usage_limit_resets_at"]} if "usage_limit_resets_at" in rec else {})}
        unit = p["unit"] or gate.get("unit")
    if p is None:
        payload_source = False
        p = {"kind": gate.get("kind"), "item": gate.get("item"), "resume": gate.get("resume")}
        unit = gate.get("unit")
    since = (rec or {}).get("ts")
    resume = p.get("resume") or gate.get("resume")
    blockers = [{k: scrub(v) if isinstance(v, str) else v for k, v in dict(b).items()}
                for b in p.get("blockers") or [] if isinstance(b, Mapping)]  # scrubbed, not clipped (RDD-B15)
    block: dict[str, Any] = {
        "unit": unit, "kind": p.get("kind") or (rec or {}).get("pause_kind"), "item": p.get("item"),
        "reason": _text(p.get("reason")),
        "question": (_text(p.get("question") or p.get("reason")) if payload_source
                     else _text(p.get("question")) if p.get("reason") == "cannot_be_met" else None),
        "artifacts": [{"key": k, "path": _artifact_path(spec, values, unit, k)} for k in p.get("artifacts") or []],
        "blockers": blockers, "blockers_left_out": int(p.get("blockers_left_out") or 0),
        "decisions": list(p.get("decisions") or []), "resume": [resume] if resume else [],
        "waiting_since": since, "waiting_s": _elapsed(since, now)}
    for key in ("tool_access", "guard", "repeated", "escalation", "winner", "questions", "command_killed"):
        if key in p:
            block[key] = p[key]
    if "usage_limit_resets_at" in p:  # RDD-B21
        block["usage_limit_resets_at"] = p["usage_limit_resets_at"]
    lines = [f"{n}. {' '.join(scrub(_finding_line(b)).split())}" for n, b in enumerate(blockers[:20], 1)]  # one line each
    kept = paused_grades(records, judgements, unit, p.get("item")) if judgements is not None and unit else []
    if kept:  # GJF-B12: each grade not met of the paused attempt, with the words for a text the judge or the run left out
        block["grades"] = [_grade_view(g) for g in kept]  # `lines` stays the blockers' lines (RDD-B24)
    g = p.get("guard")
    if isinstance(g, Mapping) and g:
        lines.append("guard: " + " ".join(f"{k}={g[k]}" for k in ("reason", "tool", "subagent", "prefix")
                                          if g.get(k) is not None))
    for t in p.get("tool_access") or []:
        if isinstance(t, Mapping):
            more = "".join(f", {k} {t[k]}" for k in ("path_class", "prefix") if t.get(k))
            lines.append(f"refused: {t.get('name')} ({t.get('class')}{more})")
    for c in p.get("command_killed") or []:  # KIL-B8: one line for each killed command
        if isinstance(c, Mapping):
            last = c.get("last_finished_s")
            lines.append(" ".join(scrub(str(x)) for x in (
                f"killed: {c.get('prefix')}", f"in {c['cwd']}," if c.get("cwd") else "",
                "at base," if c.get("at_base") else "", f"limit {c.get('limit_s')} s,", f"ran {c.get('elapsed_s')} s,",
                f"last finished {last} s" if last is not None else "last finished none recorded",
                f"waited {c['waited_s']} s" if c.get("waited_s") is not None else "",
                "overlapped" if c.get("overlapped") else "",
                "reported a failure" if c.get("reported_failure") else "",
                f"output {c['output_path']}" if c.get("output_path") else "") if x))
    if p.get("reason") == "unread_place":  # JUO-B11: each blocker's criterion and the files the judge did not open
        block["not_opened"] = [
            {"criterion": scrub(str(e.get("criterion"))), "files": [scrub(str(f)) for f in e.get("files") or []]}
            for e in p.get("not_opened") or [] if isinstance(e, Mapping)]
        lines += [f"not opened, {e['criterion']}: {', '.join(e['files']) or 'no file cited'}"
                  for e in block["not_opened"]]
    if p.get("reason") == "block_repeat":  # RBP-B7: each entry with the cost of each visit and the total, and a line each
        block["block_repeat"] = [_clipped(e) for e in p.get("block_repeat") or [] if isinstance(e, Mapping)]
        for e in block["block_repeat"]:
            visits = [v.get("visit") if isinstance(v, Mapping) else v for v in e.get("visits") or []]
            total = e.get("cost")
            figure = "cost unknown" if total is None or e.get("completeness") == "incomplete" else f"cost {total} USD"
            lines.append(f"block repeat, {e.get('criterion')}: visits {', '.join(str(v) for v in visits)} {figure}")
    if p.get("reason") == "cannot_be_met":  # CNM-B7: each statement with its criterion and fact, and a line each
        block["cannot_be_met"] = [{**_clipped(e), "source": _clipped(e.get("source")) or None}
                                  for e in p.get("cannot_be_met") or [] if isinstance(e, Mapping)]
        lines += [f"cannot be met, {e.get('criterion')}: {e.get('fact')} (source {e.get('source') or 'not recorded'})"
                  for e in block["cannot_be_met"]]
    block["lines"] = lines
    return block


def _budgets(spec: WorkflowSpec, values: Mapping[str, Any], recorded: Mapping[str, Any], spent: float
             ) -> dict[str, Any]:
    counters = values.get("counters") or {}
    out: dict[str, Any] = {}
    for name, u in spec.units.items():
        c = counters.get(name) or {}
        if "retries" in c:
            out[f"{name}.retries"] = {"used": c.get("retries"), "limit": u.gate.retry_budget}
        for target, used in (c.get("loops") or {}).items():
            out[f"{name}.loops.{target}"] = {"used": used, "limit": u.gate.loop_budget}
    out.update({k: dict(v) for k, v in recorded.items()})
    cap = spec.run_cost_cap_usd
    return {"counters": out, "run_cost_cap": {"limit": cap, "left": round(cap - spent, 6) if cap is not None else None}}


def _health(row: Mapping[str, Any], recs: list[dict[str, Any]], fold: _Fold, units: list[dict[str, Any]],
            spec: WorkflowSpec, now: datetime, root: Path, task: str) -> dict[str, Any]:
    alive = bool(row.get("alive"))
    newest = recs[-1].get("ts") if recs else None
    silent = _elapsed(newest, now)
    stall = False
    for u in units:
        for v in u["visits"]:
            for a in v["attempts"]:
                for part in ("step", "judge"):
                    for s in (a.get(part) or {}).get("sessions") or []:
                        live = s.get("live")
                        if live is None:
                            continue
                        age = live.get("last_event_age_s")
                        silent = min(silent, age) if silent is not None and age is not None else silent
                        limit = _idle_limit(spec, u["name"], fold.sessions.get(s["session_key"]) or {})
                        if age is not None and limit and age >= 0.8 * limit:
                            stall = True
    started = fold.segment_start
    orphaned = bool(started and fold.segment_exit is None and not alive)
    cost_seg = sum(c for c in (_segment_cost(recs, (started or {}).get("seq")),) if c is not None)
    wall = _secs((started or {}).get("ts"), (fold.segment_exit or {}).get("ts") or now)
    burn = round(cost_seg / wall * 3600, 4) if wall and wall > 0 and started else None
    cap = spec.run_cost_cap_usd
    spent = sum((u["cost"] or {}).get("figure") or 0.0 for u in units)
    eta = round((cap - spent) / burn * 60, 1) if cap is not None and burn and alive else None
    waiting = _elapsed((fold.pause or {}).get("ts"), now) if row.get("state") == "paused" and fold.pause else None
    return {"alive": alive, "silent_s": silent, "suspect_stall": alive and stall, "orphaned": orphaned,
            "waiting_for_person_s": waiting, "burn_usd_per_h": burn, "cap_eta_min": eta}


def _idle_limit(spec: WorkflowSpec, unit: str, s: Mapping[str, Any]) -> float | None:
    if isinstance(s.get("idle_s"), int | float):
        return float(s["idle_s"])
    us = spec.units.get(unit)
    if us is not None and us.step is not None and us.step.idle_s:
        return float(us.step.idle_s)
    return None


def _segment_cost(recs: list[dict[str, Any]], since: Any) -> float | None:
    if not isinstance(since, int):
        return None
    total = 0.0
    for r in recs:
        if r.get("kind") == "agent_run" and isinstance(r.get("seq"), int) and r["seq"] > since:
            rep, est = _usage_cost(r.get("usage"))
            total += rep if rep is not None else (est or 0.0)
    return total


def cut(doc: dict[str, Any], limit: int = MAX_BYTES) -> dict[str, Any]:
    """RDD-B7 to RDD-B11, RDD-B13, RDD-B15: above `limit` bytes drop `events_tail`, then the attempt detail of passed units."""
    def size() -> int:
        return len(json.dumps(doc, ensure_ascii=False, default=str).encode("utf-8"))

    if size() <= limit:
        return doc
    doc["events_tail"] = []
    doc["truncated"] = [*doc.get("truncated", []), "events_tail"]
    if size() <= limit:
        return doc
    for u in doc["units"]:
        if u["state"] == "passed":
            for v in u["visits"]:
                v["attempts_count"] = len(v["attempts"])
                v["attempts"] = []
    doc["truncated"].append("passed_attempts")
    return doc


def _closed_cost(root: Path, tid: str) -> dict[str, Any] | None:
    """SCO-B15's closed figures for the thread, when its supervision has closed; else the record's null."""
    from tempergraph.observe.supervision_cost import closed_for

    line = closed_for(root).get(tid)
    return {k: line.get(k) for k in ("marginal", "turn", "completeness", "observations")} if line else None
