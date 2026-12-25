"""Cause codes from run-log names and numbers only, each classed and given a side (SIL-B11, SIL-B12 to SIL-B16).

No model call and no text: a cause is derived from record kinds, enums, counts and criterion ids. A code may
carry one `:<detail>` part (a refusal class, a criterion id, an infra cause, a pause cause).
"""

from __future__ import annotations

import dataclasses
import re
from collections.abc import Iterable, Mapping, Sequence
from dataclasses import dataclass
from typing import Any, Literal

from tempergraph.improve import events, params, report_sets
from tempergraph.model import flow

Klass = Literal["fault", "infra", "designed"]


@dataclass(frozen=True, kw_only=True)
class Cause:
    klass: Klass
    side: str  # engine, workflow, executor, host; `executor` becomes `executor:<name>` on the finding
    remedy: str
    rate: bool = False  # FRC-B16: a detector that fires at a fixed rate; its count is held to a share of threads
    detail: str = "id"  # LRF-B9: the type of what follows the first `:` of the code (a type of `report_fields`)


# The type of the detail of a code, by its base (LRF-B9): `id` is the default (a criterion, unit, capability or
# refusal class the run declares or records); the rest are fixed words of the engine or the executor.
DETAIL_TYPES: dict[str, str] = {
    "infra": "enum", "escalation": "enum", "finalizer_undelivered": "enum", "agent_decided": "enum",
    "unknown_tool_name": "tool name", "answer_overrode": "enum", "retry_passed_unchanged": "enum",
    "tool_access": "enum", "guard": "enum", "review_repeat": "enum", "artifact_observation": "enum", "executor_error": "enum", "timeout": "enum",
    "slow_host": "enum", "usage_limit": "enum", "grant_missing": "tool name", "grant_unused": "tool name",
    "defect": "id",  # the last part of its detail, the criterion
}
# A code whose detail is `<head>:<rest>`: the closed words of the head; `DETAIL_TYPES` says what the rest is (PPD-B24).
DETAIL_HEADS: dict[str, tuple[str, ...]] = {"defect": report_sets.DEFECT_KINDS}
# The words the engine writes after the `:` of a code whose detail is an `enum` (LRF-B4, LRF-B9).
DETAIL_WORDS: dict[str, frozenset[str]] = {b: report_sets.detail_words(b) for b, t in DETAIL_TYPES.items()
                                           if t == "enum"}


