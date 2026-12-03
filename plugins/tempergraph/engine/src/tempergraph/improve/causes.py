"""Cause codes from run-log names and numbers only, each classed and given a side (SIL-B11, SIL-B12 to SIL-B16).

No model call and no text: a cause is derived from record kinds, enums, counts and criterion ids. A code may
carry one `:<detail>` part (a refusal class, a criterion id, an infra cause, a pause cause).
"""

from __future__ import annotations

import re
from collections.abc import Iterable, Mapping, Sequence
from dataclasses import dataclass
from typing import Any, Literal

from tempergraph.improve import params
from tempergraph.model import flow

Klass = Literal["fault", "infra", "designed"]


@dataclass(frozen=True, kw_only=True)
class Cause:
    klass: Klass
    side: str  # engine, workflow, executor, host; `executor` becomes `executor:<name>` on the finding
    remedy: str
    rate: bool = False  # FRC-B16: a detector that fires at a fixed rate; its count is held to a share of threads


# The base code (before any `:`) decides the class, the side and the fixed remedy text.
CAUSES: dict[str, Cause] = {
    "tool_access": Cause(klass="fault", side="workflow",
                         remedy="Declare the tool or command the step needed in the unit's tools or allow-list"),
    "grant_missing": Cause(klass="fault", side="workflow",
                           remedy="Declare the granted capability on the unit; the grant stood in for it"),
    "grant_unused": Cause(klass="designed", side="workflow", remedy="Recorded only: the grant was never called"),
    "retries_spent": Cause(klass="fault", side="workflow",
                           remedy="Tighten the prompt or the check named by the blockers; the retry budget ran out"),
    "loop_budget_spent": Cause(klass="designed", side="workflow",
                               remedy="Recorded only: the gate's loop budget of trips back ran out, as designed"),
    "retry_burst": Cause(klass="fault", side="workflow",
                         remedy="Three or more retries in one visit: the prompt or check of the unit misses a rule"),
    "judge_blocked": Cause(klass="fault", side="workflow",
                           remedy="The step keeps missing this criterion: state it in the prompt or add a check"),
    "check_fail": Cause(klass="fault", side="workflow", rate=True,
                        remedy="The step's output fails the deterministic check; say what it checks in the prompt"),
    "gap_escalation": Cause(klass="fault", side="workflow",
                            remedy="The judge could not grade a criterion: give it a reference or a check"),
    "blocked_without_check": Cause(klass="fault", side="workflow",
                                   remedy="A BLOCKED pause with an empty check: add a check that tests the blocker"),
    "blocked": Cause(klass="designed", side="workflow", remedy="Recorded only: a designed BLOCKED pause"),
    "no_change": Cause(klass="fault", side="workflow",
                       remedy="The judge found no change since the last attempt: the step cannot fix this alone"),
    "escalation": Cause(klass="fault", side="workflow", remedy="An escalation with an unlisted reason"),
    "refused": Cause(klass="fault", side="workflow", remedy="A permission was refused: declare it or narrow the step"),
    "skill_undeclared": Cause(klass="fault", side="workflow",
                              remedy="The step called a skill it does not declare: declare it as `skill:` or take "
                                     "its name out of the prompt"),
    "step_timeout": Cause(klass="fault", side="workflow",
                          remedy="The step ran out of time: split it or raise its timeout"),
    "agent_decided": Cause(klass="fault", side="workflow",
                           remedy="An agent answered this pause on its own: add a check or an environmental cause"),
    "answer_overrode": Cause(klass="fault", side="workflow",
                             remedy="A decision let this gate's failure through: add or tighten the check or gate "
                                    "criterion that it overrode"),
    "upstream_confirmed": Cause(klass="fault", side="workflow",
                                remedy="A decision confirmed an upstream claim: strengthen the gate criterion or "
                                       "check of the claimed unit so the fault is caught there"),
    "retry_passed_unchanged": Cause(klass="fault", side="workflow",
                                    remedy="A retry passed with nothing changed: the check or gate criterion gives "
                                           "different answers for one result; make it decide the same way each time"),
    "retry_same_failure": Cause(klass="fault", side="workflow",
                                remedy="A retry paused at the same unit again: the check or gate criterion cannot "
                                       "be met by retrying; change what it asks"),
    "resume_no_progress": Cause(klass="fault", side="engine",
                                remedy="A resume started no work and ended where it began: report the engine's "
                                       "resume of this thread state"),
    "pushback": Cause(klass="fault", side="workflow",
                      remedy="A person rewound, ruled or declined: the gate let this through"),
    "tool_repeat": Cause(klass="fault", side="workflow",
                         remedy="The step repeated the same failing call: say in the prompt how to recover"),
    "idle_burn": Cause(klass="fault", side="workflow", rate=True,
                       remedy="Tokens were spent for minutes with no workspace write: narrow the step or its context"),
    "shell_for_files": Cause(klass="fault", side="workflow",
                             remedy="The step used the shell for file reads: prefer the declared file tools"),
    "context_bloat": Cause(klass="fault", side="workflow", rate=True,
                           remedy="The session's context grew past its usual size: split the step or trim inputs"),
    "declared_unused": Cause(klass="designed", side="workflow",
                             remedy="Recorded only: a declared skill or subagent type is never called"),
    "subagent_heavy": Cause(klass="designed", side="workflow",
                            remedy="Recorded only: subagents carry most of the session's tokens"),
    "timeout": Cause(klass="fault", side="workflow", remedy="The session timed out: see its shape and split the step"),
    "judge_unread_pass": Cause(klass="fault", side="workflow",
                               remedy="The judge passed without opening a changed path: tell it what to read"),
    "judge_partial_read": Cause(klass="fault", side="workflow",
                                remedy="The judge graded after opening only part of the change: "
                                       "tell it what to read, or give it a stronger model"),
    "retry_same_path": Cause(klass="fault", side="workflow", rate=True,
                             remedy="The retry repeated the previous attempt: give the step what it needs to change"),
    "binding_shift": Cause(klass="fault", side="workflow",
                           remedy="Re-score the judge on its calibration cases and review the gate for the new binding"),
    "outcome_unmet": Cause(klass="fault", side="workflow",
                           remedy="The outcome judge found this final criterion unmet: a gate let the gap through"),
    "outcome_escape": Cause(klass="fault", side="workflow",
                            remedy="A gate let a run through that a person sent back after review: "
                                   "tighten the gate that serves this unit"),
    "review_repeat": Cause(klass="fault", side="workflow",
                           remedy="A review category was kept in several sessions or runs of this unit: fix what it names"),
    "check_repeat": Cause(klass="fault", side="workflow",
                          remedy="The same check failure twice although the step changed files: "
                                 "a person decides whether the check, the environment or the prompt is wrong"),
    "trip_back": Cause(klass="designed", side="workflow",
                       remedy="Recorded only: a gate criterion or check sent the run back, as designed"),
    "attempt_cap": Cause(klass="fault", side="workflow",
                         remedy="Tighten the gate criterion or check that keeps sending the run back, "
                                "or raise the run's attempt cap"),
    "finalizer_undelivered": Cause(klass="fault", side="workflow",
                                   remedy="Fix the finalizer or its environment so the last stage delivers"),
    "judge_unparsed": Cause(klass="fault", side="engine", remedy="The judge's answer could not be parsed twice"),
    "guard": Cause(klass="fault", side="engine", remedy="The independence guard discarded a judgement"),
    "engine_error": Cause(klass="fault", side="engine", remedy="The engine recorded an internal error"),
    "unknown_tool_name": Cause(klass="fault", side="executor",
                               remedy="The executor reported a tool name outside the view catalog"),
    "executor_error": Cause(klass="fault", side="executor", remedy="The executor reported an error kind it should not"),
    "infra": Cause(klass="infra", side="engine", remedy="Recorded only: an infrastructure failure"),
    "slow_host": Cause(klass="infra", side="host", remedy="Recorded only: the host is slow"),
    "auth": Cause(klass="infra", side="host", remedy="Recorded only: the executor is not signed in"),
    "environmental": Cause(klass="infra", side="host", remedy="Recorded only: the environment failed a check"),
    "approval": Cause(klass="designed", side="workflow", remedy="Recorded only: a designed approval"),
    "upstream": Cause(klass="designed", side="workflow", remedy="Recorded only: an upstream dependency paused it"),
    "usage_limit": Cause(klass="infra", side="host",
                         remedy="Recorded only: the account's usage limit refused the session"),
    "input": Cause(klass="designed", side="workflow", remedy="Recorded only: a designed pause for a person's input"),
    "person_stop": Cause(klass="designed", side="workflow", remedy="Recorded only: a person stopped the run"),
    "cost_cap": Cause(klass="designed", side="workflow", remedy="Recorded only: the run cost cap drained the run"),
}


