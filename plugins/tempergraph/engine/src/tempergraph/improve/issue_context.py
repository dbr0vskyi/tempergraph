"""What a loop issue tells its reader about the run behind a finding (ISS-B8 to ISS-B10).

Built by the loop child from the run's own log (`run.jsonl`) and the machine it runs on, never from the evidence
file. Every value is taken from a fixed list of record keys and goes through the type its field declares
(`report_fields.admit`, LRF-B3 to LRF-B7): an `id` is written only when the run's ticket declares the name or the
run's own records name it, and a value its type does not admit is left out, so no request text, model output, judge
note or check output can reach an issue.
"""

from __future__ import annotations

import hashlib
import json
import platform
from collections.abc import Iterable, Mapping, Sequence
from typing import Any

from tempergraph.constants import ENGINE_VERSION
from tempergraph.improve import pause_facts, prebinding, report_fields, report_sets

LOG_LINES = 40  # the most run-log lines an issue or comment shows (ISS-B10)
# The record keys a run-log line may show; anything else (request, notes, evidence, gap, transcript, paths) never.
LOG_KEYS = ("attempt", "visit", "entered_from", "session_key", "executor", "alias", "model", "effort", "cli_version",
            "ok", "error_kind", "infra_cause", "timed_out", "stalled", "slow_host", "duration_s", "result",
            "environmental", "verdict", "route_target", "blockers", "confidence", "confidence_source",
            "cause", "counter", "limit", "used", "exit_code", "reason", "cost", "cost_so_far", "unknown_tools",
            "failed", "error", "item")
RUN_KINDS = frozenset({"run_started", "run_exit"})  # shown whatever unit they name
REASON_KINDS = frozenset({"pause", "run_exit", "finalize", "gate", "human", "workspace", "budget"})  # `reason` is listed
# The type each shown record key declares (LRF-B1): anything not listed is never shown.
LOG_TYPES: dict[str, str] = {
    "attempt": "number", "visit": "number", "entered_from": "enum", "session_key": "id", "executor": "enum",
    "alias": "id", "model": "model name", "effort": "enum", "cli_version": "version", "ok": "flag", "error_kind": "enum",
    "infra_cause": "enum", "timed_out": "flag", "stalled": "flag", "slow_host": "flag", "duration_s": "number",
    "result": "enum", "environmental": "flag", "verdict": "enum", "route_target": "enum", "blockers": "id",
    "confidence": "number", "confidence_source": "enum", "cause": "enum", "counter": "enum", "limit": "number",
    "used": "number", "exit_code": "number", "reason": "enum", "cost": "number", "cost_so_far": "number",
    "unknown_tools": "tool name", "failed": "id", "error": "enum", "item": "id"}


def _strings(v: Any) -> Iterable[str]:
    """Every string a declared-names value holds: a string, the strings of a list, the values of a map."""
    if isinstance(v, str):
        yield v
    elif isinstance(v, Mapping):
        for x in v.values():
            yield from _strings(x)
    elif isinstance(v, list | tuple | set | frozenset):
        for x in v:
            yield from _strings(x)


DECLARED_ID_KEYS = ("workflow", "units", "criteria", "checks", "aliases", "outputs",
                    "settings", "arms")  # the ticket keys of ids (a setting key is one; a command prefix is never)


def declared_texts(declared: Any) -> dict[str, str]:
    """LRF-B17: the criterion id to the non-empty text the run's workflow declares for it, as the ticket's `texts`
    holds them; none for a ticket of an earlier engine. A text is no id: `declared_set` never counts it."""
    got = declared.get("texts") if isinstance(declared, Mapping) else None
    if not isinstance(got, Mapping):
        return {}
    return {k: v for k, v in got.items() if isinstance(k, str) and isinstance(v, str) and v.strip()}


def declared_set(declared: Any) -> frozenset[str]:
    """LRF-B3: the names the run's workflow declares (workflow, units, criteria, checks, model aliases) as the ticket
    holds them; none for a ticket of an earlier engine. The ticket's `tools` are tool names, never ids."""
    if isinstance(declared, Mapping):
        return frozenset(s for k in DECLARED_ID_KEYS for s in _strings(declared.get(k)) if s)
    return frozenset(s for s in _strings(declared) if s)


def declared_tools(declared: Any) -> frozenset[str]:
    """LRF-B22: the capabilities the run's workflow grants to its units, and the tool names the view catalog of the
    executor gives them; none for a ticket of an earlier engine."""
    from tempergraph.executors import capabilities

    got = {s for s in _strings(declared.get("tools")) if s} if isinstance(declared, Mapping) else set()
    for cap in list(got):
        try:
            got.update(capabilities.tool_names(capabilities.CLAUDE, cap))
        except (ValueError, KeyError):
            continue
    return frozenset(got) | declared_prefixes(declared)  # a command prefix the workflow declares counts as granted


def declared_prefixes(declared: Any) -> frozenset[str]:
    """LRC-B5, LRF-B22: the command prefixes the run's units and workflow declare, as the ticket's `prefixes` holds
    them; none for a ticket of an earlier engine. A prefix is a `tool name`, never an id."""
    got = declared.get("prefixes") if isinstance(declared, Mapping) else None
    return frozenset(s for s in _strings(got) if s)


def value_digest(value: Any) -> str:
    """LRC-B1: a short digest of a setting's value as a run log row shows it, so that a text, a list or a path is
    compared with the declared one where both are at hand and only the result of the comparison is carried: the ticket
    holds this digest, never the value, and no report shows either."""
    shown = list(value) if isinstance(value, tuple) else value
    return hashlib.sha256(json.dumps(shown, sort_keys=True, default=str).encode()).hexdigest()[:16]


def declared_settings(declared: Any) -> dict[str, Any]:
    """LRC-B1: the setting `keys` the run's workflow knows, the `defaults` it declares (numbers, booleans and words),
    the `digests` of the declared value of each key whose value is text, a list or a path (`value_digest`, never the
    value) and the `choices` of each key that takes one of a list, as the ticket holds them; all empty for a ticket of
    an earlier engine."""
    d = declared if isinstance(declared, Mapping) else {}
    raw_defaults, raw_choices = d.get("setting_defaults"), d.get("setting_choices")
    raw_digests = d.get("setting_digests")
    digests = {k: v for k, v in raw_digests.items() if isinstance(k, str) and isinstance(v, str)} \
        if isinstance(raw_digests, Mapping) else {}
    defaults = {k: v for k, v in raw_defaults.items() if isinstance(k, str) and isinstance(v, bool | int | float | str)} \
        if isinstance(raw_defaults, Mapping) else {}
    choices = {k: [str(c) for c in v if isinstance(c, str)] for k, v in raw_choices.items()
               if isinstance(k, str) and isinstance(v, list | tuple)} if isinstance(raw_choices, Mapping) else {}
    return {"keys": [s for s in _strings(d.get("settings")) if s], "defaults": defaults, "choices": choices,
            "digests": digests}


def reported_models(records: Sequence[Mapping[str, Any]], declared: Any = None) -> frozenset[str]:
    """LRF-B5: the model names an executor reported in a `session_opened` record of the records given, and the model
    names the ticket declares; no other record (an `agent_run`, an `attempt_start`) names one."""
    got = {str(r["model"]) for r in records if r.get("kind") == "session_opened" and isinstance(r.get("model"), str)}
    if isinstance(declared, Mapping):
        got |= {s for s in _strings(declared.get("models")) if s}
    return frozenset(got)


