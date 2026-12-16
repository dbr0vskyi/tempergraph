"""The gate node's decision and the human node's decisions (HUM-B2, BUD-B8, BUD-B9, BUD-B3, B4; CMP routing).

`decide` is pure: it reads the unit's attempt record, its judge outcome and its counters, and returns the
state write that routes the run. It never pauses; a pause is the human node's.
"""

from __future__ import annotations

import json
from collections.abc import Mapping, Sequence
from datetime import UTC, datetime, timedelta
from typing import Any

from tempergraph.contracts import Decision, RouteView, UnitSpec, Verdict, WorkflowSpec
from tempergraph.model import flow
from tempergraph.run import blocks as blocksmod
from tempergraph.run import contest as contestmod
from tempergraph.run import judging
from tempergraph.run import ladder as laddermod
from tempergraph.run import mapping
from tempergraph.security.scrub import scrub

ESCALATE_CAUSES = frozenset({"auth", "refused", "tool_access", "environmental", "blocked", "upstream",
                             "workflow_fault", "check_repeat", "merge_conflict", "map_check", "no_decision",
                             "usage_limit", "command_killed", "machine_busy", "answers_undelivered",
                             "not_decided"})
HUMAN_CAP = 100
BLOCKERS_SHOWN = 20
BLOCKER_CHARS = 1000
UNOPENED_FILES = 20  # JUO-B6: files shown for each blocker of an `unread_place` pause
UNOPENED_CHARS = 200
CANNOT_BE_MET_QUESTION = ("the judge says a criterion cannot be met as written: check the fact, and if it holds, "
                          "adjust the task outside this run")  # CNM-B5


def cannot_be_met_question(sources: set[str]) -> str:
    """CNM-B5, CNM-B12: the question names who states: the judge, the check, or both."""
    who = {"check": "the check says", "judge": "the judge says"}
    if sources >= {"check", "judge"}:
        return CANNOT_BE_MET_QUESTION.replace("the judge says", "the check and the judge say", 1)
    if sources == {"check"}:
        return CANNOT_BE_MET_QUESTION.replace("the judge says", who["check"], 1)
    return CANNOT_BE_MET_QUESTION


UNREAD_PLACE_QUESTION = "no retry was started: the judge did not open the places its grades rest on"
BLOCKER_TEXT = ("criterion", "place", "problem", "fix")
REASON_OPTION = "--reason <engine_defect|judge_error|environment|plan|request|other>"  # CLI-B24, CLI-B30, HUM-B20


def clear_from(spec: WorkflowSpec, unit: str, state: Mapping[str, Any] | None = None) -> dict[str, Any]:
    """BUD-B4: delete verdicts, judgements, artifacts, values and facts of ``unit`` and every later unit.

    Every later unit that already ran gets a new visit, so its next entry is recorded as one (EVT-B10 to EVT-B16)."""
    order = flow.effective_order(spec)
    block = unit if unit in spec.units and spec.units[unit].kind == "parallel" else flow.block_of(spec, unit)
    first = min((order.index(b) for b in spec.units[block].branches if b in order), default=None) if block else None
    start = first if first is not None else order.index(unit) if unit in order else None
    later = list(order[start:]) if start is not None else [unit]  # a block is cleared from its first branch
    out: dict[str, Any] = {k: {u: None for u in later} for k in ("artifacts", "values", "facts", "judgements")}
    out["counters"] = {u: {"retries": 0, "infra": 0, "command_killed": 0} for u in later}
    attempts = (state or {}).get("attempts") or {}
    visits = (state or {}).get("visits") or {}
    out["visits"] = {u: {"visit": int((visits.get(u) or {}).get("visit", 1)) + 1, "entered_from": "proceed"}
                     for u in later if u != unit and attempts.get(u)}
    return out


class RouteFault(Exception):
    """A route function raised or returned a name that is not one of its targets (CMP-B3)."""


def route_view(unit: str, state: Mapping[str, Any]) -> RouteView:
    """What a route or switch function sees: step values, check facts and artifact keys, never prose."""
    values: dict[str, str] = {}
    for vals in (state.get("values") or {}).values():
        if isinstance(vals, dict):
            values.update({str(k): str(v) for k, v in vals.items()})
    facts = {u: {str(k): str(v) for k, v in f.items()} for u, f in (state.get("facts") or {}).items()
             if isinstance(f, dict)}
    keys = sorted({str(k) for arts in (state.get("artifacts") or {}).values() if isinstance(arts, dict) for k in arts})
    visit = int(((state.get("visits") or {}).get(unit) or {}).get("visit", 1))
    return RouteView(unit=unit, visit=visit, values=values, facts=facts, artifact_keys=tuple(keys), settings={})


def pick(spec: WorkflowSpec, unit: str, state: Mapping[str, Any]) -> dict[str, Any] | None:
    """CMP-B10 to CMP-B16: the forward target a step's route, a route unit or a switch picks, as the `route` record's
    fields; None when the unit routes by `order`. A route fault raises `RouteFault`; a switch fault takes the
    default arm. A switch's pick is reused within a visit (`sticky: visit`) or for the run (`sticky: run`)."""
    u = spec.units[unit]
    view = route_view(unit, state)
    if u.switch is not None:
        return _switch_pick(spec, unit, state, view)
    if u.route is None:
        return None
    try:
        got = u.route.resolve()(view)
    except Exception as exc:  # noqa: BLE001 - a raise stops the run, never falls back to `order`
        raise RouteFault(f"route {u.route.ref} raised {type(exc).__name__}") from None
    if not isinstance(got, str) or got not in u.route_targets:
        raise RouteFault(f"route {u.route.ref} returned {got!r}, not one of {list(u.route_targets)}")
    out = {"arm": got, "target": flow.through_outcome(spec, got), "chosen_by": "predicate", "visit": view.visit}
    signals, clipped = _signals(view.values)  # the step values the route read, so a report can say why (L-25)
    if signals:
        out["signals"] = signals
    if clipped:
        out["signals_clipped"] = clipped
    return out


SIGNALS_MAX, SIGNAL_CHARS = 10, 60
COMPLEXITY_FIELDS = ("zone", "measures", "rules_digest", "rules_source", "rules_error")