# The base code (before any `:`) decides the class, the side and the fixed remedy text.
_ENTRIES: dict[str, Cause] = {
    "tool_access": Cause(klass="fault", side="workflow",
                         remedy="Declare the tool or command the step needed in the unit's tools or allow-list"),
    "grant_missing": Cause(klass="fault", side="workflow",
                           remedy="Declare the granted capability on the unit; the grant stood in for it"),
    "grant_unused": Cause(klass="designed", side="workflow", remedy="Recorded only: the grant was never called"),
    "retries_spent": Cause(klass="fault", side="workflow",
                           remedy="Tighten the prompt or the check named by the blockers; the retry budget ran out"),
    "loop_budget_spent": Cause(klass="fault", side="workflow",
                               remedy="Tighten the gate criterion or check that kept sending the run back: "
                                      "its loop budget of trips back ran out"),
    "retry_burst": Cause(klass="fault", side="workflow",
                         remedy="Three or more retries in one visit: the prompt or check of the unit misses a rule"),
    "judge_blocked": Cause(klass="fault", side="workflow",
                           remedy="The step keeps missing this criterion: state it in the prompt or add a check"),
    "check_fail": Cause(klass="fault", side="workflow", rate=True,
                        remedy="The step's output fails the deterministic check; say what it checks in the prompt"),
    "judge_unread_place": Cause(klass="fault", side="workflow",
                                remedy="The judge paused on a place it did not open: tell it which files to read for "
                                       "this criterion, or make the criterion cite a place it can open"),
    "judge_unverifiable": Cause(klass="fault", side="workflow",
                                remedy="The judge graded this criterion UNVERIFIABLE: give it a reference or a check "
                                       "that settles it"),
    "judge_repeated_block": Cause(klass="fault", side="workflow",
                                  remedy="The gate blocked on this criterion in more than one visit: read the "
                                         "repeat facts and decide whether the criterion, the judge or the step "
                                         "needs a change"),
    "judge_flip": Cause(klass="fault", side="workflow",
                        remedy="The judge turned a grade not met into MET with the files it cited unchanged: make "
                               "the criterion decide the same way for the same files"),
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
    "unverified_end": Cause(klass="designed", side="workflow",
                            remedy="Recorded only: the session ended after a failed write, edit or shell call that "
                                   "nothing after it repaired; the session review reads its end"),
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
    "defect": Cause(klass="fault", side="workflow",
                    remedy="A review found a defect after the run passed: tighten the gate criterion or check "
                           "that should have caught it"),
    "review_repeat": Cause(klass="fault", side="workflow",
                           remedy="A review category was kept in several sessions or runs of this unit: fix what it names"),
    "artifact_observation": Cause(klass="fault", side="workflow",
                                  remedy="The artifact review kept this category on this unit and a repeat or a "
                                         "model-free finding corroborates it: read the kept observations with "
                                         "`improve review show` and fix what they name"),
    "check_repeat": Cause(klass="fault", side="workflow",
                          remedy="The same check failure twice although the step changed files: "
                                 "a person decides whether the check, the environment or the prompt is wrong"),
    "trip_back": Cause(klass="fault", side="workflow",
                       remedy="Tighten the gate criterion or check that sent the run back, so the earlier unit's "
                              "output meets it the first time"),
    "attempt_cap": Cause(klass="fault", side="workflow",
                         remedy="Tighten the gate criterion or check that keeps sending the run back, "
                                "or raise the run's attempt cap"),
    "finalizer_undelivered": Cause(klass="fault", side="workflow",
                                   remedy="Fix the finalizer or its environment so the last stage delivers"),
    "answers_undelivered": Cause(klass="fault", side="engine",
                                 remedy="The answers file of the ask unit was missing, unreadable or malformed when a "
                                        "step or judge needed it: find what removed or changed the file"),
    "judge_unparsed": Cause(klass="fault", side="engine", remedy="The judge's answer could not be parsed twice"),
    "guard": Cause(klass="fault", side="engine", remedy="The independence guard discarded a judgement"),
    "engine_error": Cause(klass="fault", side="engine", remedy="The engine recorded an internal error"),
    "unknown_tool_name": Cause(klass="fault", side="executor",
                               remedy="The executor reported a tool name outside the view catalog"),
    "executor_error": Cause(klass="fault", side="executor", remedy="The executor reported an error kind it should not"),
    "infra": Cause(klass="infra", side="engine",
                   remedy="A session failed from its infrastructure (the failed session cause is in the code): "
                          "make the engine or its environment survive it"),
    "slow_host": Cause(klass="infra", side="host", remedy="Recorded only: the host is slow"),
    "auth": Cause(klass="infra", side="host", remedy="Recorded only: the executor is not signed in"),
    "environmental": Cause(klass="infra", side="workflow",
                           remedy="The check failed from its environment: name the check and the environment it "
                                  "needs, and prepare or declare it"),
    "approval": Cause(klass="designed", side="workflow", remedy="Recorded only: a designed approval"),
    "upstream": Cause(klass="designed", side="workflow", remedy="Recorded only: an upstream dependency paused it"),
    "usage_limit": Cause(klass="infra", side="host",
                         remedy="Recorded only: the account's usage limit refused the session"),
    "input": Cause(klass="designed", side="workflow", remedy="Recorded only: a designed pause for a person's input"),
    "person_stop": Cause(klass="designed", side="workflow", remedy="Recorded only: a person stopped the run"),
    "cost_cap": Cause(klass="designed", side="workflow", remedy="Recorded only: the run cost cap drained the run"),
    # LCR-B5: the cost lens's rules, one cause each; the figures are on the finding
    "cost_repeat_share": Cause(klass="fault", side="workflow",
                               remedy="Retries are a large share of this unit's cost: tighten its prompt or check so "
                                      "the first attempt passes more often"),
    "cost_retry_after_check": Cause(klass="fault", side="workflow",
                                    remedy="Retries after a failed check cost money: say in the prompt what the check "
                                           "tests, so the step passes it the first time"),
    "cost_judge_over_step": Cause(klass="fault", side="workflow",
                                  remedy="The unit's judge costs more than its step: give the judge a smaller model "
                                         "or a narrower brief, measured on its calibration cases"),
    "cost_expensive_unblocked": Cause(klass="fault", side="workflow",
                                      remedy="A large model runs a step whose judge never blocked it: measure the "
                                             "step on a smaller model"),
    "cost_recurring_blocker": Cause(klass="fault", side="workflow",
                                    remedy="The same criterion blocks this unit in several runs: state it in the "
                                           "prompt or add a check"),
    "cost_unpriced_gate": Cause(klass="designed", side="workflow",
                                remedy="Recorded only: sessions of this unit carry no cost"),
    "cost_first_attempt_share": Cause(klass="fault", side="workflow",
                                      remedy="This unit's first attempts are a large share of the runs' cost: measure "
                                             "a cheaper model, a smaller context or a narrower step for it"),
    "cost_quiet_judge": Cause(klass="fault", side="workflow",
                              remedy="This judge passes nearly every verdict at a large share of its step's cost. It "
                                     "may be right to pass: measure it on cases with known faults before any change, "
                                     "and do not remove it on this count alone"),
    "route_rare_arm": Cause(klass="fault", side="workflow",
                            remedy="An arm of this route is taken in few runs. The share may be right: measure whether "
                                   "the runs of the other arms needed them (for example a sample of them on this arm) "
                                   "before changing the route, and do not remove the arm on this count alone"),
    "cost_first_try_check_fail": Cause(klass="fault", side="workflow",
                                       remedy="The check fails on the first try in most visits of this unit: say in "
                                              "the prompt what the check tests"),
}
CAUSES: dict[str, Cause] = {k: dataclasses.replace(v, detail=DETAIL_TYPES.get(k, "id")) for k, v in _ENTRIES.items()}