def declared_aliases(declared: Any) -> frozenset[str]:
    """LRF-B3: the model aliases the ticket declares; none for a ticket of an earlier engine."""
    return frozenset(s for s in _strings(declared.get("aliases")) if s) if isinstance(declared, Mapping) else frozenset()


def _allowed(key: str, names: frozenset[str], declared: Any = None,
             models: frozenset[str] = frozenset()) -> frozenset[str] | None:
    """The closed list of a record key (`report_sets.closed`); a tool name is checked against the tools the view
    catalog maps and the run grants, a model name against the names the run reported (`models`), and a node a gate
    routes to may be a name the run declares."""
    if key in ("model", "models"):
        return models
    if key in ("alias", "aliases"):
        return declared_aliases(declared)
    if key == "unknown_tools":
        return report_sets.tool_catalog() | declared_tools(declared)
    if key == "route_target":
        return (report_sets.closed("route_target") or frozenset()) | names
    return report_sets.closed({"cause": "reason"}.get(key, key))


def _based(key: str, v: Any, names: frozenset[str]) -> str | None:
    """`entered_from` and `counter`: a word of the engine's list, then `:` and a unit the run names."""
    base = report_sets.based(key, v)
    if base is None:
        return None
    detail = str(v).partition(":")[2]
    return str(v) if not detail or report_fields.admit("id", detail, names) is not None else None


def record_names(records: Sequence[Mapping[str, Any]]) -> frozenset[str]:
    """LRF-B3, LRF-B21: the names the engine assigns that the run's records hold: units, children, threads and the
    session keys of records that hold no item. An item, a thread alias, a failed id, a blocker and the session name of
    a map unit are names only a user or a run chose, so they are never names here."""
    out: set[str] = set()
    for r in records:
        for k in ("unit", "child", "thread"):
            if isinstance(r.get(k), str) and r[k]:
                out.add(r[k])
        if isinstance(r.get("session_key"), str) and r["session_key"] and not r.get("item"):
            out.add(r["session_key"])
        out.add(_unit_of(r))
    out.discard("")
    return frozenset(out)


def finding_names(finding: Mapping[str, Any]) -> frozenset[str]:
    """The names a finding of the loop holds from the engine's own records: workflow, unit, child, parent, thread,
    the thread it reran, the machine and the runs and sessions it names."""
    out = {str(finding[k]) for k in ("workflow", "unit", "child", "parent", "thread", "rerun_of", "machine")
           if isinstance(finding.get(k), str) and finding[k]}
    if finding.get("child"):
        out.add(_unit_of(finding))
    for key in ("runs", "sessions"):  # LRF-B3: the threads and sessions a finding across runs names, as the engine recorded them
        got = finding.get(key)
        out |= {x for x in (got if isinstance(got, list | tuple) else ())[:20] if isinstance(x, str) and x}
    return frozenset(out)


def names_of(records: Sequence[Mapping[str, Any]], declared: Any = None, *,
             findings: Sequence[Mapping[str, Any]] = (), units: Iterable[str] = ()) -> frozenset[str]:
    """What an `id` may name in a report: the declared names, the records' names, the findings' own and the units."""
    got = declared_set(declared) | record_names(records) | frozenset(units)
    for f in findings:
        got |= finding_names(f)
    return got


def _typed(kind: str, v: Any, names: frozenset[str], allowed: frozenset[str] | None = None) -> Any:
    """The value through its declared type: a number or flag as it is, a string when `kind` admits it (and, for an
    `enum`, `model name` or `tool name`, `allowed` holds it); lists and maps of those, clipped; else None."""
    if v is None or isinstance(v, bool):
        return v
    if isinstance(v, int | float):
        return round(v, 4) if isinstance(v, float) else v
    if isinstance(v, str):
        return report_fields.admit(kind, v, names, allowed)
    if isinstance(v, list | tuple):
        got = [x for x in (_typed(kind, x, names, allowed) for x in list(v)[:10])
               if x is not None and not isinstance(x, list | dict)]
        return got or None
    if isinstance(v, Mapping):
        kept: dict[str, Any] = {}
        for k, x in list(v.items())[:12]:
            y = _typed(kind, x, names, allowed)
            if report_fields.admit("enum", str(k)) is not None and y is not None and not isinstance(y, list | dict):
                kept[str(k)] = y
        return kept or None
    return None


def _unit_of(r: Mapping[str, Any]) -> str:
    return f"{r['child']}/{r.get('unit') or '-'}" if r.get("child") else str(r.get("unit") or "")


def segment(records: Sequence[Mapping[str, Any]], started: str | None = None) -> list[Mapping[str, Any]]:
    """The segment that starts at the `run_started` whose `ts` is `started`; the last one when None or not found."""
    starts = [i for i, r in enumerate(records) if r.get("kind") == "run_started"]
    if started:
        for n, i in enumerate(starts):
            if str(records[i].get("ts") or "") == started:
                return list(records[i:starts[n + 1] if n + 1 < len(starts) else len(records)])
    return list(records[max(starts, default=0):])


MAX_IDS = 20  # the most failed ids or graded criteria one line shows (LFF-B9, LFF-B10)
STATUS_WORDS = frozenset({"MET", "PARTIAL", "UNMET", "N/A", "UNVERIFIABLE"})  # the allow-list of a criterion's status


def _ids(v: Any, names: frozenset[str]) -> list[str]:
    """The ids of a list that the `id` type admits, at most `MAX_IDS`."""
    if not isinstance(v, list | tuple):
        return []
    return [x for x in v if isinstance(x, str) and report_fields.admit("id", x, names) is not None][:MAX_IDS]


def _graded(v: Any, names: frozenset[str] | None) -> list[tuple[str, str]]:
    """The (criterion id, status) pairs of a `statuses` value (a list of `{n, id, status}` or a map) that pass; with
    `names` None every string id passes (the call that collects the names)."""
    pairs: list[tuple[Any, Any]] = []
    if isinstance(v, Mapping):
        pairs = list(v.items())
    elif isinstance(v, list | tuple):
        pairs = [(x.get("id"), x.get("status")) for x in v if isinstance(x, Mapping)]
    return [(i, s) for i, s in pairs if isinstance(i, str) and s in STATUS_WORDS
            and (names is None or report_fields.admit("id", i, names) is not None)]


def _statuses(r: Mapping[str, Any], names: frozenset[str]) -> str:
    """LFF-B10: `statuses=c1:UNMET,c2:MET`, the blockers first, at most `MAX_IDS`, and the number left out."""
    pairs = _graded(r.get("statuses"), names)
    if not pairs:
        return "statuses=not recorded"
    blockers = set(_ids(list(r.get("blockers") or ()), names))
    pairs = [p for p in pairs if p[0] in blockers] + [p for p in pairs if p[0] not in blockers]
    text = "statuses=" + ",".join(f"{i}:{s}" for i, s in pairs[:MAX_IDS])
    return text + (f" statuses_left_out={len(pairs) - MAX_IDS}" if len(pairs) > MAX_IDS else "")


RUN_CAUSES = frozenset({"retries_spent", "person_stop", "cost_cap", "attempt_cap", "finalizer_undelivered"})
DECISION_CAUSES = frozenset({"answer_overrode", "upstream_confirmed", "retry_passed_unchanged", "retry_same_failure",
                             "resume_no_progress", "agent_decided", "pushback"})  # made from a decision at a pause
PAUSE_CAUSES = frozenset({"loop_budget_spent", "approval", "input", "blocked", "blocked_without_check",
                          "gap_escalation", "no_change", "check_repeat", "refused", "auth", "environmental",
                          "upstream", "judge_unparsed", "tool_access", "escalation", "guard"})