def cause_of(code: str) -> Cause:
    if code == "timeout:slow_host":  # SRV-B12: the slow-host shape joins SIL's host side
        return Cause(klass="infra", side="host", remedy="Recorded only: the session timed out on a slow host")
    if code == "review_repeat:environment_fault":  # SRV-B26: an environment fault is the host's, never the workflow's
        return Cause(klass="infra", side="host", remedy="Recorded only: reviews kept an environment fault")
    if code == "answer_overrode:environment":  # FRC-B14: a proceed over a failure the check marked environmental
        return Cause(klass="designed", side="workflow",
                     remedy="Recorded only: an operator proceeded over a failure the check marked environmental")
    if code == "review_repeat:request_ambiguous":
        return Cause(klass="designed", side="workflow", remedy="Recorded only: reviews kept an ambiguous request")
    return CAUSES.get(code.split(":", 1)[0], Cause(klass="fault", side="engine", remedy="Unclassified cause"))


def _unit(session_key: str) -> str:
    return str(session_key).split(".", 1)[0]


_WORD = re.compile(r"[^A-Za-z0-9_.:-]")
MAX_FAILED = 20  # CHK-B26's cap: a finding names at most this many failed ids


ID_SHAPE = re.compile(r"^[A-Za-z0-9_.:+\-]{1,64}$")  # ISS-B10: an id, enum or number, never free text