def _signals(raw: Any) -> tuple[dict[str, Any], int]:
    """SWM-B4: at most 10 names to numbers or strings of at most 60 characters; the rest is clipped and counted."""
    if not isinstance(raw, Mapping):
        return {}, 0
    out: dict[str, Any] = {}
    clipped = 0
    for k, v in raw.items():
        if len(out) >= SIGNALS_MAX:
            clipped += 1
            continue
        if isinstance(v, bool) or not isinstance(v, (int, float)):
            v = str(v)
            if len(v) > SIGNAL_CHARS:
                v, clipped = v[:SIGNAL_CHARS], clipped + 1
        out[str(k)[:SIGNAL_CHARS]] = v
    return out, clipped


def alternatives(spec: WorkflowSpec, unit: str, arm: str) -> list[str]:
    """OBS-B8: the arms the route or switch of `unit` could have taken instead of `arm`, in declared order."""
    u = spec.units.get(unit)
    if u is None:
        return []
    arms = list(u.switch.arms) if u.switch is not None else list(u.route_targets)
    return [a for a in arms if a != arm]


def values_read(pick: Mapping[str, Any]) -> list[str]:
    """OBS-B8: the names of the values a pick read (its signals, or a complexity switch's measures), never a value."""
    names = {str(k) for k in (pick.get("signals") or {})} | {str(k) for k in (pick.get("measures") or {})}
    return sorted(names)


def _switch_pick(spec: WorkflowSpec, unit: str, state: Mapping[str, Any], view: RouteView) -> dict[str, Any]:
    """A switch's pick with what the predicate would choose (SWM-B5). The operator's arm wins in either mode
    (CMP-B7); shadow mode and any predicate fault take the default; a re-armed pick is never made again."""
    u = spec.units[unit]
    sw = u.switch
    assert sw is not None
    prior = ((state.get("route") or {}).get(unit) or {}).get("pick")
    if prior and (prior.get("chosen_by") == "rearm" or sw.sticky == "run" or prior.get("visit") == view.visit):
        return dict(prior)
    would: str | None = None
    fault: str | None = None
    signals: dict[str, Any] = {}
    clipped = 0
    measured: dict[str, Any] = {}
    if sw.complexity is not None:  # CXR-B10, CXR-B1: the step node evaluated the rules once; the gate reads the result
        measured = dict(((state.get("attempts") or {}).get(unit) or {}).get("complexity") or {})
        would = measured.get("arm") if measured.get("arm") in sw.arms else None
        if would is None:
            fault = "not_evaluated"
    else:
        try:
            assert sw.predicate is not None
            got = sw.predicate.resolve()(view)
            if isinstance(got, tuple) and len(got) == 2:
                got, raw = got
                signals, clipped = _signals(raw)
            would = str(got) if str(got) in sw.arms else None
            if would is None:
                fault = "unknown_arm"
        except Exception as exc:  # noqa: BLE001 - a predicate fault takes the default arm
            fault = type(exc).__name__
    shadow = sw.mode == "shadow"
    operator = u.extra.get("arm")
    if operator in sw.arms:
        arm, by = str(operator), "operator"
    elif shadow or would is None:
        arm, by = sw.default, "default"
    else:
        arm, by = would, "predicate"
    p: dict[str, Any] = {"arm": arm, "target": flow.through_outcome(spec, sw.arms[arm]), "chosen_by": by,
                         "visit": view.visit, "shadow": shadow, "would_choose": would}
    if signals:
        p["signals"] = signals
    if clipped:
        p["signals_clipped"] = clipped
    if fault:
        p["fault"] = fault
    p.update({k: measured[k] for k in COMPLEXITY_FIELDS if k in measured})
    return p


def arm_overrides(spec: WorkflowSpec, unit: str, state: Mapping[str, Any]) -> tuple[dict[str, Any], str]:
    """SWM-B6: the override values of the arm in force that names `unit`, and their layer `arm:<switch>.<arm>`."""
    for name, other in spec.units.items():
        sw = other.switch
        if sw is None or not sw.arm_overrides:
            continue
        p = ((state.get("route") or {}).get(name) or {}).get("pick") or {}
        values = (sw.arm_overrides.get(str(p.get("arm"))) or {}).get(unit)
        if values:
            return dict(values), f"arm:{name}.{p.get('arm')}"
    return {}, ""


def _rearm(spec: WorkflowSpec, unit: str, state: Mapping[str, Any], cause: str) -> tuple[str, Any] | None:
    """The switch and re-arm entry that apply to `unit` ending on `cause`, once per switch and run (SWM-B7)."""
    for name, other in spec.units.items():
        sw = other.switch
        stored = (state.get("route") or {}).get(name) or {}
        p = stored.get("pick") or {}
        if sw is None or not p or stored.get("rearmed"):
            continue
        for r in sw.rearm:
            if r.from_arm == p.get("arm") and unit in r.units and cause in r.on:
                return name, r
    return None


def _merge(*writes: Mapping[str, Any]) -> dict[str, Any]:
    out: dict[str, Any] = {}
    for w in writes:
        for ch, val in w.items():
            if isinstance(val, dict) and isinstance(out.get(ch), dict):
                out[ch] = {**out[ch], **val}
            else:
                out[ch] = val
    return out


def contest_retry(spec: WorkflowSpec, unit: str, state: Mapping[str, Any]) -> dict[str, Any]:
    """CTS-B8, CTS-B4: the state write that goes with a RETRY of a contest. Under `retry_scope: best` the winner's slot alone
    runs again and the contest is a single step for the rest of the visit, however many slots were RETRY (the retry
    budget is charged once, by the gate, as for any unit); under `all` every slot runs again. Nothing for other units."""
    if not flow.is_contest(spec, unit):
        return {}
    return contestmod.retry_write(unit, spec.units[unit].contest.retry_scope,  # type: ignore[union-attr]
                                  (mapping.record(state, unit).get("pick") or {}).get("winner"))


def _json_or(raw: Any) -> Any:
    try:
        return json.loads(str(raw))
    except ValueError:
        return raw


def council_options(state: Mapping[str, Any], unit: str) -> list[str]:
    """What a person may answer at a council's no-decision pause: a `vote`'s options, a `rank`'s labels; a `synthesize`
    council takes any text (CNL-B13)."""
    held = ((state.get("attempts") or {}).get(unit) or {}).get("council") or {}
    if held.get("mode") == "rank":
        return sorted(str(v) for v in (held.get("labels") or {}).values())
    return [str(o) for o in held.get("options") or ()]