def _paused_for(base: str, detail: str, r: Mapping[str, Any]) -> bool:
    """Whether a `pause` record is the one `causes.derive` read for a pause cause (FRC-B5, FRC-B20, SIL-B14)."""
    reason, kind = str(r.get("reason") or ""), str(r.get("pause_kind") or "")
    if base in ("input", "approval"):
        return kind == base
    if base == "loop_budget_spent":
        return kind == "budget" and reason == "loop_budget"
    if base in ("blocked", "blocked_without_check"):
        return reason == "blocked"
    if base == "gap_escalation":
        return "gap" in reason
    if base == "judge_unparsed":
        return reason == "unparsed"
    if base == "escalation":
        return (reason or "unknown") == detail
    if base == "guard":
        return reason.startswith("guard:")
    return reason == base


def _made_from_session(base: str, detail: str, r: Mapping[str, Any]) -> bool:
    """Whether an `agent_run`, `attempt_start` or `judgement` record is one `causes.derive` read for `base`."""
    kind = r.get("kind")
    if base == "retry_burst":
        return kind == "attempt_start" and r.get("session_kind") == "retry"
    if base == "guard":
        return kind == "judgement" and r.get("guard") == "discarded"
    if kind != "agent_run":
        return False
    if base == "usage_limit":
        return bool(r.get("usage_limit"))
    if base in ("slow_host", "infra"):
        return bool(r.get("infra_cause")) and not r.get("usage_limit")
    if base == "step_timeout":
        return bool(r.get("timed_out")) and not r.get("infra_cause") and not r.get("usage_limit")
    if base == "executor_error":
        return r.get("error_kind") == "unknown"
    return base == "unknown_tool_name" and detail in [str(x) for x in r.get("unknown_tools") or ()]


def _made_from(finding: Mapping[str, Any], seg: Sequence[Mapping[str, Any]]) -> set[int]:
    """LFF-B11: the indexes of the segment's records a finding's cause was made from (the reads of `causes.derive`)."""
    code = str(finding.get("cause") or "")
    base, _, detail = code.partition(":")
    unit = _unit_of(finding)
    mine = [i for i, r in enumerate(seg) if _unit_of(r) == unit]
    got: set[int] = set()
    if not unit and base in RUN_CAUSES:  # a cause of the run's exit (FRC-B2, FRC-B3) names no unit
        got = {i for i, r in enumerate(seg) if r.get("kind") in ("run_exit", "finalize")}
    elif base == "trip_back":
        got = {i for i in mine if seg[i].get("kind") == "gate" and seg[i].get("verdict") == "BACK"}
    elif base in DECISION_CAUSES:  # the pause or gate the decision answered, at the finding's unit
        got = {i for i in mine if seg[i].get("kind") in ("pause", "gate")}
    elif base in PAUSE_CAUSES:
        got = {i for i in mine if (seg[i].get("kind") == "pause" and _paused_for(base, detail, seg[i]))
               or (base == "loop_budget_spent" and seg[i].get("kind") == "gate" and seg[i].get("verdict") == "BACK")
               or (base == "judge_unparsed" and seg[i].get("kind") == "gate" and seg[i].get("verdict") is None
                   and seg[i].get("token") == "ESCALATE")}
        if base in ("blocked", "blocked_without_check"):
            checks = [i for i in mine if seg[i].get("kind") == "check"]
            got |= set(checks[-1:])
        if base == "guard":
            got |= {i for i in mine if _made_from_session(base, detail, seg[i])}
    elif base in ("retry_burst", "usage_limit", "slow_host", "infra", "step_timeout", "executor_error",
                  "unknown_tool_name"):
        got = {i for i in mine if _made_from_session(base, detail, seg[i])}
    elif base == "check_fail":
        got = {i for i in mine if seg[i].get("kind") == "check" and seg[i].get("result") == "FAIL"
               and not seg[i].get("environmental")}
    elif base == "engine_error":
        got = {i for i in mine if seg[i].get("kind") == "engine_error"}
    elif base in prebinding.CRITERION_CAUSES:  # the detail is a criterion id (JFF-B11)
        waiting = False
        for i in mine:
            r = seg[i]
            if r.get("kind") == "judgement" and detail in [str(x) for x in r.get("blockers") or ()]:
                got.add(i)
                waiting = True
            elif waiting and r.get("kind") in ("gate", "pause"):
                got.add(i)
                waiting = False
    elif base == "retries_spent":
        for kind, test in (("check", lambda r: r.get("result") == "FAIL"), ("judgement", lambda r: True)):
            last = [i for i in mine if seg[i].get("kind") == kind and test(seg[i])]
            got |= set(last[-1:])
        got |= {i for i in mine if seg[i].get("kind") == "pause" and seg[i].get("pause_kind") == "budget"}
    elif isinstance(finding.get("sessions"), list):
        keys = {str(s.get("session")) for s in finding["sessions"] if isinstance(s, Mapping)}
        got = {i for i, r in enumerate(seg) if str(r.get("session_key") or "") in keys}
    return got


def log_lines(records: Sequence[Mapping[str, Any]], units: Sequence[str], *,
              segment_started: str | None = None, facts: Mapping[str, str] | None = None,
              findings: Sequence[Mapping[str, Any]] = (), declared: Any = None) -> tuple[list[str], int]:
    """ISS-B10, LFF-B11: the segment's records of the finding's units and its start and exit, one line each, at
    most `LOG_LINES`; returns the lines and how many matching records were left out. Past the limit the records the
    findings' causes were made from stay first (the latest when they alone exceed it, with the latest blocking
    judgement's line always among them), the latest others fill the rest, and with no such record the last
    `LOG_LINES` stay; the cut is earliest first. `facts` is accepted for the same call shape as
    `run_facts`; the log lines never show it."""
    want = set(units)
    seg = segment(records, segment_started)
    names = names_of(records, declared, findings=findings, units=units)
    models = reported_models(seg, declared)
    made: set[int] = set()
    for f in findings:
        made |= _made_from(f, seg)
    rows: list[tuple[bool, str]] = []
    blocking: int | None = None
    in_visit: dict[str, Any] = {}  # the visit of each unit's latest `unit_entered`
    for n, r in enumerate(seg):
        kind = str(r.get("kind") or "")
        if kind not in RUN_KINDS and _unit_of(r) not in want:
            continue
        if report_fields.admit("enum", kind, allowed=report_sets.closed("kind")) is None:
            continue
        if kind == "unit_entered" and "visit" in r:
            in_visit[_unit_of(r)] = r["visit"]
        elif kind == "judgement" and "visit" not in r and _unit_of(r) in in_visit:
            # the engine writes no `visit` on a judgement: it is the visit its unit was in (LFF-B10)
            r = {**r, "visit": in_visit[_unit_of(r)]}
        parts = [report_fields.admit("time", str(r.get("ts") or "")[:19]) or "", kind]
        if r.get("unit") and kind not in RUN_KINDS:
            parts.append(f"unit={_unit_of(r)}" if report_fields.admit("id", _unit_of(r), names) else "")
        for k in LOG_KEYS:
            if k not in r or (k == "model" and kind != "session_opened"):  # LRF-B5: a model an executor reported
                continue
            if k == "alias" and kind == "run_started":  # LRF-B21: the thread alias is a user's name, written nowhere
                continue
            if k == "session_key" and r.get("item"):  # LRF-B21: the session name of a map unit holds its item
                continue
            if k == "reason" and kind not in REASON_KINDS:  # the engine writes `reason` on these records only
                continue
            if k in ("failed", "blockers") and isinstance(r[k], list | tuple):
                v: Any = _ids(r[k], names)
            elif k in ("entered_from", "counter"):
                v = _based(k, r[k], names)
            else:
                v = _typed(LOG_TYPES[k], r[k], names,
                           _allowed(k, names, declared, models)
                           if LOG_TYPES[k] in ("enum", "model name", "tool name") else None)
            if v is None or v == [] or v == {}:
                continue
            if isinstance(v, list):
                v = ",".join(str(x) for x in v)
            elif isinstance(v, dict):
                v = ",".join(f"{a}:{b}" for a, b in v.items())
            parts.append(f"{k}={v}")
        if kind == "judgement" or "statuses" in r:
            parts.append(_statuses(r, names))
        if kind == "agent_run":
            cost = _typed("number", (r.get("usage") or {}).get("reported_cost_usd"), names) \
                if isinstance(r.get("usage"), Mapping) else None
            if isinstance(cost, int | float):
                parts.append(f"cost_usd={cost}")
            if isinstance(r.get("changed_paths"), list):
                parts.append(f"changed_paths={len(r['changed_paths'])}")
        if kind == "judgement" and any(
                str(f.get("cause") or "").partition(":")[0] in prebinding.CRITERION_CAUSES
                and str(f["cause"]).partition(":")[2] in [str(x) for x in r.get("blockers") or ()]
                and _unit_of(f) == _unit_of(r) for f in findings):
            blocking = len(rows)
        rows.append((n in made, " ".join(p for p in parts if p)))
    left = max(0, len(rows) - LOG_LINES)
    if not left:
        return [t for _, t in rows], 0
    first = [i for i, (m, _) in enumerate(rows) if m][-LOG_LINES:]
    if blocking is not None and blocking not in first:  # the blocking judgement's line stays (LFF-B13)
        first = [*first[-(LOG_LINES - 1):], blocking]
    keep = set(first)
    for i in range(len(rows) - 1, -1, -1):  # the latest others fill what the cause's records leave
        if len(keep) >= LOG_LINES:
            break
        keep.add(i)
    return [rows[i][1] for i in sorted(keep)], left