def cause_of(code: str) -> Cause:
    """The class, side, remedy and detail type of a code; a code with no entry is a `fault` of the `engine` (LRF-B18)."""
    if code == "timeout:slow_host":  # SRV-B12: the slow-host shape joins SIL's host side
        return Cause(klass="infra", side="host", detail="enum",
                     remedy="Recorded only: the session timed out on a slow host")
    if code == "review_repeat:environment_fault":  # SRV-B26: an environment fault is the host's, never the workflow's
        return Cause(klass="infra", side="host", detail="enum", remedy="Recorded only: reviews kept an environment fault")
    if code == "answer_overrode:environment":  # FRC-B14: a proceed over a failure the check marked environmental
        return Cause(klass="infra", side="workflow", detail="enum",
                     remedy="An operator proceeded over a failure the check marked environmental: name the check "
                            "and the environment it needs")
    if code.startswith("infra:") and code != "infra:slow_host":  # ENC-B2, ENC-B3: the remedy names the session cause
        return Cause(klass="infra", side="engine", detail="enum",
                     remedy=f"A session failed from its infrastructure ({_id(code[6:]) or 'unknown'}): "
                            "make the engine or its environment survive it")
    if code == "review_repeat:request_ambiguous":
        return Cause(klass="designed", side="workflow", detail="enum",
                     remedy="Recorded only: reviews kept an ambiguous request")
    return CAUSES.get(code.split(":", 1)[0], Cause(klass="fault", side="engine", detail="enum",
                                                   remedy="Unclassified cause"))


