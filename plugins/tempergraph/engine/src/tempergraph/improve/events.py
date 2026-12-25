"""The events of a segment and the findings that are of one (spec loop-event-reports, OEV-B1 to OEV-B7).

An event is a send-back (a `gate` record whose verdict is `RETRY` or `BACK`), a pause, or an exit that no pause
precedes, each known by the record's `seq`. A finding holds the `seq` numbers of its events. Numbers and ids only:
nothing here reads the text of a record.
"""

from __future__ import annotations

from collections.abc import Mapping, Sequence
from typing import Any

SEND_BACK = ("RETRY", "BACK")
_ONE = frozenset({"check_fail", "judge_blocked", "environmental"})
_TWO = frozenset({"judge_unread_place", "judge_unverifiable", "judge_repeated_block", "judge_flip", "tool_access",
                  "tool_repeat", "idle_burn", "shell_for_files", "context_bloat", "subagent_heavy",
                  "skill_undeclared", "timeout", "judge_unread_pass", "judge_partial_read", "retry_same_path"})
_FOUR = frozenset({"retries_spent", "loop_budget_spent", "retry_burst", "attempt_cap"})
_JUDGE_PAUSES = {"judge_unread_place": "unread_place", "judge_unverifiable": "unresolved_gap",
                 "judge_repeated_block": "block_repeat"}


def rank(cause: Any) -> int:
    """OEV-B6: the rank of a cause code, 1 leading."""
    base = str(cause or "").split(":", 1)[0]
    if base in _ONE:
        return 1
    if base in _TWO:
        return 2
    if base == "trip_back":
        return 3
    return 4 if base in _FOUR else 5


def _seq(r: Mapping[str, Any]) -> int | None:
    s = r.get("seq")
    return s if isinstance(s, int) and not isinstance(s, bool) else None


def _unit(r: Mapping[str, Any]) -> str:
    return str(r.get("unit") or str(r.get("session_key") or "").split(".", 1)[0])


def _item(r: Mapping[str, Any]) -> str:
    return "" if r.get("item") in (None, "", "none") else str(r["item"])


def segment_events(records: Sequence[Mapping[str, Any]]) -> list[dict[str, Any]]:
    """OEV-B1: the segment's events in record order, each `{seq, kind}` with `kind` `send_back`, `pause` or `exit`."""
    out: list[dict[str, Any]] = []
    paused = False
    for r in records:
        kind, s = r.get("kind"), _seq(r)
        if kind == "run_started":
            paused = False
        if s is None:
            continue
        if kind == "gate" and r.get("verdict") in SEND_BACK:
            out.append({"seq": s, "kind": "send_back"})
        elif kind == "pause":
            out.append({"seq": s, "kind": "pause"})
            paused = True
        elif kind == "run_exit" and not paused:
            out.append({"seq": s, "kind": "exit"})
    return out


def _ended_by(records: Sequence[Mapping[str, Any]], at: int) -> int | None:
    """OEV-B2: the send-back, pause or exit that ended the attempt of the record at `at`; none when its gate passed."""
    me = records[at]
    unit, child, item = _unit(me), str(me.get("child") or ""), _item(me)
    for r in records[at + 1:]:
        kind = r.get("kind")
        if kind == "run_exit":
            return _seq(r)
        if str(r.get("child") or "") != child or _unit(r) != unit:
            continue
        if kind == "unit_entered":
            return None
        if kind in ("gate", "pause") and (_item(r) == item or not item or not _item(r)):
            if kind == "pause":
                return _seq(r)
            return _seq(r) if r.get("verdict") in SEND_BACK else None
    return None


def _visit_send_backs(records: Sequence[Mapping[str, Any]], child: str, unit: str, upto: int) -> list[int]:
    """OEV-B3: the send-backs of the unit's last visit before the record at `upto`."""
    start = 0
    for i, r in enumerate(records[:upto]):
        if r.get("kind") == "unit_entered" and str(r.get("child") or "") == child and _unit(r) == unit:
            start = i
    return [s for r in records[start:upto] if r.get("kind") == "gate" and r.get("verdict") in SEND_BACK
            and str(r.get("child") or "") == child and _unit(r) == unit and (s := _seq(r)) is not None]


def _exit_event(records: Sequence[Mapping[str, Any]]) -> list[int]:
    exit_at = next((i for i in range(len(records) - 1, -1, -1) if records[i].get("kind") == "run_exit"), None)
    if exit_at is None:
        return []
    pauses = [r for r in records[:exit_at] if r.get("kind") == "pause" and _seq(r) is not None]
    got = _seq(pauses[-1]) if pauses else _seq(records[exit_at])
    return [got] if got is not None else []