MAX_SETTINGS = 20  # LRC-B1: the most differing settings one report names
MAX_COMMANDS = 20  # LRC-B4: the most killed commands one report names


def _differing_settings(seg: Sequence[Mapping[str, Any]], declared: Any, names: frozenset[str]
                        ) -> tuple[list[dict[str, Any]] | str, int]:
    """LRC-B1, LRC-B2, LRC-B11: the settings of the segment's latest `settings_resolved` record to which an operator's
    layer gave a value other than the declared default (the catalog's when the workflow declares none), each as
    `{key, kind, value}` (a number, a flag or a word of a closed list; a text, a list or a path has no value), at most
    `MAX_SETTINGS`, and how many were left out. No such record reads `not recorded`, none that differs reads `none`.
    The text of a setting is never read: a value is kept only when its type admits it."""
    from tempergraph.settings import OPERATOR_LAYERS

    rec = next((r for r in reversed(seg) if r.get("kind") == "settings_resolved" and isinstance(r.get("rows"), list)),
               None)
    if rec is None:
        return NOT_RECORDED, 0
    known = declared_settings(declared)
    found: list[dict[str, Any]] = []
    for row in rec["rows"]:
        if not isinstance(row, Mapping) or row.get("layer") not in OPERATOR_LAYERS:
            continue
        key, value = row.get("key"), row.get("value")
        if report_fields.admit("id", key, names) is None:
            continue
        if isinstance(key, str) and key in known["defaults"] and value == known["defaults"][key] \
                and isinstance(value, bool) == isinstance(known["defaults"][key], bool):
            continue
        if isinstance(key, str) and key in known["digests"] and value_digest(value) == known["digests"][key]:
            continue  # a text, a list or a path equal to its declared value: decided here, the value itself is not read
        entry: dict[str, Any] = {"key": key, "kind": "", "value": None}
        if isinstance(value, bool):
            entry.update(kind="flag", value=value)
        elif isinstance(value, int | float) and report_fields.admit("number", value) is not None:
            entry.update(kind="number", value=value)
        elif isinstance(value, str):
            words = frozenset(known["choices"].get(str(key), ()))  # the ticket's list of this concrete key
            if report_fields.admit("enum", value, allowed=words) is not None:
                entry.update(kind="word", value=value, allowed=words)
        if all(e["key"] != key for e in found):
            found.append(entry)
    if not found:
        return "none", 0
    return found[:MAX_SETTINGS], max(0, len(found) - MAX_SETTINGS)


def _through_segment(records: Sequence[Mapping[str, Any]], started: str | None) -> Sequence[Mapping[str, Any]]:
    """The records up to the end of the segment that starts at `started` (the whole log when None or not found): what
    a later segment wrote is no fact of a finding of this one."""
    starts = [i for i, r in enumerate(records) if r.get("kind") == "run_started"]
    if started:
        for n, i in enumerate(starts):
            if str(records[i].get("ts") or "") == started:
                return records[:starts[n + 1]] if n + 1 < len(starts) else records
    return records


def _workspace_mode(records: Sequence[Mapping[str, Any]], started: str | None = None) -> str:
    """LRC-B3, LRC-B11: the `mode` of the latest `workspace` record of the run log, up to the end of the finding's
    segment, that names one the closed list of modes holds, else `not recorded`. A record of a session that left a
    worktree it does not own (`action` `foreign`, written with the fixed mode `worktree`) says nothing of the thread's
    own workspace, and a record with no mode (absent or None) leaves the earlier one in place."""
    modes = report_sets.closed("workspace_mode")
    for r in reversed(_through_segment(records, started)):
        if r.get("kind") != "workspace" or r.get("action") == "foreign" or r.get("mode") is None:
            continue
        got = report_fields.admit("enum", r.get("mode"), allowed=modes)
        return str(got) if got is not None else NOT_RECORDED
    return NOT_RECORDED


def _killed_facts(seg: Sequence[Mapping[str, Any]], declared: Any, finding: Mapping[str, Any]) -> list[dict[str, Any]]:
    """LRC-B4, LRC-B5, LRC-B11: when the pause of the finding's segment is for a killed command, the facts of each
    command it names (at most `MAX_COMMANDS`): the seconds given, run, of the last finished run and waited (numbers,
    None when the entry holds none), whether another run held the turn (a flag, None when not held in the entry) and
    the prefix when the workflow declares it (None otherwise). The pause is the one `pause_facts.pause_reason` reads:
    the latest at the finding's unit (and child), else the segment's last. The arguments and the folder of a command
    are never read."""
    pauses = [r for r in seg if r.get("kind") == "pause"]
    pause = next((p for p in reversed(pauses) if str(p.get("unit") or "") == str(finding.get("unit") or "")
                  and str(p.get("child") or "") == str(finding.get("child") or "")), pauses[-1] if pauses else None)
    if pause is None or pause.get("reason") != "command_killed" or not isinstance(pause.get("command_killed"), list):
        return []
    prefixes = declared_prefixes(declared)
    out: list[dict[str, Any]] = []
    for e in pause["command_killed"][:MAX_COMMANDS]:
        if not isinstance(e, Mapping):
            continue
        facts: dict[str, Any] = {k: _number_of(e.get(k)) for k in ("limit_s", "elapsed_s", "last_finished_s", "waited_s")}
        facts["overlapped"] = e["overlapped"] if isinstance(e.get("overlapped"), bool) else None
        facts["prefix"] = report_fields.admit("tool name", e.get("prefix"), allowed=prefixes)
        out.append(facts)
    return out