def check_council_answer(spec: WorkflowSpec, unit: str, state: Mapping[str, Any], answers: Mapping[str, Any]) -> str:
    """CNL-B13, ASK-B8: `answer:decision=<option>` at a council's no-decision pause. Returns the chosen decision, or
    refuses before anything is written."""
    u = spec.units[unit]
    pause = (state.get("pause") or {}).get(unit) or {}
    if u.kind != "council" or pause.get("reason") != "no_decision":
        raise DecisionRefused("answer: is only accepted at an ask, or at a council's no-decision pause")
    extra = sorted(k for k in answers if k != "decision")
    if extra:
        raise DecisionRefused(f"a council's pause takes answer:decision=<option>, not {', '.join(extra)}")
    value = str(answers.get("decision") or "").strip()
    options = council_options(state, unit)
    if not value or (options and value not in options):
        raise DecisionRefused(f"answer:decision={value or ''}: pick one of {', '.join(options) or 'a non-empty decision'}")
    return value


def retry_scope(u: UnitSpec, att: Mapping[str, Any]) -> str | None:
    """CNL-B7: `chair` when this gate's RETRY of a council with `retry_scope: chair` reruns only the chair, which needs
    the members' final positions of an attempt that reached an outcome; None for every other retry (so the step node
    reads the scope from the route and a stale one is deleted)."""
    c = u.council
    held = att.get("council") or {}
    if c is None or c.retry_scope != "chair" or c.mode == "vote" or c.chair is None:
        return None
    return "chair" if held.get("outcome") not in (None, "no_decision") else None


def resume_command(spec: WorkflowSpec, task_id: str, decisions: list[str], unit: str | None = None) -> str:
    named = f" --unit {unit}" if unit else ""  # a pause of one item of a concurrent map is answered by `<unit>.<item>`
    return f"tempergraph resume {spec.name} {task_id}{named} --decision <{'|'.join(decisions)}> {REASON_OPTION}"


def pause_payload(spec: WorkflowSpec, unit: str, kind: str, reason: str, state: Mapping[str, Any],
                  task_id: str, blockers: list[dict[str, Any]] | None = None, *,
                  block_repeat: list[dict[str, Any]] | None = None) -> dict[str, Any]:
    u = spec.units[unit]
    s = flow.successors(spec, unit)
    words = ["proceed", "retry"] + [f"back:{t}" for t in u.gate.back_targets] + ["stop"]
    if kind == "approval":
        words = ["proceed", "retry", "stop"]
    if kind in ("escalation", "budget", "approval") and mapping.unlisted_source(spec, unit, state):
        words = [w for w in words if w != "proceed"]  # HUM-B27: it could only go on to a map with no list
    arts = sorted(((state.get("artifacts") or {}).get(unit) or {}).keys())
    rubric = [{"n": i, "id": c.id, "text": c.text, "severity": c.severity} for i, c in enumerate(u.gate.criteria, 1)]
    ws = state.get("workspace") or {}
    del s
    item = ((state.get("attempts") or {}).get(unit) or {}).get("item")  # a map's item in hand (MAP-B8, MAP-B9, MAP-B10)
    at = (mapping.item_in_hand(state) or {}).get("slot")  # an item of a concurrent map: its pause is addressed by slot
    listed = list(blockers or [])  # HUM-B22: at most BLOCKERS_SHOWN, each text field scrubbed and cut
    shown = [{k: (_bounded(v) if k in BLOCKER_TEXT and isinstance(v, str) else v) for k, v in dict(b).items()}
             for b in listed[:BLOCKERS_SHOWN]]
    out = {"kind": kind, "unit": unit, "item": item, "reason": reason, "artifacts": arts, "rubric": rubric,
           "blockers": shown, "blockers_left_out": max(0, len(listed) - BLOCKERS_SHOWN), "decisions": words, "workspace": ws.get("path"),
           "resume": resume_command(spec, task_id, words, at)}
    if at:
        out["slot"] = at
    if u.kind == "contest":  # CTS-B7: the pause is about the winner's candidate, whose verdict is the unit's
        out["winner"] = (mapping.record(state, unit).get("pick") or {}).get("winner")
    if kind == "input":  # ASK-B8: each question with its kind, choices, default and whether it is answered
        qs = list(((state.get("attempts") or {}).get(unit) or {}).get("questions") or [])
        out["questions"] = [{**q, "answered": False} for q in qs]
        out["context"] = list(u.ask.context) if u.ask else []
        out["decisions"] = ["answer:<name>=<value>", "proceed", "stop"]
        out["resume"] = (f"tempergraph resume {spec.name} {task_id} --decision answer:<name>=<value> "
                         f"[--decision answer:...] [--decision proceed] {REASON_OPTION}")
    elif kind == "event_wait" and u.wait is not None:
        out["event"] = u.wait.event
        out["decisions"] = [f"event:{u.wait.event}=<value>", "stop"]
        out["resume"] = f"tempergraph resume {spec.name} {task_id} --decision event:{u.wait.event}=<value> {REASON_OPTION}"
    dl = flow.deadline_of(spec, unit)
    if dl is not None and kind in ("input", "event_wait"):  # FLX-B8: overdue once this time has passed
        out["deadline_at"] = (datetime.now(UTC) + timedelta(seconds=dl[0])).isoformat(timespec="seconds")
        out["on_deadline"] = dl[1]
    if reason == "no_decision" and u.kind == "council":  # CNL-B13: the pause shows what the members said and how it was counted
        held = (state.get("values") or {}).get(unit) or {}
        out["positions"] = _json_or(held.get("positions"))
        out["tally"] = _json_or(held.get("tally"))
        out["decisions"] = ["answer:decision=<option>", "retry", "stop"]
        out["options"] = council_options(state, unit)
        out["resume"] = f"tempergraph resume {spec.name} {task_id} --decision answer:decision=<option> --reason <engine_defect|judge_error|environment|plan|request|other>"
    if reason.startswith("guard:"):  # HUM-B23: what broke the guard, never a command text
        facts = ((state.get("judgements") or {}).get(unit) or {}).get("guard_facts")
        if facts:
            out["guard"] = dict(facts)
    if reason == "unread_place":  # JUO-B6, JUO-B7: why no retry started and, for each listed blocker, the files not opened
        held = ((state.get("judgements") or {}).get(unit) or {}).get("not_opened") or []
        shown_ids = {str(b.get("criterion")) for b in shown}
        out["question"] = UNREAD_PLACE_QUESTION
        out["not_opened"] = [
            {"criterion": str(e.get("criterion")), "files": [_file_name(str(f)) for f in list(e.get("files") or [])[:UNOPENED_FILES]]}
            for e in held if not shown_ids or str(e.get("criterion")) in shown_ids]
    if reason == "cannot_be_met":  # CNM-B5, CNM-B12: each statement with its source, in the order of the criteria
        held_j = (state.get("judgements") or {}).get(unit) or {}
        stated = held_j.get("statements")
        if stated is None:  # a judgement written with only the judge's statements
            stated = judging.statement_entries(u.gate, {}, held_j.get("cannot_be_met") or {})
        order = {(c.id or str(i)): i for i, c in enumerate(u.gate.criteria, 1)}
        entries = sorted((e for e in stated if isinstance(e, Mapping)),
                         key=lambda e: (order.get(str(e.get("criterion")), len(order)),
                                        0 if e.get("source") == "check" else 1))
        out["question"] = cannot_be_met_question({str(e.get("source")) for e in entries})
        out["cannot_be_met"] = [{"criterion": str(e.get("criterion")), "fact": _bounded(str(e.get("fact"))),
                                 "source": str(e.get("source"))} for e in entries]
    if reason == "block_repeat":  # RBP-B5: each repeating criterion with its visits, their cost and the total
        out["block_repeat"] = list(block_repeat or [])
    if reason == "tool_access":  # each refused or missing name and what fixes it (RST-B28, RST-B29, RST-B30)
        out["tool_access"] = list((((state.get("attempts") or {}).get(unit) or {}).get("tool_access")) or [])
    if reason == "check_repeat":  # BUD-B16: the failing findings the check returned twice in a row
        held = (state.get("attempts") or {}).get(unit) or {}
        out["repeated"] = list(held.get("repeated") or [])
        if not out["repeated"]:  # a check with no findings repeats on its evidence text
            out["repeated_evidence"] = str(held.get("repeated_evidence") or "")[:400]
    if reason == "command_killed":  # KIL-B6: each killed command's facts, no argument text
        out["command_killed"] = list((((state.get("attempts") or {}).get(unit) or {}).get("command_killed")) or [])
    if reason == "machine_busy":  # TRN-B11: each command that did not start, no argument text
        out["turn_spent"] = list((((state.get("attempts") or {}).get(unit) or {}).get("turn_spent")) or [])
    if reason == "usage_limit":  # BUD-B17, HUM-B14: the instant the session returned, and a resume with no decision
        held = (state.get("attempts") or {}).get(unit) or {}
        out["usage_limit_resets_at"] = held.get("usage_limit_resets_at")
        out["resume"] = f"tempergraph resume {spec.name} {task_id}" + (f" --unit {at}" if at else "")
    if kind == "approval" and u.extra.get("sign_off"):
        out["sign_off"] = list(u.extra["sign_off"])  # person criteria to sign (OUT-B15, OUT-B16, OUT-B17, OUT-B4)
    return out