# LFF-B7: the fact each cause gives its finding (the others give none); `sessions` for each digest cause but one
_FAILED_CAUSES = ("check_fail", "retries_spent", "upstream_confirmed", "retry_passed_unchanged", "retry_same_failure",
                  "resume_no_progress")
_SESSION_CAUSES = ("tool_repeat", "idle_burn", "shell_for_files", "context_bloat", "subagent_heavy",
                   "skill_undeclared", "timeout", "judge_unread_pass", "judge_partial_read", "retry_same_path")
CAUSE_FACTS: dict[str, str] = {
    **dict.fromkeys(_FAILED_CAUSES, "failed"), "engine_error": "errors", **dict.fromkeys(_SESSION_CAUSES, "sessions"),
}


def _id(value: Any) -> str:
    """A criterion id, or "" for a value that is no id (ISS-B10): ids only reach a finding, never a message, a place
    or a fix, and a value with a space or an `@` is left out, never squeezed into a word (FFD-B20)."""
    return value if isinstance(value, str) and ID_SHAPE.match(value) else ""
_UNCHANGED = ("prepared", "reused", "attached")  # the workspace actions that say nothing changed (WTR-B28)


def _median(values: list[float]) -> float | None:
    if not values:
        return None
    v = sorted(values)
    mid = len(v) // 2
    return v[mid] if len(v) % 2 else (v[mid - 1] + v[mid]) / 2