def rule_facts(seg: Sequence[Mapping[str, Any]], finding: Mapping[str, Any], names: frozenset[str]) -> dict[str, Any]:
    """LRR-B4, LRR-AC2: the facts the remedy rules read, from the segment's records at the finding's unit: the used
    count and limit of the latest `budget` record of a `loops:` counter (numbers, None when there is none), the ids
    each failing `check` record names and the blockers each `judgement` record names, each id passed through the `id`
    type, as lists kept apart and never joined (None when the segment holds no such record). A killed command's facts
    stay in `run_facts` under `killed`."""
    unit = _unit_of(finding)
    mine = [r for r in seg if _unit_of(r) == unit]
    budgets = [r for r in mine if r.get("kind") == "budget" and str(r.get("counter") or "").startswith("loops:")]
    used = _number_of(budgets[-1].get("used")) if budgets else None
    limit = _number_of(budgets[-1].get("limit")) if budgets else None
    checks = [_ids(r.get("failed"), names) for r in mine if r.get("kind") == "check" and r.get("result") == "FAIL"]
    judged = [_ids(r.get("blockers"), names) for r in mine if r.get("kind") == "judgement"]
    out: dict[str, Any] = {"loop_budget_used": used, "loop_budget_limit": limit,
                           "check_failed": checks or None, "judge_blocked": judged or None}
    if str(finding.get("cause") or "").startswith("defect:") and not _ids(finding.get("failed"), names):
        out["no_failed_id"] = True  # LRF-B24: a defect record's finding names no check or judge that failed it
    return out


def environment(records: Sequence[Mapping[str, Any]], units: Sequence[str], mode: str | None = None,
                judge_executor: str | None = None, *, segment_started: str | None = None,
                facts: Mapping[str, str] | None = None, declared: Any = None) -> dict[str, Any]:
    """ISS-B8: the versions and machine behind a finding, as names and numbers. `facts` is accepted for the same
    call shape as `run_facts`; the environment never shows it."""
    seg = segment(records, segment_started)
    started: Mapping[str, Any] = next((r for r in seg if r.get("kind") == "run_started"), {})
    want = set(units)
    names = names_of(records, declared, units=units)
    mine = [r for r in seg if _unit_of(r) in want]

    def typed(kind: str, v: Any, allowed: frozenset[str] | None = None) -> str | None:
        return report_fields.admit(kind, v, names, allowed)

    executors = sorted({x for r in mine if (x := typed("enum", r.get("executor"), report_sets.closed("executor")))})
    cli = sorted({x for r in mine if r.get("kind") == "agent_run" and (x := typed("version", r.get("cli_version")))})
    reported = reported_models(seg, declared)
    models = sorted({x for r in mine if r.get("kind") == "session_opened"
                     and (x := typed("model name", r.get("model"), reported))})
    aliases = sorted({x for r in mine if r.get("kind") == "attempt_start" and (x := typed("id", r.get("alias")))
                      and x in declared_aliases(declared)})
    efforts = sorted({x for r in mine if (x := typed("enum", r.get("effort"), report_sets.closed("effort")))})
    system = typed("enum", platform.system(), report_sets.machine_words())
    release = typed("version", platform.release())
    shown, left_out = _differing_settings(seg, declared, names)
    out: dict[str, Any] = {
        "settings": shown, "settings_left_out": left_out, "workspace_mode": _workspace_mode(records, segment_started),
        "engine_version": typed("version", started.get("engine_version")) or ENGINE_VERSION,
        "loop_engine_version": ENGINE_VERSION,
        "workflow_version": typed("version", started.get("workflow_version")),
        "executors": executors, "executor_cli": cli, "models": models, "aliases": aliases, "efforts": efforts,
        "judge_executor": typed("enum", judge_executor, report_sets.closed("judge_executor")),
        "improvement_mode": typed("enum", mode, report_sets.closed("improvement_mode")),
        "python": typed("version", platform.python_version()), "os": system, "os_release": release,
        "arch": typed("enum", platform.machine(), report_sets.machine_words()),
    }
    return {k: v for k, v in out.items() if v not in (None, "", [])}


def _run_cost(ended: Mapping[str, Any], typed: Any) -> Any:
    """The run's cost: a number, or its reported and estimated figures each under its word (LRF-B15)."""
    raw = ended.get("cost_so_far") if ended.get("cost_so_far") is not None else ended.get("cost")
    if isinstance(raw, Mapping):
        figures = {w: n for w in ("reported", "estimated") if (n := typed("number", raw.get(w))) is not None}
        return figures or None
    return typed("number", raw)


def run_facts(records: Sequence[Mapping[str, Any]], finding: Mapping[str, Any],
              units: Sequence[str], *, segment_started: str | None = None,
              facts: Mapping[str, str] | None = None, declared: Any = None) -> dict[str, Any]:
    """ISS-B8: the run's id, how its segment ended, and the units' attempts and cost; with `facts` (SIL-B37) the
    line that says what answered the segment's pause."""
    seg = segment(records, segment_started)
    started: Mapping[str, Any] = next((r for r in seg if r.get("kind") == "run_started"), {})
    ended: Mapping[str, Any] = next((r for r in reversed(seg) if r.get("kind") == "run_exit"), {})
    want = set(units)
    names = names_of(records, declared, findings=[finding], units=units)

    def typed(kind: str, v: Any, allowed: frozenset[str] | None = None) -> Any:
        return _typed(kind, v, names, allowed)

    attempts = {u: max([int(r.get("attempt") or 1) for r in seg if r.get("kind") == "attempt_start"
                        and _unit_of(r) == u] or [0]) for u in units if report_fields.admit("id", u, names)}
    cost = sum(float((r.get("usage") or {}).get("reported_cost_usd") or 0.0) for r in seg
               if r.get("kind") == "agent_run" and _unit_of(r) in want and isinstance(r.get("usage"), Mapping))
    reason = pause_facts.pause_reason(seg, [finding]) if ended.get("exit_code") == 3 else ended.get("reason")
    out: dict[str, Any] = {
        "thread": typed("id", finding.get("thread") or ""),
        "started": typed("time", str(started.get("ts") or "")[:19]),
        "exit_code": typed("number", ended.get("exit_code", finding.get("segment_exit"))),
        "exit_reason": typed("enum", reason, report_sets.closed("exit_reason")),
        "run_cost_usd": _run_cost(ended, typed),
        "unit_cost_usd": round(cost, 4) if cost else None,
        "attempts": {u: n for u, n in attempts.items() if n} or None,
        "request_digest": typed("digest", finding.get("request_digest")),
        "rerun_of": typed("id", finding.get("rerun_of") or ""),
        "machine": typed("id", finding.get("machine")),
        "facts": _facts_line(facts, names) if facts else None,
        "killed": _killed_facts(seg, declared, finding),
    }
    return {k: v for k, v in out.items() if v not in (None, "", {}, [])}


FACT_KEYS = (("pause", "reason"), ("unit", "unit"), ("item", "item"), ("decision", "decision"),
             ("operator_reason", "operator_reason"), ("caller", "caller"),
             ("ruling", "ruling"), ("feedback", "feedback"), ("touch", "touch"), ("workspace", "workspace"),
             ("next_gate", "next_gate"))