def _bounded(text: str) -> str:
    """HUM-B22: scrubbed and cut to BLOCKER_CHARS with a final `…`; the lines of a fix or a problem are kept."""
    one = scrub(text)
    return one if len(one) <= BLOCKER_CHARS else one[:BLOCKER_CHARS - 1] + "…"


def _file_name(text: str) -> str:
    """JUO-B6: a file name scrubbed and cut to UNOPENED_CHARS with a final `…`."""
    one = scrub(text)
    return one if len(one) <= UNOPENED_CHARS else one[:UNOPENED_CHARS - 1] + "…"


def _finding_line(b: Mapping[str, Any]) -> str:
    """HUM-B16: the criterion, the place, the message and the fix of one finding, and nothing else."""
    head = f"[{b['criterion']}]" if b.get("criterion") else ""
    if b.get("place"):
        head = f"{head} {b['place']}".strip()
    line = f"{head}: {b['problem']}" if head and b.get("problem") else head or str(b.get("problem") or "")
    if b.get("fix"):
        line += f" (fix: {b['fix']})"
    return line


def decide(spec: WorkflowSpec, unit: str, state: Mapping[str, Any], task_id: str, *,
           visit_cost: blocksmod.VisitCost | None = None) -> dict[str, Any]:
    """The state write of one gate decision. RBP-B2, RBP-B3: it also writes the `blocks` memory, the visit added to each
    criterion a BACK names and each criterion graded MET forgotten."""
    w = _decide(spec, unit, state, task_id, visit_cost)
    u = spec.units[unit]
    judged = (state.get("judgements") or {}).get(unit) or {}
    r = (w.get("route") or {}).get(unit) or {}
    reason = ((w.get("pause") or {}).get(unit) or {}).get("reason")
    back = judged.get("verdict") == Verdict.BACK and r.get("token") == "BACK" and not r.get("rearm")
    visit = int(((state.get("visits") or {}).get(unit) or {}).get("visit", 1))
    blocked = blocksmod.blocked_on(u, judged.get("blockers")) if back or reason == "block_repeat" else None
    memory = blocksmod.write(state, unit, visit, blocksmod.graded_met(u, judged), blocked)
    return _merge(w, {"blocks": memory}) if memory else w