def _answers(seg: Sequence[Mapping[str, Any]], ivs: Sequence[Mapping[str, Any]]) -> list[dict[str, Any]]:
    """FRC-B7 to FRC-B13, FRC-B15: the findings of the decisions that answered a pause and started this segment. A
    row that lacks the fact a cause needs (`answered`, `item`) makes no finding of that cause."""
    from tempergraph.improve.pause_facts import OPERATOR_REASONS

    groups: dict[tuple[str, str, str], list[Mapping[str, Any]]] = {}

    def put(unit: str, code: str, iv: Mapping[str, Any], from_unit: str = "") -> None:
        groups.setdefault((unit, code, from_unit), []).append(iv)

    def named(r: Mapping[str, Any], unit: str, child: str, item: str) -> bool:
        return str(r.get("unit") or "") == unit and str(r.get("child") or "") == child \
            and str(r.get("item") or "") == item

    workspace = next((r for r in seg if r.get("kind") == "workspace" and r.get("mode") != "in_place"
                      and r.get("action") in (*_UNCHANGED, "external_change")), None)
    worked = any(r.get("kind") in ("attempt_start", "script") for r in seg)
    ended = next((r for r in reversed(seg) if r.get("kind") == "run_exit"), None)
    idle: list[Mapping[str, Any]] = []  # the decisions of a segment that went nowhere
    for iv in ivs:
        word = str(iv.get("decision") or "")
        base, _, target = word.partition(":")
        unit = str(iv.get("unit") or "")
        a = iv.get("answered")
        if not unit or not base or ("item" not in iv and not isinstance(a, Mapping)):
            continue  # no decision at a pause: a deadline row, an infra re-open, a row of an older engine
        reason = _WORD.sub("", str(iv.get("cause") or iv.get("pause_kind") or ""))[:80]
        if isinstance(a, Mapping):
            if base == "proceed":
                kind = None
                if a.get("check") == "FAIL" and a.get("environmental") is False:
                    kind = "check"
                elif a.get("check") == "FAIL" and a.get("environmental") is True:
                    kind = "environment"
                elif a.get("gap") is True or iv.get("cause") == "unresolved_gap":
                    kind = "gap"
                elif iv.get("pause_kind") == "budget":
                    kind = "budget"
                if kind:
                    put(unit, f"answer_overrode:{kind}", iv)
            elif base == "back" and target and a.get("claim") == target:
                put(target, f"upstream_confirmed:{target}", iv, from_unit=unit)
        if "item" not in iv or base == "stop":
            continue
        owner, _, inner = unit.rpartition("/")
        item = "" if iv.get("item") in (None, "", "none") else str(iv["item"])
        if base == "retry":
            for r in seg:
                if r.get("kind") == "gate" and named(r, inner, owner, item) \
                        and "PROCEED" in (r.get("token"), r.get("verdict")):
                    if workspace is not None and workspace.get("action") in _UNCHANGED and reason:
                        put(unit, f"retry_passed_unchanged:{reason}", iv)
                    break
                if r.get("kind") == "pause" and named(r, inner, owner, item):
                    put(unit, "retry_same_failure", iv)
                    break
        if not worked and ended is not None and (
                ended.get("exit_code") == 4 or any(
                    r.get("kind") == "pause" and named(r, inner, owner, item)
                    and str(r.get("reason") or r.get("pause_kind") or "") == str(iv.get("cause") or "")
                    for r in seg)):
            idle.append(iv)
    if idle:
        groups[(str(idle[0].get("unit")), "resume_no_progress", "")] = idle
    out = []
    for (unit, code, from_unit), rows in groups.items():
        facts = [r["answered"] for r in rows if isinstance(r.get("answered"), Mapping)]
        f: dict[str, Any] = {"unit": unit, "cause": code, "count": 1 if code == "resume_no_progress" else len(rows)}
        crit: dict[str, int] = {}
        for fact in facts:
            ids = {str(x) for k in ("failed", "blockers") for x in (fact.get(k) if isinstance(fact.get(k), list)
                                                                    else ())}
            for cid in ids:
                crit[cid] = crit.get(cid, 0) + 1
        if code.startswith("answer_overrode"):
            f["criteria"] = dict(sorted(crit.items()))
            f["items"] = len({str(r["item"]) for r in rows if r.get("item") not in (None, "", "none")})
        elif crit:  # FFD-B20: the ids the decisions' answered facts name, for the filing rule to read
            f["failed"] = sorted({_id(c) for c in crit} - {""})[:MAX_FAILED]
        if from_unit:
            f["from_unit"] = from_unit
        decisions: dict[str, int] = {}
        reasons: dict[str, int] = {}
        waits = []
        for r in rows:
            w = str(r.get("decision") or "").split(":", 1)[0]
            decisions[w] = decisions.get(w, 0) + 1
            given = r.get("operator_reason")
            why = given if given in OPERATOR_REASONS else "not given"
            reasons[why] = reasons.get(why, 0) + 1
            if isinstance(r.get("wait_s"), int | float) and not isinstance(r.get("wait_s"), bool):
                waits.append(float(r["wait_s"]))
        out.append({**f, "decisions": decisions, "reasons": reasons, "wait_s_median": _median(waits)})
    return out