def events_of(f: Mapping[str, Any], records: Sequence[Mapping[str, Any]]) -> list[int]:
    """OEV-B2, OEV-B3: the event numbers of a finding of a segment, ascending; none for a finding of no attempt, pause
    or exit."""
    cause = str(f.get("cause") or "")
    base, _, detail = cause.partition(":")
    unit, child = str(f.get("unit") or ""), str(f.get("child") or "")
    own = [(i, r) for i, r in enumerate(records) if str(r.get("child") or "") == child and _unit(r) == unit]
    found: set[int] = set()

    def add(*seqs: int | None) -> None:
        found.update(s for s in seqs if s is not None)

    pauses = [(i, r) for i, r in own if r.get("kind") == "pause"]
    if not unit:
        add(*_exit_event(records))
        if base == "retries_spent":  # a spent budget with no pause record joins the last visit's send-backs
            last = next((i for i in range(len(records) - 1, -1, -1) if records[i].get("kind") == "unit_entered"), None)
            if last is not None:
                add(*_visit_send_backs(records, str(records[last].get("child") or ""), _unit(records[last]),
                                       len(records)))
        return sorted(found)
    if base == "check_fail":
        for i, r in own:
            if r.get("kind") == "check" and r.get("result") == "FAIL" and not r.get("environmental"):
                add(_ended_by(records, i))
    elif base == "judge_blocked":
        for i, r in own:
            if r.get("kind") == "judgement" and detail in (r.get("blockers") or ()):
                add(_ended_by(records, i))
    elif base == "trip_back":
        add(*(_seq(r) for _, r in own if r.get("kind") == "gate" and r.get("verdict") == "BACK"
              and r.get("token") == "BACK"))
    elif base in _JUDGE_PAUSES or cause in ("escalation:unread_place", "gap_escalation", "escalation:block_repeat"):
        wanted = _JUDGE_PAUSES.get(base) or {"escalation:unread_place": "unread_place", "gap_escalation": "unresolved_gap",
                                              "escalation:block_repeat": "block_repeat"}[cause]
        add(*(_seq(r) for _, r in pauses if r.get("reason") == wanted or (wanted == "unresolved_gap"
                                                                         and r.get("reason") == "gap")))
    elif base in ("retries_spent", "loop_budget_spent"):
        for i, r in pauses:
            if r.get("pause_kind") == "budget":
                add(_seq(r), *_visit_send_backs(records, child, unit, i))
    else:
        add(*(_seq(r) for _, r in pauses))
        if not found:
            for i, r in own:
                if r.get("kind") == "agent_run":
                    add(_ended_by(records, i))
    return sorted(found)


def attach(found: Sequence[dict[str, Any]], records: Sequence[Mapping[str, Any]]) -> None:
    """OEV-B2: puts `events` on each finding that has some."""
    for f in found:
        if "decisions" in f:  # the finding of an answered pause stands for no attempt
            continue
        got = events_of(f, records)
        if got:
            f["events"] = got


def session_events(records: Sequence[Mapping[str, Any]], unit: str, child: str, sessions: Sequence[Any]) -> list[int]:
    """OEV-B2: the events that ended the attempts of the given sessions, none for an attempt its gate passed."""
    wanted = {str(s) for s in sessions}
    found: set[int] = set()
    for i, r in enumerate(records):
        if r.get("kind") in ("agent_run", "attempt_start") and str(r.get("session_key") or "") in wanted \
                and _unit(r) == unit and str(r.get("child") or "") == child:
            got = _ended_by(records, i)
            if got is not None:
                found.add(got)
    return sorted(found)


def of_finding(f: Mapping[str, Any], records: Sequence[Mapping[str, Any]]) -> list[int]:
    """OEV-B2: the events a stored finding holds; a finding with none gets them by deriving its segment again from
    the run log (`records`, the thread's log)."""
    held = f.get("events")
    if isinstance(held, list):
        return [int(s) for s in held if isinstance(s, int)]
    from tempergraph.improve import causes

    started = str(f.get("segment_started") or "")
    starts = [i for i, r in enumerate(records) if r.get("kind") == "run_started"]
    first = next((i for i in starts if str(records[i].get("ts") or "") == started), None)
    if first is None:
        return []
    end = next((i for i in starts if i > first), len(records))
    seg = list(records[first:end])
    for g in causes.derive(seg, history=list(records[:end])):
        if all(g.get(k) == f.get(k) for k in ("unit", "cause")) and str(g.get("child") or "") == str(f.get("child") or "") \
                and g.get("check_id") == f.get("check_id"):
            return events_of(g, seg)
    return []


def text_order(f: Mapping[str, Any]) -> tuple[str, tuple[str, ...], str]:
    from tempergraph.improve import cause_ids

    return str(f.get("cause") or ""), cause_ids.key_ids(f), str(f.get("unit") or "")


def groups(items: Sequence[tuple[Mapping[str, Any], str]]) -> list[list[int]]:
    """OEV-B4: the indexes of the items (finding, repository) that make one report: the same thread, side, workflow
    and repository, joined directly or through others by a shared event. Each list is in the order given."""
    parent = list(range(len(items)))

    def find(x: int) -> int:
        while parent[x] != x:
            parent[x] = parent[parent[x]]
            x = parent[x]
        return x

    owner: dict[tuple[Any, ...], int] = {}
    for n, (f, repo) in enumerate(items):
        for e in f.get("events") or ():
            key = (f.get("thread"), f.get("side"), f.get("workflow"), repo, e)
            if key in owner:
                parent[find(n)] = find(owner[key])
            else:
                owner[key] = n
    out: dict[int, list[int]] = {}
    for n in range(len(items)):
        out.setdefault(find(n), []).append(n)
    return sorted(out.values(), key=lambda g: g[0])


def lead_order(findings: Sequence[Mapping[str, Any]], tracked: Sequence[bool]) -> list[int]:
    """OEV-B6, OEV-B7: the indexes of a group's findings, leading first: by rank, then those whose cause has an open
    issue, then in text order."""
    return sorted(range(len(findings)), key=lambda i: (rank(findings[i].get("cause")), not tracked[i],
                                                      text_order(findings[i])))