def _decide(spec: WorkflowSpec, unit: str, state: Mapping[str, Any], task_id: str,
            visit_cost: blocksmod.VisitCost | None) -> dict[str, Any]:
    u: UnitSpec = spec.units[unit]
    g = u.gate
    s = flow.successors(spec, unit)
    att = (state.get("attempts") or {}).get(unit) or {}
    judged = (state.get("judgements") or {}).get(unit) or {}
    counters = dict((state.get("counters") or {}).get(unit) or {})
    retries = int(counters.get("retries", 0))
    loops = dict(counters.get("loops") or {})

    def route(token: str, node: str, **extra: Any) -> dict[str, Any]:
        return {"route": {unit: {"token": token, "node": node, **extra}}}

    def to_human(kind: str, reason: str, **extra: Any) -> dict[str, Any]:
        payload = pause_payload(spec, unit, kind, reason, state, task_id, judged.get("blockers"))
        return _merge(route("ESCALATE", s.escalate[0], kind=kind, **extra), {"pause": {unit: payload}})

    def rearm(cause: str) -> dict[str, Any] | None:
        """A trip back to the entry of the safer arm in place of the gate's own policy (SWM-B7)."""
        found = _rearm(spec, unit, state, cause)
        if found is None:
            return None
        name, r = found
        sw = spec.units[name].switch
        assert sw is not None
        if sw.complexity is not None and cause == "budget_spent" and laddermod.classify(att, judged).evidence is None:
            return None  # CXR-B4, CXR-B11, CXR-B7: a budget spent on held causes keeps the gate's own policy
        entry = sw.arms[r.to]
        prior = ((state.get("route") or {}).get(name) or {}).get("pick") or {}
        visits = (state.get("visits") or {}).get(entry) or {}
        loops[entry] = int(loops.get(entry, 0)) + 1
        p = {"arm": r.to, "target": entry, "chosen_by": "rearm", "visit": prior.get("visit", 1),
             "shadow": False, "would_choose": prior.get("would_choose"), "rearmed_from": r.from_arm,
             "rearm_unit": unit, "rearm_cause": cause, **{k: prior[k] for k in COMPLEXITY_FIELDS if k in prior}}
        return _merge(clear_from(spec, entry, state), route("BACK", flow.entry_node(spec, entry), rearm=name),
                      {"route": {name: {"pick": p, "rearmed": True}},
                       "counters": {unit: {**counters, "retries": 0, "infra": 0, "loops": loops}},
                       "visits": {entry: {"visit": int(visits.get("visit", 1)) + 1,
                                          "reason": f"re-armed from {r.from_arm} to {r.to} ({cause})", "from": unit,
                                          "entered_from": f"rearm:{unit}"}}})

    def fallback(reason: str) -> dict[str, Any]:
        """FLX-B9: forward to the fallback target with the reason; the failed unit's artifacts are kept."""
        node = flow.fallback_node(spec, unit)
        assert node is not None and g.fallback is not None
        why = "; ".join(b.get("problem", "") for b in judged.get("blockers") or [] if b.get("problem"))
        w = _merge(route("FALLBACK", node, fallback=g.fallback, reason=reason),
                   {"attempts": {unit: {"failed": True}},
                    "run": {"degraded": {"unit": unit, "reason": reason, "to": g.fallback}}})
        if g.fallback != flow.FINALIZER:
            w["feedback"] = {g.fallback: {"text": f"`{unit}` did not pass ({reason})." + (f" {why}" if why else ""),
                                          "as": "notes"}}
        return w

    def spent(reason: str) -> dict[str, Any]:
        if reason == "retry_budget":
            w = rearm("budget_spent")
            if w is not None:
                return w
        if g.on_budget_spent == "fallback" and g.fallback:
            return fallback(reason)
        if g.on_budget_spent == "stop":
            return _merge(route("STOP", s.stop[0]), {"run": {"stopped": {"reason": "budget", "unit": unit,
                                                                         "detail": reason}}})
        return to_human("budget", reason)

    if u.kind == "ask":
        if att.get("ask_fault"):  # ASK-B2: a list that cannot be used stops the unit before its pause
            return _merge(route("STOP", s.stop[0]), {"run": {"stopped": {"reason": "ask", "unit": unit,
                                                                         "detail": att.get("ask_fault")}}})
        return to_human("input", "input")
    if u.kind == "wait":
        return to_human("event_wait", "event_wait")
    if att.get("map_fault"):  # the list could not be used: stop before any item (MAP-B8, MAP-B9, MAP-B10 row 1, MAP-B5)
        return _merge(route("STOP", s.stop[0]), {"run": {"stopped": {"reason": "map", "unit": unit,
                                                                     "detail": att.get("map_fault")}}})
    if att.get("readers_fault"):  # the readers' list could not be used: stop before any reader (RDR-B4)
        return _merge(route("STOP", s.stop[0]), {"run": {"stopped": {"reason": "readers", "unit": unit,
                                                                     "detail": att.get("readers_fault")}}})
    if att.get("infra_spent"):
        return _merge(route("STOP", s.stop[0]), {"run": {"stopped": {"reason": "infra", "unit": unit,
                                                                     "detail": att.get("infra_cause")}}})
    if att.get("council_stop"):  # CNL-B13: no decision with `on_no_decision: stop`
        return _merge(route("STOP", s.stop[0]), {"run": {"stopped": {"reason": "no_decision", "unit": unit,
                                                                     "detail": "on_no_decision: stop"}}})
    cause = att.get("escalate")
    if cause in ESCALATE_CAUSES:
        return to_human("escalation", str(cause))
    if att.get("timed_out") and not att.get("slow_host"):  # a step timeout re-arms at once (SWM-B7)
        w = rearm("timeout")
        if w is not None:
            return w
    verdict = judged.get("verdict", str(Verdict.ESCALATE))
    if verdict == Verdict.RETRY and att.get("escalated"):  # LAD-B12: a failed escalated attempt ends it
        return spent("escalation")
    if verdict == Verdict.RETRY and g.on_fail == "fallback" and g.fallback:  # a hard failure, no retry
        return fallback("failed")
    if verdict == Verdict.RETRY and g.on_fail == "stop":
        return _merge(route("STOP", s.stop[0]), {"run": {"stopped": {"reason": "failed", "unit": unit,
                                                                     "detail": "on_fail: stop"}}})
    if verdict == Verdict.RETRY:
        if retries < g.retry_budget:
            counters["retries"] = retries + 1
            ov = arm_overrides(spec, unit, state)[0]
            step = laddermod.decide(u, att, judged, counters, ov)
            scope = retry_scope(u, att)  # CNL-B7: every unmet blocker of a council's gate concerns `decision`
            if step is None:
                return _merge(route("RETRY", s.retry[0], scope=scope), {"counters": {unit: counters}},
                              contest_retry(spec, unit, state))
            counters["ladder"] = {k: step[k] for k in ("visit", "item", "rung", "evidence", "held_by", "trail",
                                                       "escalated")}
            esc = laddermod.escalation(u, step, judged, retry_left=True, overrides=ov,
                                       rearm_available=_rearm(spec, unit, state, "budget_spent") is not None)
            shown = {k: v for k, v in step.items() if k not in ("trail", "escalated")}
            if esc is not None:
                shown["escalation"] = esc
            if esc and esc["take"] == "offer":  # LAD-B12: a person chooses; no retry is spent yet
                counters["retries"] = retries
                counters["ladder"]["offer"] = {k: esc[k] for k in ("to", "effort", "criteria")}
                w = to_human("budget", "escalation_offer", ladder=shown)
                w["pause"][unit]["escalation"] = {**counters["ladder"]["offer"], "judge_state": esc["judge_state"],
                                                  "command": f"tempergraph resume {spec.name} {task_id} --escalate"}
                return _merge(w, {"counters": {unit: counters}})
            if esc and esc["take"] == "auto":
                counters["ladder"].update(escalate={"to": esc["to"], "effort": esc["effort"], "taken_by": "auto"},
                                          escalated=True)
            return _merge(route("RETRY", s.retry[0], ladder=shown), {"counters": {unit: counters}},
                          contest_retry(spec, unit, state))
        return spent("retry_budget")
    if verdict == Verdict.BACK:
        target = judged.get("back_to")
        if not target or target not in g.back_targets:
            return to_human("escalation", "back_target_not_allowed")
        again = blocksmod.repeating(state, unit, blocksmod.blocked_on(u, judged.get("blockers")))
        if again:  # RBP-B1: a criterion an earlier visit ended blocked on pauses the run; no loop count is charged
            visit = int(((state.get("visits") or {}).get(unit) or {}).get("visit", 1))
            payload = pause_payload(spec, unit, "escalation", "block_repeat", state, task_id, judged.get("blockers"),
                                    block_repeat=blocksmod.entries(state, unit, again, visit, visit_cost))
            return _merge(route("ESCALATE", s.escalate[0], kind="escalation"), {"pause": {unit: payload}})
        if int(loops.get(target, 0)) >= g.loop_budget:
            return spent("loop_budget")
        loops[target] = int(loops.get(target, 0)) + 1
        visits = (state.get("visits") or {}).get(target) or {}
        if g.judge is None and g.on_fail == "back":  # HUM-B16: one numbered line for each finding
            reason = "\n".join(f"{n}. {_finding_line(b)}" for n, b in enumerate(judged.get("blockers") or [], 1)) \
                or "sent back"
        else:
            reason = "; ".join(b.get("problem", "") for b in judged.get("blockers") or []) or "sent back"
        return _merge(clear_from(spec, target, state),
                      route("BACK", flow.entry_node(spec, target)),
                      {"counters": {unit: {**counters, "retries": 0, "infra": 0, "loops": loops}},
                       "visits": {target: {"visit": int(visits.get("visit", 1)) + 1, "reason": reason, "from": unit,
                                           "entered_from": f"back:{unit}"}}})
    if verdict == Verdict.PROCEED:
        try:  # the route is picked before any approval pause (CMP-B10 to CMP-B16)
            p = pick(spec, unit, state)
        except RouteFault as exc:
            return _merge(route("STOP", s.stop[0]), {"run": {"stopped": {"reason": "route", "unit": unit,
                                                                         "detail": str(exc)}}})
        extra = {"pick": p} if p else {}
        if mapping.concurrent(spec, unit) and att.get("item"):  # an item of a concurrent map has passed (MAP-B10)
            if g.approval:
                return to_human("approval", "approval", **extra)
            return _merge(route("NEXT", s.retry[0], item=att.get("item")), mapping.passed_item_write(unit, att["item"]))
        if g.approval and not att.get("map_done"):  # a concurrent map's approval was given item by item
            return to_human("approval", "approval", **extra)
        nxt = mapping.advance(spec, unit, state)
        if nxt is not None:  # a map's next item runs the unit's own step node again (MAP-B8, MAP-B9, MAP-B10)
            return _merge(route("NEXT", s.retry[0], item=att.get("item")), nxt)
        return _merge(route("PROCEED", flow.entry_node(spec, p["target"]) if p else s.proceed[0], **extra),
                      mapping.passed_write(spec, unit, state))
    return to_human("escalation", judged.get("reason") or "escalate")