def derive(records: Sequence[Mapping[str, Any]], interventions: Iterable[Mapping[str, Any]] = (),
           grants: Iterable[Mapping[str, Any]] = (), *,
           starter: Mapping[str, Any] | None = None) -> list[dict[str, Any]]:
    """Causes of one segment: `{unit, cause, count, executor?, child?, class?}` with no text. A record of a
    sub-workflow child's unit carries `child` (the unit's path), so a child's unit and a parent's unit of one name keep
    their own causes (SWF-B9). `starter` is the caller of the thread's first `run_started`: an `agent_decided` finding
    carries class `designed` when the deciding caller has the same host and recorded host session, else `fault`
    (FRC-B6)."""
    out: dict[tuple[str, str, str, str], int] = {}
    classes: dict[tuple[str, str, str, str], str] = {}
    versions: dict[tuple[str, str, str, str], str] = {}  # executor causes carry the CLI version (SIL-AC4)
    child = ""  # the path of the child the record being read belongs to; empty for the run's own units

    def add(unit: str, code: str, executor: str = "", version: str = "", n: int = 1) -> None:
        key = (child, unit, code, executor)
        out[key] = out.get(key, 0) + n  # `n` may be 0: the finding stands with a count of none
        if version:
            versions[key] = version

    retries: dict[tuple[str, str], int] = {}
    checks: dict[tuple[str, str], Mapping[str, Any]] = {}
    trips: list[dict[str, Any]] = []  # FRC-B1: one per gate verdict `BACK`; the last one is the open trip
    finalized: Mapping[str, Any] = {}  # FRC-B3: the finalizer's recorded result
    open_fails: dict[tuple[str, str, str], int] = {}  # FRC-B17: failing checks not yet repaired, by (child, unit, item)
    unrepaired: set[tuple[str, str]] = set()  # (child, unit) with a failure a pause or a new visit cut off
    pending: dict[tuple[str, str, str], list[str]] = {}  # FRC-B19: judge blocks the gate has not yet answered
    held: dict[tuple[str, str, str], list[str]] = {}  # FRC-B19: blocks whose gate said BACK and did not route back

    def settle(child: str, unit: str, blocks: Sequence[str], sent_back: bool) -> None:
        for cid in blocks:
            key = (child, unit, f"judge_blocked:{cid}", "")
            classes[key] = "designed" if sent_back and classes.get(key, "designed") == "designed" else "fault"
    failed_ids: dict[tuple[str, str, str, str], set[str]] = {}  # FFD-B20: the ids a finding names, by finding key
    error_classes: dict[tuple[str, str, str, str], set[str]] = {}  # LFF-B1: the classes of a unit's engine errors
    last_failed: dict[tuple[str, str], set[str]] = {}  # the failed ids of the unit's last check record
    last_blockers: dict[tuple[str, str], set[str]] = {}  # the blockers of the unit's last judgement record
    for r in records:
        kind = r.get("kind")
        child = str(r.get("child") or "")
        unit = str(r.get("unit") or _unit(str(r.get("session_key") or "")))
        own = (child, unit)
        item_key = "" if r.get("item") in (None, "", "none") else str(r["item"])
        if kind == "gate" and (blocks := pending.pop((child, unit, item_key), None)):
            if r.get("verdict") == "BACK" and r.get("token") != "BACK":  # the pause that follows says why not
                held[(child, unit, item_key)] = blocks
            else:
                settle(child, unit, blocks, r.get("verdict") == "BACK")
        elif kind == "pause" and (blocks := held.pop((child, unit, item_key), None)):
            # FRC-B19, FRC-B20: a verdict BACK that the spent loop budget kept from routing is still the trip back
            settle(child, unit, blocks, r.get("pause_kind") == "budget" and r.get("reason") == "loop_budget")
        if kind == "check" and r.get("result") == "PASS":
            open_fails.pop((child, unit, item_key), None)
        elif kind == "pause" and open_fails.pop((child, unit, item_key), None):
            unrepaired.add(own)
        elif kind == "unit_entered":
            for k in [k for k in open_fails if k[:2] == own]:
                del open_fails[k]
                unrepaired.add(own)
        if kind == "gate" and r.get("verdict") == "BACK" and r.get("token") == "BACK":
            node = str(r.get("route_target") or "")
            trips.append({"child": child, "unit": unit, "to": flow.entry_unit(node) or "", "visited": set(), "count": 0})
        elif trips and kind == "unit_entered":
            t = trips[-1]
            if r.get("entered_from") == f"back:{t['unit']}":
                t["to"] = unit
            if int(r.get("visit") or 1) > 1:
                t["visited"].add(own)  # a unit that ran before the trip back runs again
        elif trips and kind == "agent_run" and own in trips[-1]["visited"]:
            trips[-1]["count"] += 1
        elif kind == "finalize":
            finalized = r
        if kind == "unit_entered":
            retries[own] = 0
        elif kind == "attempt_start" and r.get("session_kind") == "retry":
            retries[own] = retries.get(own, 0) + 1
            if retries[own] == int(params.value("retry_burst.min_retries")):
                add(unit, "retry_burst")
        elif kind == "agent_run" and r.get("usage_limit"):  # FRC-B4: the host's, and nothing else from this session
            add(unit, "usage_limit")
        elif kind == "agent_run":
            if r.get("infra_cause"):
                code = "slow_host" if r["infra_cause"] == "slow_host" else f"infra:{r['infra_cause']}"
                add(unit, code)
            if r.get("timed_out") and not r.get("infra_cause") and r.get("session_kind") in ("step", "retry"):
                add(unit, "step_timeout")
            if r.get("error_kind") == "unknown":
                add(unit, "executor_error:unknown", str(r.get("executor") or ""), str(r.get("cli_version") or ""))
            for name in r.get("unknown_tools") or ():
                add(unit, f"unknown_tool_name:{name}", str(r.get("executor") or ""),
                    str(r.get("cli_version") or ""))
        elif kind == "check":
            checks[own] = r
            listed = r.get("failed")
            ids = {_id(x) for x in listed} - {""} if isinstance(listed, list) else set()
            last_failed[own] = ids if r.get("result") == "FAIL" else set()
            if r.get("result") == "FAIL" and not r.get("environmental"):
                add(unit, f"check_fail:{unit}")
                failed_ids.setdefault((child, unit, f"check_fail:{unit}", ""), set()).update(ids)
                open_fails[(child, unit, item_key)] = open_fails.get((child, unit, item_key), 0) + 1
        elif kind == "judgement":
            last_blockers[own] = {_id(x) for x in r.get("blockers") or ()} - {""}
            for cid in r.get("blockers") or ():
                add(unit, f"judge_blocked:{cid}")
                pending.setdefault((child, unit, item_key), []).append(str(cid))
            if r.get("guard") == "discarded":
                add(unit, "guard:discarded")
        elif kind == "gate" and r.get("verdict") is None and r.get("token") == "ESCALATE":
            add(unit, "judge_unparsed")
        elif kind == "engine_error":
            add(unit, "engine_error")
            cls = r.get("error")
            if isinstance(cls, str) and ID_SHAPE.match(cls):  # LFF-B1: an id, never free text
                error_classes.setdefault((child, unit, "engine_error", ""), set()).add(cls)
        elif kind == "pause":
            pk, reason = str(r.get("pause_kind") or ""), str(r.get("reason") or "")
            if reason == "usage_limit":  # FRC-B4: the refused session already made `usage_limit`
                pass
            elif reason == "tool_access":  # SIL-B14: the gate writes kind `escalation` with this reason
                for t in r.get("tool_access") or [{"class": "unclassified"}]:
                    add(unit, f"tool_access:{t.get('class') or 'unclassified'}")
            elif pk == "input":  # FRC-B5: an ask unit's designed pause
                add(unit, "input")
            elif pk == "budget":
                code = "loop_budget_spent" if reason == "loop_budget" else "retries_spent"
                add(unit, code)
                if code == "retries_spent":  # FFD-B20: the unmet criteria and failed checks the budget ran out on
                    failed_ids.setdefault((child, unit, code, ""), set()).update(
                        last_failed.get(own, set()) | last_blockers.get(own, set()))
            elif pk == "approval":
                add(unit, "approval")
            elif reason == "blocked":
                c = checks.get(own)
                empty = c is None or not str(c.get("evidence") or "").strip()
                add(unit, "blocked_without_check" if empty else "blocked")
            elif reason in ("unresolved_gap", "gap"):
                add(unit, "gap_escalation")
            elif reason == "no_change":
                add(unit, "no_change")
            elif reason == "check_repeat":  # BUD-B16, SIL-B23: the same check failure twice
                add(unit, "check_repeat")
            elif reason.startswith("guard:") or reason in ("refused", "auth", "environmental", "upstream"):
                add(unit, reason)
            elif reason == "unparsed":
                add(unit, "judge_unparsed")
            else:
                add(unit, "gap_escalation" if "gap" in reason else f"escalation:{reason or 'unknown'}")
        elif kind == "run_exit":
            reason = str(r.get("reason") or "")
            if reason == "budget":
                add("", "retries_spent")
            elif reason == "person":
                add("", "person_stop")
            elif reason == "cost_cap":
                add("", "cost_cap")
            elif reason == "attempt_cap" and r.get("exit_code") == 4:  # FRC-B2
                add("", "attempt_cap", n=int(r.get("trips_back", len(trips))))  # CMP-B20's figure
            if r.get("exit_code") == 0 and finalized:  # FRC-B3: names and numbers only, no text of a step or a reason
                outcome = str(finalized.get("outcome") or "")
                if finalized.get("manual_steps") or outcome in ("skipped", "error", "invalid"):
                    add("", f"finalizer_undelivered:{outcome}")
    for (ch, u, _item), blocks in (*pending.items(), *held.items()):  # no gate, or no loop-budget pause, followed
        settle(ch, u, blocks, False)
    for t in trips:  # FRC-B1: the finding of the gate's unit, with the sessions the trip back began
        child = t["child"]
        add(t["unit"], f"trip_back:{t['to']}", n=t["count"])
    unrepaired |= {(k[0], k[1]) for k in open_fails}  # a failure still open at the end of the segment
    child = ""  # an intervention or a grant belongs to the run's own unit of that name
    ivs = list(interventions)
    for iv in ivs:
        c = iv.get("caller") or {}
        rescue = any(t.get("class") == "rescue" for t in iv.get("touches") or [])
        steer = [t for t in iv.get("touches") or [] if t.get("class") == "steer"]
        if rescue and c.get("decided_by") == "agent":
            unit_name = str(iv.get("unit") or "")
            code = f"agent_decided:{iv.get('pause_kind') or 'escalation'}"
            session = str(c.get("host_session") or "")
            same = bool(session) and session == str((starter or {}).get("host_session") or "") \
                and str(c.get("host") or "") == str((starter or {}).get("host") or "")
            key = ("", unit_name, code, "")  # one finding for the group: any decision of another agent makes it a fault
            classes[key] = "designed" if same and classes.get(key, "designed") == "designed" else "fault"
            add(unit_name, code)
        if c.get("decided_by") == "person" and (iv.get("ruling") or any(t.get("action") in ("rewind", "rerun")
                                                                          for t in steer)):
            add(str(iv.get("unit") or ""), "pushback")
    for g in grants:
        add(str(g.get("unit") or ""), f"grant_missing:{g.get('capability') or g.get('prefix')}" if g.get("used")
            else f"grant_unused:{g.get('capability') or g.get('prefix')}")
    return [{"unit": u, "cause": code, "count": n, **({"child": ch} if ch else {}),
            **({"executor": ex} if ex else {}),
            **({"recovered": (ch, u) not in unrepaired} if code.startswith("check_fail:") else {}),
            **({"failed": sorted(failed_ids[(ch, u, code, ex)])[:MAX_FAILED]} if failed_ids.get((ch, u, code, ex))
               else {}),
            **({"errors": sorted(error_classes[(ch, u, code, ex)])[:MAX_FAILED]}
               if error_classes.get((ch, u, code, ex)) else {}),
            **({"class": classes[(ch, u, code, ex)]} if (ch, u, code, ex) in classes else {}),
            **({"executor_version": versions[(ch, u, code, ex)]} if (ch, u, code, ex) in versions else {})}
            for (ch, u, code, ex), n in out.items()] + _answers(records, ivs)