def _fact_value(raw: Any, key: str | None = None, names: frozenset[str] = frozenset()) -> str | None:
    """A fact as one `enum` word (the engine's own words, spaces made `_`), or a list of such words joined by `,` (the
    classes of a decision's touches, SIL-B43); None when any word of it is not a word of the closed list of its fact
    (`key`; the paused unit and item have none yet)."""
    allowed = report_sets.closed("pause" if key == "reason" else key) if key else None
    words = []
    for w in str(raw or "").split(","):
        w = w.replace(" ", "_")
        base, sep, detail = w.partition(":")
        if key == "decision" and sep:  # `<decision word>:<unit>`: the unit is a name the run declares or records
            ok = report_fields.admit("enum", base, allowed=allowed) is not None and \
                report_fields.admit("id", detail, names) is not None
            words.append(w if ok else None)
        else:
            words.append(report_fields.admit("enum", w, allowed=None if allowed is None else {*allowed, "not_recorded",
                                                                                              "not_given"}))
    return ",".join(str(w) for w in words) if words and all(isinstance(w, str) and w for w in words) else None


def _facts_line(facts: Mapping[str, str], names: frozenset[str] = frozenset()) -> str | None:
    """The facts of the segment's pause (SIL-B37) as `key=id` words; a value that is not an id or enum is left out."""
    parts = []
    for name, key in FACT_KEYS:
        if key == "item":  # LRF-B3: the item of a pause is a name only a run's records hold
            continue
        v = _fact_value(facts.get(key), key if key != "unit" else None, names)
        if v:
            parts.append(f"{name}={v}")
    return " ".join(parts) or None


NOT_RECORDED = "not recorded"  # LRF-B17: the words for a part the report's records cannot answer
VERDICTS_SHOWN = 20  # LRF-B11: the most gate verdicts of one unit an answer shows


def _quoted(items: Sequence[Any]) -> str:
    return ", ".join(f"`{x}`" for x in items)


def _latest(seg: Sequence[Mapping[str, Any]], unit: str, key: str, kind: str, names: frozenset[str]) -> str:
    """LRF-B12: the latest value of `key` that the unit's records in the segment hold and `kind` admits."""
    for r in reversed(seg):
        if _unit_of(r) == unit and key in r:
            got = report_fields.admit(kind, r[key], names)
            if got is not None:
                return str(got)
    return NOT_RECORDED


PATH_SHOWN_MIN = 40  # LRRP-B5, JDG-B29: a digest of a shorter text is never shown (`too short`)
Emit = tuple[str, Any, "frozenset[str] | None"]  # a field an answer writes: its name, its value and the list that closes it


def is_own(repo: str | None, own_repository: str | None) -> bool:
    """LRRP-B1: the report goes to the repository the run worked in (equal without regard to case); an unknown own
    repository or destination counts as another."""
    return bool(repo and own_repository and repo.lower() == own_repository.lower())


def _word(emits: list[Emit], field: str, word: str) -> str:
    """A fixed word of the closed list, handed to the gate with `_` and shown with a space (LRF-B17)."""
    emits.append((field, word, report_sets.closed(field)))
    return word.replace("_", " ")


def _text_part(cid: str, own: bool, texts: Mapping[str, str], names: frozenset[str], emits: list[Emit]) -> str:
    """LRRP-B1: a criterion's id and its declared text in the run's own repository, `withheld` in another and
    `not recorded` for a criterion declared with no text (or one the type refuses)."""
    if not own:
        return f"`{cid}` ({_word(emits, 'text_word', 'withheld')})"
    allowed = frozenset(report_fields.layout_safe(t) for t in texts.values())  # one line, no markup character
    shown = report_fields.admit("package text", report_fields.layout_safe(texts[cid]), names, allowed) \
        if cid in texts else None
    if shown is None:
        return f"`{cid}` ({_word(emits, 'text_word', 'not_recorded')})"
    emits.append(("criterion_text", shown, allowed))
    return f"`{cid}` ({shown})"


def _place_part(cid: str, seg: Sequence[Mapping[str, Any]], units: Sequence[str], own: bool,
                names: frozenset[str], emits: list[Emit]) -> str:
    """LRRP-B2 to LRRP-B5: the place of a criterion from the latest blocking `judgement` of the segment that holds it
    in `places`: path and line in the run's own repository; `withheld`, the line and the `path digest` (`too short`
    below 40 characters) in another. Never read from a text of the run."""
    nr = NOT_RECORDED
    entry: Any = None
    for r in reversed(seg):
        if r.get("kind") == "judgement" and _unit_of(r) in units and cid in [str(x) for x in r.get("blockers") or ()]:
            places = r.get("places")
            entry = places.get(cid) if isinstance(places, Mapping) else None
            break
    path = entry.get("path") if isinstance(entry, Mapping) else None
    line = entry.get("line") if isinstance(entry, Mapping) else None
    if not isinstance(path, str) or report_fields.admit("number", line) is None \
            or report_fields.admit("path", path, allowed={path}) is None:
        return f"place of `{cid}` {nr}"
    emits.append(("place_line", line, None))
    if own:
        emits.append(("place_path", path, frozenset({path})))
        return f"place of `{cid}` `{path}` line {line}"
    chars, digest = entry.get("chars"), entry.get("digest")
    if isinstance(chars, int) and not isinstance(chars, bool) and chars >= PATH_SHOWN_MIN \
            and report_fields.admit("digest", digest) is not None:
        emits.append(("path_digest", digest, None))
        tail = f"path digest `{digest}`"
    else:
        tail = f"path digest {_word(emits, 'digest_word', 'too_short')}"
    return f"place of `{cid}` path {_word(emits, 'path_word', 'withheld')}, line {line}, {tail}"