# ---------------------------------------------------------------------------------------------
# Human decisions (HUM-B12)


class DecisionRefused(ValueError):
    pass


def _killed_pause(state: Mapping[str, Any], unit: str) -> bool:
    pause = (state.get("pause") or {}).get(unit) or {}
    return pause.get("kind") == "escalation" and pause.get("reason") == "command_killed"


def _busy_pause(state: Mapping[str, Any], unit: str) -> bool:
    """TRN-B9: the unit is paused for a wait for the machine's turn that was spent."""
    pause = (state.get("pause") or {}).get(unit) or {}
    return pause.get("kind") == "escalation" and pause.get("reason") == "machine_busy"


def check_decision(spec: WorkflowSpec, unit: str, state: Mapping[str, Any], d: Decision, *,
                   human_cap: int = HUMAN_CAP, command_killed_cap: int = 2) -> None:
    """HUM-B13: refuse before anything is written."""
    g = spec.units[unit].gate
    path = list(((state.get("run") or {}).get("path") or {}).get("units") or [])
    u = spec.units[unit]
    pause_kind = str(((state.get("pause") or {}).get(unit) or {}).get("kind") or "")
    if d.word == "event":
        if u.wait is None:
            raise DecisionRefused("event: is only accepted at a wait")
        if d.name != u.wait.event:
            raise DecisionRefused(f"this wait takes event:{u.wait.event}=<value>, not {d.name!r}")
        try:
            ok = bool(u.wait.check.resolve()(d.value or ""))
        except Exception as exc:  # noqa: BLE001 - a check that raises does not pass
            raise DecisionRefused(f"the wait's check raised {type(exc).__name__}") from None
        if not ok:
            raise DecisionRefused(f"the wait's check does not accept {d.name}={d.value}")
        return
    if d.word == "answer":
        raise DecisionRefused("answer: is only accepted at an ask")
    if pause_kind == "event_wait" and d.word != "stop":  # HUM-B4: a wait is not passable by word
        raise DecisionRefused(f"a wait passes only on event:{u.wait.event if u.wait else '<name>'}=<value>; "
                              "`stop` ends the run")
    if pause_kind == "input" and d.word not in ("proceed", "stop"):
        raise DecisionRefused("an ask accepts answer:<name>=<value>, proceed and stop")
    if pause_kind == "breakpoint" and d.word not in ("proceed", "stop"):
        raise DecisionRefused("a breakpoint accepts proceed and stop")
    if d.word == "back" and d.unit not in g.back_targets:
        raise DecisionRefused(f"back:{d.unit} is not a back target of {unit}")
    if d.word in ("back", "rewind") and d.unit and flow.block_of(spec, d.unit) and \
            flow.block_of(spec, d.unit) != flow.block_of(spec, unit):
        raise DecisionRefused(f"{d.unit} is a branch of {flow.block_of(spec, d.unit)}; name the block")
    if d.word == "rewind" and d.unit not in path:
        raise DecisionRefused(f"rewind:{d.unit}: {d.unit} was not completed on this path")
    if d.word == "retry" and _killed_pause(state, unit):
        spent = int(((state.get("counters") or {}).get(unit) or {}).get("command_killed", 0))
        if spent >= command_killed_cap:
            raise DecisionRefused(f"the command_killed_retries cap of {command_killed_cap} is spent on {unit}; "
                                  "answer proceed, back:<unit> or stop")
    human = int(((state.get("counters") or {}).get(unit) or {}).get("human", 0))
    if d.word == "retry" and _busy_pause(state, unit):  # TRN-B14: it charges nothing, so no cap applies
        return
    if d.word in ("retry", "rewind") and human >= human_cap:
        raise DecisionRefused(f"the human cap of {human_cap} is spent on {unit}")