def _unit(session_key: str) -> str:
    return str(session_key).split(".", 1)[0]


_WORD = re.compile(r"[^A-Za-z0-9_.:-]")
MAX_FAILED = 20  # CHK-B26's cap: a finding names at most this many failed ids


ID_SHAPE = re.compile(r"^[A-Za-z0-9_.:+\-]{1,64}$")  # ISS-B10: an id, enum or number, never free text

# LFF-B7: the fact each cause gives its finding (the others give none); `sessions` for each digest cause but one
_FAILED_CAUSES = ("check_fail", "retries_spent", "upstream_confirmed", "retry_passed_unchanged", "retry_same_failure",
                  "resume_no_progress", "trip_back", "loop_budget_spent", "environmental")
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


CATCH_ALL = {"judge_unread_place": "escalation:unread_place", "judge_unverifiable": "gap_escalation",
             "judge_repeated_block": "escalation:block_repeat"}  # JFF-B11: the catch-all cause of the same pause
KINDS_OF_CAUSE = ("defect_elsewhere", "paused", "judge_unread", "unchanged", "repeated")  # RPC-B3 to RPC-B7
SIGNALS = (*KINDS_OF_CAUSE, "repaired", "unrecorded")  # RPC-B2: the fixed list, in the order a repeat is read
REPEAT_CAUSES = ("check_fail", "judge_blocked", "trip_back", "loop_budget_spent")  # RPC-B1


def repeat_class(signals: Mapping[str, int]) -> str:
    """RPC-B11: `avoidable` when a signal names a kind of cause, `undecided` when one is `unrecorded`, else `polish`."""
    if any(signals.get(w) for w in KINDS_OF_CAUSE):
        return "avoidable"
    return "undecided" if signals.get("unrecorded") else "polish"


def _item(r: Mapping[str, Any]) -> str:
    return "" if r.get("item") in (None, "", "none") else str(r["item"])