def answers(records: Sequence[Mapping[str, Any]], findings: Sequence[Mapping[str, Any]], units: Sequence[str], *,
            segment_started: str | None = None, facts: Mapping[str, str] | None = None,
            declared: Any = None, repo: str | None = None, own_repository: str | None = None,
            emits: list[Emit] | None = None) -> dict[str, str]:
    """LRF-B10 to LRF-B17: the six answers (`what_happened`, `where`, `requirement`, `conditions`, `cost`, `answered`),
    each written from typed facts of the report's records or as `not recorded`. They read the same `environment` and
    `run_facts` that `## Environment` and `## Run` show, so the lines and the sections cannot differ. `repo` is the
    repository the report goes to and `own_repository` the one the run worked in (LRRP-B1): the requirement shows a
    criterion's declared text and the where its place only when they are one. The fields written are added to
    `emits` for the gate."""
    from tempergraph.improve import causes, filing

    emits = [] if emits is None else emits
    own_repo = is_own(repo, own_repository)

    first = findings[0]
    seg = segment(records, segment_started)
    names = names_of(records, declared, findings=findings, units=units)
    env = environment(records, units, segment_started=segment_started, declared=declared)
    run = run_facts(records, first, units, segment_started=segment_started, facts=None, declared=declared)
    units = [u for u in units if report_fields.admit("id", u, names) is not None]  # LRF-B17: a unit the `id` type refuses is not shown
    started: Mapping[str, Any] = next((r for r in seg if r.get("kind") == "run_started"), {})
    nr = NOT_RECORDED

    code = str(first.get("cause") or "")
    klass = report_fields.admit("enum", first.get("class"), allowed=report_sets.closed("class")) \
        or causes.cause_of(code).klass
    per_unit: list[tuple[str, list[str]]] = []
    for u in units:
        words = [str(v) for r in seg if r.get("kind") == "gate" and _unit_of(r) == u
                 and (v := report_fields.admit("enum", r.get("verdict"), allowed=report_sets.closed("verdict")))
                 is not None]
        if words:
            per_unit.append((u, words[-VERDICTS_SHOWN:]))
    if not per_unit:
        verdicts = nr
    elif len(units) == 1:
        verdicts = ", ".join(per_unit[0][1])
    else:
        verdicts = "; ".join(f"`{u}` " + ", ".join(w) for u, w in per_unit)
    happened = f"cause `{filing._cause_shown(code, names)}` (class `{klass}`); verdicts {verdicts}"

    def place(u: str) -> str:
        # LRF-B3: an item is a name only a run's records hold, so the item part never shows one
        return (f"`{u}` item {nr}, attempt {_latest(seg, u, 'attempt', 'number', names)}, "
                f"visit {_latest(seg, u, 'visit', 'number', names)}")

    base, _, detail = code.partition(":")
    ids: list[str] = []
    for f in findings:
        ids += _ids(f.get("failed"), names)
    if base in prebinding.CRITERION_CAUSES and report_fields.admit("id", detail, names) is not None:
        ids.append(detail)
    elif base == "defect":  # LRF-B13: `defect:<kind>:<criterion>` names its criterion in the last part
        criterion = detail.partition(":")[2]
        if report_fields.admit("id", criterion, names) is not None:
            ids.append(criterion)
    ids = list(dict.fromkeys(ids))
    texts = declared_texts(declared)
    requirement = "; ".join(_text_part(i, own_repo, texts, names, emits) for i in ids) or nr
    where_parts = [place(u) for u in units]
    if units:  # a cause of the run's exit names no unit, so no place
        where_parts += [_place_part(i, seg, units, own_repo, names, emits) for i in ids]
    where = "; ".join(where_parts) or nr

    def one(v: Any) -> str:
        return f"`{v}`" if v not in (None, "", [], {}) else nr

    own = report_fields.admit("version", first.get("workflow_version"))
    executor_cli = [*(env.get("executor_cli") or [])]
    if (extra := report_fields.admit("version", first.get("executor_version"))) is not None:
        executor_cli = sorted({*executor_cli, str(extra)})
    conditions = "; ".join([
        f"engine {one(report_fields.admit('version', started.get('engine_version')))}",
        f"workflow {one(own or env.get('workflow_version'))}",
        f"executor {_quoted(env['executors']) if env.get('executors') else nr}",
        f"CLI {_quoted(executor_cli) if executor_cli else nr}",
        f"model {_quoted(env['models']) if env.get('models') else nr}"])

    run_cost = run.get("run_cost_usd")
    if isinstance(run_cost, Mapping):  # LRF-B15: each figure with its word, never the raw structure
        run_part = ", ".join(f"{w} `{v}` USD" for w, v in run_cost.items())
    else:
        run_part = f"{one(run_cost)} USD".replace(f"{nr} USD", nr)
    cost = f"run {run_part}; units {one(run.get('unit_cost_usd'))} USD".replace(f"{nr} USD", nr)

    got = facts or {}
    decision = _fact_value(got.get("decision"), "decision", names) \
        if got.get("decision") not in (None, "", nr) else None
    if decision is None:
        answered = f"decision {nr}; reason {nr}; feedback {nr}"
    else:
        reason = _fact_value(got.get("operator_reason"), "operator_reason") \
            if got.get("operator_reason") not in (None, "", nr) else None
        feedback = got.get("feedback")
        answered = (f"decision `{decision}`; reason " + (f"`{reason}`" if reason and reason != "not_given" else "not given")
                    + "; feedback " + ("given" if feedback == "given" else "not given" if feedback == "not given" else nr))
    return {"what_happened": happened, "where": where, "requirement": requirement, "conditions": conditions,
            "cost": cost, "answered": answered}


PAIRS_SHOWN = 20  # LFF-B14: the most pairs of consecutive judgements one report shows


def _number_of(v: Any) -> int | float | None:
    return v if report_fields.admit("number", v) is not None and not isinstance(v, bool) else None


def _judge_files(seg: Sequence[Mapping[str, Any]], at: int, r: Mapping[str, Any]) -> int | None:
    """LFF-B19: the number of files the judge was given, from the latest judge `agent_run` before the judgement whose
    session key is `<unit>.<item>.<attempt>.judge`; None when there is none or it holds no `changed_base`."""
    from tempergraph.store.layout import session_key

    attempt = r.get("attempt")
    if not isinstance(attempt, (int, float, str)):
        return None
    try:
        want = session_key(str(r.get("unit") or ""), int(attempt), "judge", item=r.get("item") or None)
    except (TypeError, ValueError):
        return None
    for q in reversed(seg[:at]):
        key = str(q.get("session_key") or "")
        if q.get("kind") == "agent_run" and _unit_of(q) == _unit_of(r) and (key == want or key.endswith("." + want)):
            paths = q.get("changed_paths")
            return len(paths) if q.get("changed_base") and isinstance(paths, list) else None
    return None


def _changes(before: Mapping[str, Any], after: Mapping[str, Any], names: frozenset[str]) -> list[tuple[str, str, str]] | None:
    """LFF-B18: the criteria whose status changed, as (id, from, to); None when either judgement holds no statuses. A
    status the `enum` type refuses (`N/A`) is not shown."""
    a, b = _graded(before.get("statuses"), names), _graded(after.get("statuses"), names)
    if not a or not b:
        return None
    was = dict(a)
    return [(i, was[i], s) for i, s in b if i in was and was[i] != s and "/" not in was[i] + s]


def _marks(r: Mapping[str, Any], cid: str, outputs: frozenset[str], names: frozenset[str]) -> list[str] | None:
    """LFF-B20: the marks of the judgement on the criterion (`defect_in:<output>`, `no_change`, `unread`); an empty
    list when it holds none; None when the record holds no `marks`. A `defect_in` is shown only as a declared output; one
    that names another is the bare `defect_in` (shown as `not recorded`)."""
    marks = r.get("marks")
    if not isinstance(marks, Mapping):
        return None
    m = marks.get(cid)
    m = m if isinstance(m, Mapping) else {}
    d = m.get("defect_in")
    if d is None or d == "":
        out: list[str] = []
    elif isinstance(d, str) and d in outputs and report_fields.admit("id", d, names) is not None:
        out = [f"defect_in:{d}"]
    else:
        out = ["defect_in"]  # names no declared output: shown as `defect_in not recorded`, the name never
    return out + [w for w in ("no_change", "unread") if m.get(w) is True]