FEEDBACK_LIMIT = 8_000
RULINGS_ACTIVE = 10
RULINGS_CHARS = 16_000


def active_rulings(spec: WorkflowSpec, state: Mapping[str, Any], unit: str) -> list[str]:
    """RRN-B14, RRN-B15: rulings in force for `unit`: named by `applies_to`, else given at it or an earlier unit."""
    order = flow.effective_order(spec)
    out = []
    for r in (state.get("rulings") or {}).values():
        if not isinstance(r, dict) or r.get("revoked_at"):
            continue
        applies = list(r.get("applies_to") or [])
        if applies:
            hit = unit in applies
        else:
            at = str(r.get("given_at") or "")
            hit = unit == at or (at in order and unit in order and order.index(unit) >= order.index(at))
        if hit:
            out.append(str(r.get("text") or ""))
    return out


def decision_target(spec: WorkflowSpec, unit: str, d: Decision) -> str:
    """The unit a decision's feedback reaches (RRN-B14, RRN-B15)."""
    if d.word == "proceed":
        nxt = flow.successors(spec, unit).proceed[0]
        return nxt.rsplit(".", 1)[0] if nxt.endswith(".step") else unit
    if d.word in ("back", "rewind") and d.unit:
        return d.unit
    return unit


def check_rulings(state: Mapping[str, Any], new_text: str | None, revoke: Sequence[str]) -> None:
    """RRN-B16, RRN-B17, RRN-B18, RRN-B14, RRN-B15: unknown revoke ids, and the limits of 10 active rulings and 16 000 characters."""
    rulings = {k: v for k, v in (state.get("rulings") or {}).items() if isinstance(v, dict)}
    for rid in revoke:
        if rid not in rulings or rulings[rid].get("revoked_at"):
            raise DecisionRefused(f"--revoke-ruling {rid}: no active ruling with that id")
    active = [(k, v) for k, v in rulings.items() if not v.get("revoked_at") and k not in revoke]
    if new_text is None:
        return
    chars = sum(len(str(v.get("text") or "")) for _, v in active) + len(new_text)
    if len(active) + 1 > RULINGS_ACTIVE or chars > RULINGS_CHARS:
        oldest = min(active, key=lambda kv: str(kv[1].get("at") or ""))[0] if active else "-"
        raise DecisionRefused(f"rulings over their limit ({RULINGS_ACTIVE} active, {RULINGS_CHARS} characters); "
                              f"revoke one first, the oldest is {oldest}")


def ruling_writes(state: Mapping[str, Any], payload: Mapping[str, Any], given_at: str) -> dict[str, Any]:
    """The `rulings` channel write of one resume: a new ruling and any revocations (RST (moved) `Ruling`)."""
    now = datetime.now(UTC).isoformat(timespec="seconds")
    w: dict[str, Any] = {rid: {"revoked_at": now, "revoked_by": payload.get("caller")}
                         for rid in payload.get("revoke") or []}
    r = payload.get("ruling")
    if r and payload.get("feedback"):
        rid = f"r{len(state.get('rulings') or {}) + 1}"
        w[rid] = {"id": rid, "text": str(payload["feedback"]), "given_at": given_at,
                  "applies_to": list(r.get("applies_to") or []), "by": payload.get("caller"), "at": now}
    return w


def apply_deadline(spec: WorkflowSpec, unit: str, state: Mapping[str, Any], task_id: str,
                   payload: Mapping[str, Any] | None = None) -> dict[str, Any]:
    """FLX-B8: what `resume --apply-deadline` does to an overdue wait or ask. `defaults` (an ask only) goes on
    as a person's complete answers do; `payload` carries the completed answers the resume built (ASK-B10)."""
    dl = flow.deadline_of(spec, unit)
    assert dl is not None
    s = flow.successors(spec, unit)
    how = dl[1]
    if how == "defaults":
        w = _apply(spec, unit, state, {**(payload or {}), "decision": "proceed"})
        w["route"][unit]["by"] = "deadline"
        return w
    if how == "stop":
        return {"route": {unit: {"token": "STOP", "node": s.stop[0], "by": "deadline"}}, "pause": {unit: None},
                "run": {"stopped": {"reason": "deadline", "unit": unit, "detail": "on_deadline: stop"}}}
    if how == "escalate":  # the pause becomes an escalation a person answers with the usual decisions
        payload = pause_payload(spec, unit, "escalation", "deadline", state, task_id)
        return {"route": {unit: {"token": "ESCALATE", "node": s.escalate[0], "by": "deadline", "kind": "escalation"}},
                "pause": {unit: payload}}
    node = flow.deadline_node(spec, unit)
    assert node is not None
    return {"route": {unit: {"token": "DEADLINE", "node": node, "by": "deadline"}}, "pause": {unit: None},
            "feedback": {how: {"text": f"`{unit}` got no answer before its deadline.", "as": "notes"}}}