def _repeat_words(records: Sequence[Mapping[str, Any]]) -> list[tuple[str, str, str, str]]:
    """RPC-B2 to RPC-B9: one `(child, unit, finding code, signal word)` for each failed check and each blocker of a
    judgement, read from the next records of its unit and item; no text of any record is read."""
    rows: dict[tuple[str, str], list[int]] = {}
    for n, r in enumerate(records):
        if r.get("kind") in ("check", "judgement", "gate", "pause", "unit_entered"):
            unit = str(r.get("unit") or _unit(str(r.get("session_key") or "")))
            rows.setdefault((str(r.get("child") or ""), unit), []).append(n)
    found: list[tuple[str, str, str, str]] = []  # (child, unit, code, word)
    open_ones: list[int] = []  # indexes into `found` of repeats that nothing ended
    for n, r in enumerate(records):
        kind = r.get("kind")
        unit = str(r.get("unit") or _unit(str(r.get("session_key") or "")))  # the expression `derive` uses
        if kind == "check" and r.get("result") == "FAIL" and not r.get("environmental"):
            ids: list[tuple[str, Mapping[str, Any]]] = [(f"check_fail:{unit}", {})]
        elif kind == "judgement":
            marks = r.get("marks")
            ids = [(f"judge_blocked:{cid}", marks if isinstance(marks, Mapping) else {"": None})
                   for cid in r.get("blockers") or ()]
        else:
            continue
        child = str(r.get("child") or "")
        item = _item(r)
        for code, marks in ids:
            cid = code.split(":", 1)[1] if kind == "judgement" else ""
            has_marks = kind != "judgement" or "" not in marks
            given = marks.get(cid) if has_marks else None
            mark: Mapping[str, Any] = given if isinstance(given, Mapping) else {}
            g1: Mapping[str, Any] | None = None
            g2: Mapping[str, Any] | None = None
            nxt: Mapping[str, Any] | None = None
            ended = False
            cut = False  # RPC-B4: a later `unit_entered` ends the look-ahead and is no pause
            pause_after: Mapping[str, Any] | None = None
            for m in rows[(child, unit)]:
                if m <= n:
                    continue
                s = records[m]
                sk = s.get("kind")
                if sk == "unit_entered":
                    cut = nxt is None
                    break
                if _item(s) != item:
                    continue
                if sk == "pause":
                    ended = nxt is None
                    pause_after = s
                    break
                if sk == "gate":
                    if nxt is None:
                        g1 = g1 or s
                    elif g2 is None:
                        g2 = s
                elif sk == kind and nxt is None:
                    nxt = s
            answered_back = g1 is not None and g1.get("verdict") == "BACK" and (
                g1.get("token") == "BACK" or (pause_after is not None and pause_after.get("pause_kind") == "budget"
                                              and pause_after.get("reason") == "loop_budget"))
            if answered_back or mark.get("defect_in") or mark.get("no_change"):
                word = "defect_elsewhere"
            elif ended:
                word = "paused"
            elif mark.get("unread"):
                word = "judge_unread"
            elif g2 is not None and g2.get("changed") is False:
                word = "unchanged"
            elif nxt is not None and (nxt.get("result") == "FAIL" if kind == "check"
                                      else cid in (nxt.get("blockers") or ())):
                word = "repeated"
            elif nxt is not None and g2 is not None and g2.get("changed") is True and has_marks:
                word = "repaired"
            else:
                word = "unrecorded"
            found.append((child, unit, code, word))
            if nxt is None and not ended and not cut and pause_after is None:
                open_ones.append(len(found) - 1)
    exits = [r for r in records if r.get("kind") == "run_exit"]
    if open_ones and exits and exits[-1].get("reason") == "budget":  # a spent retry budget that left no pause record
        last = found[open_ones[-1]]
        for i in open_ones:
            if found[i][:2] == last[:2] and found[i][3] != "defect_elsewhere":
                found[i] = (*found[i][:3], "paused")
    return found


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
                if a.get("check") == "FAIL" and (a.get("environmental") is True
                                                 or iv.get("operator_reason") == "environment"):
                    kind = "environment"  # FRC-B7: the check's mark or the operator's reason
                elif a.get("check") == "FAIL" and a.get("environmental") is False:
                    kind = "check"
                elif str(iv.get("cause") or "") in ("unresolved_gap", "unparsed") \
                        or str(iv.get("cause") or "").startswith("guard:"):
                    kind = "gap"  # FRC-B7: the pause's reason alone, whatever the answered `gap` fact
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
           starter: Mapping[str, Any] | None = None,
           history: Sequence[Mapping[str, Any]] | None = None) -> list[dict[str, Any]]:
    """Causes of one segment: `{unit, cause, count, executor?, child?, class?}` with no text. A record of a
    sub-workflow child's unit carries `child` (the unit's path), so a child's unit and a parent's unit of one name keep
    their own causes (SWF-B9). `starter` is the caller of the thread's first `run_started`: an `agent_decided` finding
    carries class `designed` when the deciding caller has the same host and recorded host session, else `fault`
    (FRC-B6). `history` is the thread's records up to the end of the segment, the segment's own among them (the
    default is the segment): a repeated block reads the earlier visits and the answering decision there (JFF-B5 to
    JFF-B7)."""
    from tempergraph.improve import judge_counts

    log = list(history if history is not None else records)
    where = {id(r): i for i, r in enumerate(log)}
    out: dict[tuple[str, str, str, str], int] = {}
    last_judged: dict[tuple[str, str, str], Mapping[str, Any]] = {}  # the unit's last judgement record, by item
    repeat_facts: dict[tuple[str, str, str, str], dict[str, dict[str, int]]] = {}
    named_ids: dict[tuple[str, str, str, str], set[str]] = {}  # a catch-all finding: the judge fault criteria beside it
    repeat_seqs: dict[tuple[str, str, str, str], list[int]] = {}  # the pauses those facts are of (JFF-B7)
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
    signals: dict[tuple[str, str, str, str], dict[str, int]] = {}  # RPC-B1: the repeats of a finding, by word

    def count(key: tuple[str, str, str, str], word: str) -> None:
        signals.setdefault(key, {})[word] = signals.get(key, {}).get(word, 0) + 1
    for ch, u, code, word in _repeat_words(records):  # RPC-B2 to RPC-B9: from the next records of the unit and item
        count((ch, u, code, ""), word)
    failed_ids: dict[tuple[str, str, str, str], set[str]] = {}  # FFD-B20: the ids a finding names, by finding key
    check_counts: dict[tuple[str, str, str, str], dict[str, int]] = {}  # CFF-B1: failing checks naming each id
    error_classes: dict[tuple[str, str, str, str], set[str]] = {}  # LFF-B1: the classes of a unit's engine errors
    last_failed: dict[tuple[str, str], set[str]] = {}  # the failed ids of the unit's last check record
    last_blockers: dict[tuple[str, str], set[str]] = {}  # the blockers of the unit's last judgement record
    budget_pause = ""  # the cause of the segment's last budget pause
    for r in records:
        kind = r.get("kind")
        child = str(r.get("child") or "")
        unit = str(r.get("unit") or _unit(str(r.get("session_key") or "")))
        own = (child, unit)
        if kind == "gate" and r.get("verdict") == "BACK" and r.get("token") == "BACK":
            node = str(r.get("route_target") or "")
            trips.append({"child": child, "unit": unit, "to": flow.entry_unit(node) or "", "visited": set(), "count": 0,
                          "failed": last_failed.get(own, set()) | last_blockers.get(own, set())})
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
                per_id = check_counts.setdefault((child, unit, f"check_fail:{unit}", ""), {})
                for cid in ids:  # CFF-B1: the checks that name each id
                    per_id[cid] = per_id.get(cid, 0) + 1
        elif kind == "judgement":
            last_judged[(child, unit, _item(r))] = r
            last_blockers[own] = {_id(x) for x in r.get("blockers") or ()} - {""}
            for cid in r.get("blockers") or ():
                add(unit, f"judge_blocked:{cid}")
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
            base = {"unread_place": "judge_unread_place", "unresolved_gap": "judge_unverifiable",
                    "block_repeat": "judge_repeated_block"}.get(reason)
            for cid in sorted({_id(c) for c in judge_counts.pause_criteria(r, last_judged.get((child, unit, _item(r))))}
                              - {""}) if base else ():  # JFF-B1: beside the catch-all finding of the same pause
                code = f"{base}:{cid}"
                add(unit, code)
                named_ids.setdefault((child, unit, CATCH_ALL[str(base)], ""), set()).add(cid)  # JFF-B11, either order
                failed_ids.setdefault((child, unit, code, ""), set()).add(cid)
                if base == "judge_repeated_block" and id(r) in where:
                    if isinstance(r.get("seq"), int):
                        repeat_seqs.setdefault((child, unit, code, ""), []).append(r["seq"])
                    facts = repeat_facts.setdefault((child, unit, code, ""), {})
                    for name, words in judge_counts.repeat_facts(log, where[id(r)], cid).items():
                        for w, n in words.items():
                            facts.setdefault(name, {})[w] = facts.get(name, {}).get(w, 0) + n
            if reason == "usage_limit":  # FRC-B4: the refused session already made `usage_limit`
                pass
            elif reason == "tool_access":  # SIL-B14: the gate writes kind `escalation` with this reason
                for t in r.get("tool_access") or [{"class": "unclassified"}]:
                    add(unit, f"tool_access:{t.get('class') or 'unclassified'}")
            elif reason == "answers_undelivered":  # ASK-B17: the one finding of this pause
                add(unit, "answers_undelivered")
            elif pk == "input":  # FRC-B5: an ask unit's designed pause
                add(unit, "input")
            elif pk == "budget":
                code = "loop_budget_spent" if reason == "loop_budget" else "retries_spent"
                add(unit, code)
                budget_pause = code
                if code == "loop_budget_spent":  # RPC-B10: the verdict BACK the spent budget kept is one repeat
                    count((child, unit, code, ""), "defect_elsewhere")
                # FFD-B20, RPC-B13: the unmet criteria and failed checks the budget ran out on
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
                if reason == "environmental":  # ENC-B1, FFD-B20: the criteria the failing checks name
                    failed_ids.setdefault((child, unit, reason, ""), set()).update(last_failed.get(own, set()))
            elif reason == "unparsed":
                add(unit, "judge_unparsed")
            else:
                add(unit, "gap_escalation" if "gap" in reason else f"escalation:{reason or 'unknown'}")
        elif kind == "run_exit":
            reason = str(r.get("reason") or "")
            if reason == "budget" and budget_pause != "loop_budget_spent":
                # FRC-B20: an exit at a pause for a spent loop budget has its finding at the gate's unit, and no
                # retry budget was spent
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
    for t in trips:  # FRC-B1: the finding of the gate's unit, with the sessions the trip back began
        child = t["child"]
        code = f"trip_back:{t['to']}"
        add(t["unit"], code, n=t["count"])
        count((child, t["unit"], code, ""), "defect_elsewhere")  # RPC-B10: each verdict BACK is one repeat
        failed_ids.setdefault((child, t["unit"], code, ""), set()).update(t["failed"])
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
    def split(key: tuple[str, str, str, str], n: int) -> list[tuple[int, str]]:
        """CFF-B1: one (count, id) for each id when the key's failing checks name two or more ids, else the one."""
        ids = check_counts.get(key, {})
        return [(c, i) for i, c in sorted(ids.items())] if len(ids) >= 2 else [(n, "")]

    found = [{"unit": u, "cause": code, "count": cnt, **({"child": ch} if ch else {}),
            **({"executor": ex} if ex else {}),
            **({"repeat_class": repeat_class(signals[(ch, u, code, ex)]),
                "signals": dict(sorted(signals[(ch, u, code, ex)].items()))}
               if (ch, u, code, ex) in signals and code.split(":", 1)[0] in REPEAT_CAUSES else {}),
            **({"failed": [cid], "check_id": cid} if cid
               else {"failed": sorted(failed_ids[(ch, u, code, ex)])[:MAX_FAILED]} if failed_ids.get((ch, u, code, ex))
               else {}),
            **({"repeat_facts": repeat_facts[(ch, u, code, ex)]} if (ch, u, code, ex) in repeat_facts else {}),
            **({"pause_seqs": repeat_seqs[(ch, u, code, ex)]} if (ch, u, code, ex) in repeat_seqs else {}),
            **({"named": sorted(named_ids[(ch, u, code, ex)])} if named_ids.get((ch, u, code, ex)) else {}),
            **({"errors": sorted(error_classes[(ch, u, code, ex)])[:MAX_FAILED]}
               if error_classes.get((ch, u, code, ex)) else {}),
            **({"class": classes[(ch, u, code, ex)]} if (ch, u, code, ex) in classes else {}),
            **({"executor_version": versions[(ch, u, code, ex)]} if (ch, u, code, ex) in versions else {})}
            for (ch, u, code, ex), n in out.items() for cnt, cid in split((ch, u, code, ex), n)]
    events.attach(found, records)  # OEV-B2: the event numbers of each finding; an answered pause's finding has none
    return found + _answers(records, ivs)