def pairs(seg: Sequence[Mapping[str, Any]], findings: Sequence[Mapping[str, Any]], units: Sequence[str],
          names: frozenset[str], declared: Any = None) -> list[dict[str, Any]]:
    """LFF-B14 to LFF-B21: for each pair of consecutive judgements of a unit and item (across visits) whose later one
    blocked on the criterion the cause names, at most the latest `PAIRS_SHOWN`, the comparison of the finding (by the
    digests the records hold), the judged artifact (head commit and `dirty`), the criteria whose status changed, the
    files the judge was given, the later judgement's marks and its confidence. A part its records do not hold is None
    (shown as `not recorded`); no text of the run is read."""
    out: list[dict[str, Any]] = []
    outputs = frozenset(s for s in _strings(declared.get("outputs")) if s) if isinstance(declared, Mapping) else frozenset()
    cids = {str(f["cause"]).partition(":")[2] for f in findings
            if str(f.get("cause") or "").partition(":")[0] in prebinding.CRITERION_CAUSES}
    want = set(units)
    in_visit: dict[str, Any] = {}
    last: dict[tuple[str, str], tuple[int, Mapping[str, Any], Any]] = {}
    for n, r in enumerate(seg):
        kind = r.get("kind")
        if kind == "unit_entered" and "visit" in r:
            in_visit[_unit_of(r)] = r["visit"]
        if kind != "judgement" or _unit_of(r) not in want:
            continue
        visit = r["visit"] if "visit" in r else in_visit.get(_unit_of(r))
        key = (_unit_of(r), str(r.get("item") or ""))
        before = last.get(key)
        last[key] = (n, r, visit)
        blocked = [str(x) for x in r.get("blockers") or ()]
        if before is None:
            continue
        # LRF-B3, LRF-B17: a criterion the `id` type does not admit (one the ticket does not declare) is left out, never refused
        for cid in (c for c in sorted(cids) if c in blocked and report_fields.admit("id", c, names) is not None):
            _, prev, pvisit = before
            d_now, d_was = r.get("digests"), prev.get("digests")
            now = d_now.get(cid) if isinstance(d_now, Mapping) else None
            was = d_was.get(cid) if isinstance(d_was, Mapping) else None
            if cid not in [str(x) for x in prev.get("blockers") or ()]:
                finding = "no_earlier_finding"
            elif isinstance(now, Mapping) and isinstance(was, Mapping) and now.get("digest") and was.get("digest"):
                finding = "same" if now["digest"] == was["digest"] else "different"
            else:
                finding = None
            digest = now.get("digest") if isinstance(now, Mapping) and report_fields.admit(
                "digest", now.get("digest")) is not None else None
            chars = now.get("chars") if isinstance(now, Mapping) else None
            count = chars if isinstance(chars, int) and not isinstance(chars, bool) else None
            shown = digest if count is not None and count >= PATH_SHOWN_MIN else None
            # LFF-B16: the digest part is on every line, whatever the comparison; LFF-B7: `not recorded` for no digest
            digest_word = None if shown is not None else (
                "too_short" if digest is not None and count is not None else "not_recorded")
            h1, h2 = prev.get("head_commit"), r.get("head_commit")
            if not h1 or not h2:
                artifact = None
            elif h1 != h2:
                artifact = "different"
            elif prev.get("dirty") is False and r.get("dirty") is False:
                artifact = "same"  # LFF-B17: one head commit and neither names uncommitted changes
            else:
                artifact = None  # one head commit and a dirty or unrecorded judgement: not recorded
            out.append({
                "unit": _unit_of(r), "criterion": cid, "from_attempt": _number_of(prev.get("attempt")),
                "from_visit": _number_of(pvisit), "to_attempt": _number_of(r.get("attempt")),
                "to_visit": _number_of(visit), "finding": finding,
                "digest": shown, "digest_word": digest_word,
                "artifact": artifact, "changes": _changes(prev, r, names),
                "files": _judge_files(seg, n, r), "marks": _marks(r, cid, outputs, names),
                "confidence": _number_of(r.get("confidence"))})
    return out[-PAIRS_SHOWN:]


MAX_KEYS = 20  # LRC-B6, LRC-B7: the most keys one session or one unit shows


def _input_keys(chars: Any, names: frozenset[str]) -> list[tuple[str, int | float]] | None:
    """The (key, characters) pairs of an `input_chars` map, keys the `id` type admits and numbers only, at most
    `MAX_KEYS`; None when the record holds no map."""
    if not isinstance(chars, Mapping):
        return None
    return [(k, n) for k, n in chars.items()
            if isinstance(k, str) and report_fields.admit("id", k, names) is not None
            and _number_of(n) is not None][:MAX_KEYS]


def _overflows(seg: Sequence[Mapping[str, Any]], unit: str, names: frozenset[str]) -> list[dict[str, Any]]:
    """LRC-B7: for each key of a value of the unit that went over its declared size in the segment, that size (the
    latest record's), how many values went over, were refused (`failed`) and were kept whole (`kept`)."""
    got: dict[str, dict[str, Any]] = {}
    for r in seg:
        key = r.get("key")
        if r.get("kind") != "value_overflow" or _unit_of(r) != unit or not isinstance(key, str) \
                or report_fields.admit("id", key, names) is None:
            continue
        e = got.setdefault(key, {"key": key, "limit": None, "count": 0, "refused": 0, "kept": 0})
        e["limit"] = _number_of(r.get("max_chars"))
        e["count"] += 1
        e["refused"] += r.get("outcome") == "failed"
        e["kept"] += r.get("outcome") == "kept"
    return list(got.values())[:MAX_KEYS]


def sizes(seg: Sequence[Mapping[str, Any]], units: Sequence[str], names: frozenset[str]) -> dict[str, dict[str, Any]]:
    """LRC-B6, LRC-B7, LRC-B11: for each unit, the characters of each value the prompts of the step's and the judge's
    session of the unit's latest `attempt_start` (and its item) named, and the values over their declared size. A unit
    whose latest attempt holds no `input_chars` reads `not recorded` for both; an empty map reads `none`. Numbers and
    declared keys only: no text of a value is read."""
    out: dict[str, dict[str, Any]] = {}
    for u in units:
        starts = [r for r in seg if r.get("kind") == "attempt_start" and _unit_of(r) == u]
        latest = [r for r in starts if r.get("attempt") == starts[-1].get("attempt")
                  and r.get("item") == starts[-1].get("item")] if starts else []
        sessions: list[dict[str, Any]] = []
        for role in ("step", "judge"):
            # the sessions whose prompts hold the values: a step or its retry, a judge or its re-read; a re-ask
            # session (`judge_reask`) names none and is not a row of the unit
            kinds = ("judge", "judge_reread") if role == "judge" else ("step", "retry", None)
            mine = [r for r in latest if r.get("session_kind") in kinds]
            if mine:
                sessions.append({"session": role, "keys": _input_keys(mine[-1].get("input_chars"), names)})
        known = any(s["keys"] is not None for s in sessions)
        out[u] = {"inputs": sessions if known else NOT_RECORDED,
                  "over": (_overflows(seg, u, names) or "none") if known else NOT_RECORDED}
    return out


def build(records: Sequence[Mapping[str, Any]], findings: Sequence[Mapping[str, Any]], *, mode: str | None = None,
          judge_executor: str | None = None, segment_started: str | None = None,
          facts: Mapping[str, str] | None = None, declared: Any = None, repo: str | None = None,
          own_repository: str | None = None) -> dict[str, Any]:
    """The context of one issue or comment: the findings' units, their environment, run facts and log lines. `declared`
    is the ticket's declared names (workflow, units, criteria, checks, model aliases), or none (LRF-B3). `repo` and
    `own_repository` decide whether the answers show text and path or `withheld` (LRRP-B1); `answer_emits` holds the
    fields they write, with the paths and texts that close them, for the gate."""
    first = findings[0]
    emits: list[Emit] = []
    units = [u for u in dict.fromkeys(
        (f"{f['child']}/{f.get('unit') or '-'}" if f.get("child") else str(f.get("unit") or "")) for f in findings) if u]
    lines, left = log_lines(records, units, segment_started=segment_started, facts=facts, findings=findings,
                            declared=declared)
    got_answers = answers(records, findings, units, segment_started=segment_started, facts=facts, declared=declared,
                          repo=repo, own_repository=own_repository, emits=emits)
    all_names = names_of(records, declared, findings=findings, units=units)
    return {"sizes": sizes(segment(records, segment_started), units, all_names),
            "environment": environment(records, units, mode, judge_executor, segment_started=segment_started,
                                       facts=facts, declared=declared),
            "run": run_facts(records, first, units, segment_started=segment_started, facts=facts, declared=declared),
            "rule_facts": rule_facts(segment(records, segment_started), first, all_names),
            "log": lines, "log_left_out": left,
            "closed": {"models": reported_models(segment(records, segment_started), declared),
                       "tools": report_sets.tool_catalog() | declared_tools(declared),
                       "aliases": declared_aliases(declared)},  # the lists the writers hand the gate (LRF-B5, LRF-B22)
            "answers": got_answers, "answer_emits": emits,
            "pairs": pairs(segment(records, segment_started), findings, units, all_names, declared)}