def apply_decision(spec: WorkflowSpec, unit: str, state: Mapping[str, Any], payload: Mapping[str, Any]
                   ) -> dict[str, Any]:
    if payload.get("decision") == "deadline":
        return apply_deadline(spec, unit, state, str((state.get("request") or {}).get("task_id") or ""), payload)
    if payload.get("decision") == "usage_limit":  # DUR-B12: the session the limit ended runs again, nothing counted
        held = (state.get("attempts") or {}).get(unit) or {}
        at_judge = held.get("usage_limit_stage") == "judge"
        node = flow.node_names(unit)[1 if at_judge else 0]
        w = {"route": {unit: {"token": "RETRY", "node": node, "by": "person", "scope": None}}, "pause": {unit: None}}
        if at_judge:  # the rerun judge must not read the cause again
            w["attempts"] = {unit: {"escalate": None, "usage_limit_resets_at": None, "usage_limit_stage": None}}
        return w
    w = _apply(spec, unit, state, payload)
    d = Decision.parse(str(payload.get("decision", "")))
    rulings = ruling_writes(state, payload, decision_target(spec, unit, d))
    if rulings:
        w["rulings"] = rulings
    return w


def _apply(spec: WorkflowSpec, unit: str, state: Mapping[str, Any], payload: Mapping[str, Any]) -> dict[str, Any]:
    d = Decision.parse(str(payload.get("decision", "")))
    s = flow.successors(spec, unit)
    # `--ruling` makes the text a ruling instead of one-time feedback; a rewind's text is still its visit reason
    feedback = payload.get("feedback") or None
    one_time = None if payload.get("ruling") else feedback
    counters = dict((state.get("counters") or {}).get(unit) or {})

    def route(token: str, node: str) -> dict[str, Any]:
        return {"route": {unit: {"token": token, "node": node, "by": "person", "scope": None}}, "pause": {unit: None}}

    if d.word == "proceed":
        held = ((state.get("attempts") or {}).get(unit) or {}).get("item")
        if mapping.concurrent(spec, unit) and held:  # a person passed one item of a concurrent map: that item alone
            return _merge(route("NEXT", s.retry[0]), mapping.passed_item_write(unit, held))
        more = mapping.advance(spec, unit, state)
        if more is not None:  # a person passed one item of a map; the next item runs
            return _merge(route("NEXT", s.retry[0]), more)
        picked = ((state.get("route") or {}).get(unit) or {}).get("pick")  # made before the approval pause
        nxt = flow.entry_node(spec, picked["target"]) if picked else s.proceed[0]
        w = _merge(route("PROCEED", nxt), mapping.passed_write(spec, unit, state))
        if picked:
            w["route"][unit]["pick"] = picked
        nxt_unit = nxt.rsplit(".", 1)[0] if nxt.endswith(".step") else None
        if one_time and nxt_unit:
            w["feedback"] = {nxt_unit: {"text": one_time, "as": "notes"}}
        if payload.get("council_decision") is not None:  # CNL-B13: a person's answer is the council's decision
            chosen = str(payload["council_decision"])
            held = _json_or(((state.get("values") or {}).get(unit) or {}).get("tally"))
            tally = {**(held if isinstance(held, dict) else {}), "outcome": chosen, "chosen_by": "person"}
            w["values"] = {unit: {"decision": chosen, "tally": json.dumps(tally, sort_keys=True), "tally.outcome": chosen}}
        if payload.get("answers") is not None:  # ASK-B5, ASK-B6: the answers file is the unit's one artifact
            w["artifacts"] = {unit: {"answers": str(payload.get("answers_path") or "")}}
            w["values"] = {unit: {str(k): ", ".join(map(str, v)) if isinstance(v, list) else str(v)
                                  for k, v in dict(payload["answers"]).items()}}
        return w
    if d.word == "event":  # HUM-B4: the delivered value passed the wait's check before this node ran
        return _merge(route("PROCEED", s.proceed[0]), {"values": {unit: {str(d.name): str(d.value or "")}}})
    if d.word == "retry" and _killed_pause(state, unit):  # KIL-B9, KIL-B14: the killed commands run alone, no step
        counters.update(command_killed=int(counters.get("command_killed", 0)) + 1,
                        human=int(counters.get("human", 0)) + 1)
        w = _merge({"route": {unit: {"token": "RETRY", "node": flow.node_names(unit)[1], "by": "person",
                                     "scope": None}}, "pause": {unit: None}},
                   {"counters": {unit: counters}, "attempts": {unit: {"alone": True}}})
        return w
    if d.word == "retry" and _busy_pause(state, unit):  # TRN-B14: the commands run alone in their turn, no step, no charge
        return _merge({"route": {unit: {"token": "RETRY", "node": flow.node_names(unit)[1], "by": "person",
                                        "scope": None}}, "pause": {unit: None}},
                      {"attempts": {unit: {"alone": True}}})
    if d.word == "retry":
        held = counters.get("ladder") or {}
        if payload.get("escalate") and held.get("offer"):  # the person took the offer: it spends a retry (E5)
            counters.update(retries=int(counters.get("retries", 0)) + 1, human=int(counters.get("human", 0)) + 1)
            counters["ladder"] = {**{k: v for k, v in held.items() if k != "offer"}, "escalated": True,
                                  "escalate": {**held["offer"], "taken_by": "person"}}
            return _merge(route("RETRY", s.retry[0]), {"counters": {unit: counters}},
                          {"feedback": {unit: {"text": one_time, "as": "feedback"}}} if one_time else {})
        counters.update(retries=0, human=int(counters.get("human", 0)) + 1, infra=0)
        # a person's retry starts the visit at rung 0 (LAD-B11); an escalation of this visit stays spent (E9)
        counters["ladder"] = {"visit": held.get("visit"), "item": held.get("item"), "rung": 0,
                              "escalated": True} if held.get("escalated") else None
        w = _merge(route("RETRY", s.retry[0]), {"counters": {unit: counters}})
        if one_time:
            w["feedback"] = {unit: {"text": one_time, "as": "feedback"}}
        return w
    if d.word in ("back", "rewind") and d.unit:
        visits = (state.get("visits") or {}).get(d.unit) or {}
        human = int(counters.get("human", 0)) + (1 if d.word == "rewind" else 0)
        w = _merge(clear_from(spec, d.unit, state), route(d.word.upper(), flow.entry_node(spec, d.unit)),
                   {"visits": {d.unit: {"visit": int(visits.get("visit", 1)) + 1,
                                        "reason": feedback or f"{d.word} by a person", "from": unit,
                                        "entered_from": f"{d.word}:{unit}"}}})
        w["counters"] = {**w.get("counters", {}),
                         unit: {**counters, "human": human, "loops": {}, "command_killed": 0}}
        return w
    return _merge(route("STOP", s.stop[0]), {"run": {"stopped": {"reason": "person", "unit": unit,
                                                                 "detail": "stop"}}})
