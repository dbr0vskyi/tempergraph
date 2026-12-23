"""How each judge behaves, counted from the run logs alone (JBC-B1 to JBC-B18).

Pure and read-only: no model call, no code-host call and no text of a run in the rows; only ids, the closed status
words, counts and times. One row for each gate and criterion a judge graded inside a window. A count from runs,
not a calibration: nothing here is read by `evals bar` (JBC-B12, JBC-B13).
"""

from __future__ import annotations

import json
from collections.abc import Mapping, Sequence
from dataclasses import dataclass, field
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

from tempergraph.improve import params

LABEL = "count from runs, not a calibration"
MIN_CASES = "judge_counts.min_cases"
NOT_ENOUGH = "not enough runs"
STATUSES = ("MET", "UNMET", "PARTIAL", "UNVERIFIABLE", "N/A")
UNSURE = ("UNVERIFIABLE", "PARTIAL")
NOT_MET = ("UNMET", "PARTIAL", "UNVERIFIABLE")
FIGURES = ("unsure", "unread_pause", "reread_changed", "flip", "judge_error", "contradicted")


def _when(ts: Any) -> datetime | None:
    try:
        t = datetime.fromisoformat(str(ts).replace("Z", "+00:00"))
    except ValueError:
        return None
    return t if t.tzinfo is not None else t.replace(tzinfo=UTC)


@dataclass
class _Count:
    count: int = 0
    of: int = 0
    not_recorded: int = 0
    not_given: int = 0


@dataclass
class _Row:
    graded: int = 0
    statuses: dict[str, int] = field(default_factory=lambda: dict.fromkeys(STATUSES, 0))
    figs: dict[str, _Count] = field(default_factory=lambda: {k: _Count() for k in FIGURES})
    faulted: set[tuple[str, int]] = field(default_factory=set)


@dataclass
class _Judged:
    jid: tuple[str, int]
    rec: dict[str, Any]
    unit: str
    item: Any
    grades: dict[str, str]
    counted: bool  # inside the window


def _records(path: Path) -> list[dict[str, Any]]:
    try:
        lines = path.read_text(encoding="utf-8").splitlines()
    except OSError:
        return []
    out: list[dict[str, Any]] = []
    for ln in lines:
        try:
            r = json.loads(ln)
        except ValueError:
            continue
        if isinstance(r, dict):
            out.append(r)
    return out


def _grades(rec: Mapping[str, Any]) -> dict[str, str]:
    """JBC-B1: the criteria a judge graded, by id or number; an entry with no `n` is the check's and is left out."""
    out: dict[str, str] = {}
    for s in rec.get("statuses") or ():
        if isinstance(s, dict) and s.get("n") is not None:
            out[str(s["id"]) if s.get("id") is not None else str(s["n"])] = str(s.get("status") or "").upper()
    return out


def _fig(c: _Count, minimum: int) -> dict[str, Any]:
    few = c.of < minimum
    out: dict[str, Any] = {"count": c.count, "of": c.of, "rate": None if few else round(c.count / c.of, 4),
                           "too_few": few, "not_recorded": c.not_recorded}
    return out


def rows(root: Path, workflow: str, since: datetime | None) -> list[dict[str, Any]]:
    """The rows of a workflow inside a window (`since` None: every judgement), in the order of JBC-B18."""
    minimum = int(params.value(MIN_CASES))
    table: dict[tuple[str, str], _Row] = {}

    def row(unit: str, crit: str) -> _Row:
        return table.setdefault((unit, crit), _Row())

    for log in sorted((root / "runs" / workflow).glob("*/run.jsonl")):
        thread = log.parent.name
        last: dict[tuple[str, Any], _Judged] = {}  # the latest judgement of a unit and item
        asked: dict[tuple[str, Any], _Judged] = {}  # a pause waiting for its answer
        mets: list[tuple[str, str, _Judged, bool]] = []  # a MET grade, and whether a later gate already failed it
        for n, rec in enumerate(_records(log)):
            kind, unit, item = rec.get("kind"), str(rec.get("unit")), rec.get("item")
            key = (unit, item)
            if kind == "judgement":
                grades = _grades(rec)
                if not grades:
                    continue
                at = _when(rec.get("ts"))
                j = _Judged((thread, n), rec, unit, item, grades, since is None or (at is not None and at >= since))
                _judgement(j, last.get(key), mets, row)
                last[key] = j
            elif kind == "pause" and key in last:
                j = last[key]
                if j.counted and j.rec.get("blockers"):
                    asked[key] = j
                    if rec.get("reason") == "unread_place":
                        for c in {str(b) for b in j.rec["blockers"]} & set(j.grades):
                            r = row(unit, c)
                            r.figs["unread_pause"].count += 1
                            r.faulted.add(j.jid)
            elif kind == "human" and key in asked:
                j = asked.pop(key)
                for c in {str(b) for b in j.rec["blockers"]} & set(j.grades):
                    f, r = row(unit, c).figs["judge_error"], row(unit, c)
                    f.of += 1
                    if not rec.get("operator_reason"):
                        f.not_given += 1
                    elif rec.get("operator_reason") == "judge_error":
                        f.count += 1
                        r.faulted.add(j.jid)
    out = []
    for (unit, crit), r in table.items():
        r.figs["unsure"].of = r.figs["unread_pause"].of = r.graded
        out.append(_row_json(unit, crit, r, minimum))
    out.sort(key=_order(minimum))
    return out


def _judgement(j: _Judged, before: _Judged | None, mets: list[tuple[str, str, _Judged, bool]],
               row: Any) -> None:
    if j.counted:
        reread = j.rec.get("reread")
        first = reread.get("first") if isinstance(reread, dict) else None
        for crit, status in j.grades.items():
            r = row(j.unit, crit)
            r.graded += 1
            if status in r.statuses:
                r.statuses[status] += 1
            if status in UNSURE:
                r.figs["unsure"].count += 1
                r.faulted.add(j.jid)
            if reread is not None:
                f = r.figs["reread_changed"]
                if not isinstance(first, dict):
                    f.not_recorded += 1
                elif crit in first:
                    f.of += 1
                    if str(first[crit]).upper() != status:
                        f.count += 1
                        r.faulted.add(j.jid)
            if status == "MET":
                r.figs["contradicted"].of += 1
    # JBC-B8: a MET grade of a criterion that a later gate of the thread graded UNMET
    for crit, status in j.grades.items():
        if status == "UNMET":
            for i, (u, c, was, done) in enumerate(mets):
                if c == crit and u != j.unit and not done:
                    mets[i] = (u, c, was, True)
                    if was.counted:
                        row(u, c).figs["contradicted"].count += 1
                        row(u, c).faulted.add(was.jid)
    mets.extend((j.unit, c, j, False) for c, s in j.grades.items() if s == "MET" and j.counted)
    # JBC-B6: the previous judgement of this unit and item of the same visit, and the next attempt that followed it
    if before is not None and before.counted and int(j.rec.get("attempt") or 0) > int(before.rec.get("attempt") or 0):
        since = j.rec.get("files_since")
        for crit, status in before.grades.items():
            if status not in NOT_MET:
                continue
            f = row(before.unit, crit).figs["flip"]
            fact = since.get(crit) if isinstance(since, dict) else None
            if not isinstance(fact, dict):
                f.not_recorded += 1
            elif int(fact.get("cited") or 0) > 0:
                f.of += 1
                if j.grades.get(crit) == "MET" and int(fact.get("changed") or 0) == 0:
                    f.count += 1
                    row(before.unit, crit).faulted.add(before.jid)


def _item(r: Mapping[str, Any]) -> str:
    return "" if r.get("item") in (None, "", "none") else str(r["item"])


def pause_criteria(pause: Mapping[str, Any], judged: Mapping[str, Any] | None) -> list[str]:
    """JFF-B1: the criteria a pause names, as ids only: the blockers of the gate's last judgement for an unread place,
    those of them graded UNVERIFIABLE for an unresolved gap, the criteria that repeat for a repeated block."""
    reason = pause.get("reason")
    if reason == "block_repeat":
        return [str(e["criterion"]) for e in pause.get("block_repeat") or ()
                if isinstance(e, Mapping) and e.get("criterion") is not None]
    if judged is None:
        return []
    blockers = [str(b) for b in judged.get("blockers") or ()]
    if reason == "unread_place":
        return blockers
    if reason == "unresolved_gap":
        grades = _grades(judged)
        return [b for b in blockers if grades.get(b) == "UNVERIFIABLE"]
    return []


def flips(log: Sequence[Mapping[str, Any]], start: int = 0) -> list[tuple[str, str, str]]:
    """JFF-B2: one `(unit, item, criterion)` for each flip (JBC-B6) whose second judgement sits at `start` or later in
    `log`: a grade not met whose cited files are as they were at the next attempt's MET."""
    out: list[tuple[str, str, str]] = []
    last: dict[tuple[str, str], tuple[Mapping[str, Any], dict[str, str]]] = {}
    for n, rec in enumerate(log):
        if rec.get("kind") != "judgement":
            continue
        grades = _grades(rec)
        if not grades:
            continue
        key = (str(rec.get("unit")), _item(rec))
        before = last.get(key)
        last[key] = (rec, grades)
        if before is None or n < start or int(rec.get("attempt") or 0) <= int(before[0].get("attempt") or 0):
            continue
        since = rec.get("files_since")
        for crit, status in before[1].items():
            fact = since.get(crit) if isinstance(since, dict) else None
            if status in NOT_MET and isinstance(fact, dict) and int(fact.get("cited") or 0) > 0 \
                    and int(fact.get("changed") or 0) == 0 and grades.get(crit) == "MET":
                out.append((key[0], key[1], crit))
    return out


def repeat_facts(log: Sequence[Mapping[str, Any]], at: int, criterion: str) -> dict[str, dict[str, int]]:
    """JFF-B5 to JFF-B8: what the records show of one repeat of `criterion` at the pause `log[at]`: whether the
    blocker's evidence digest and the files it cites are as on the earlier visit, and how a decision answered the
    pause. Counts of closed words only; a fact no record holds is `not recorded`."""
    from tempergraph.improve.pause_facts import OPERATOR_REASONS

    pause = log[at]
    unit, item = str(pause.get("unit")), _item(pause)
    entry = next((e for e in pause.get("block_repeat") or () if isinstance(e, Mapping)
                  and str(e.get("criterion")) == criterion), {})
    visits = sorted(int(v["visit"]) for v in entry.get("visits") or () if isinstance(v, Mapping)
                    and isinstance(v.get("visit"), int))
    by_visit: dict[int, list[Mapping[str, Any]]] = {}
    visit = 0
    for rec in log[:at]:
        if str(rec.get("unit")) != unit:
            continue
        if rec.get("kind") == "unit_entered":
            visit = int(rec["visit"]) if isinstance(rec.get("visit"), int) else visit + 1
        elif rec.get("kind") == "judgement" and _item(rec) == item:
            by_visit.setdefault(visit, []).append(rec)
    now = visits[-1] if visits else visit
    earlier = [v for v in visits if v < now]
    facts: dict[str, dict[str, int]] = {"text": {}, "files": {}, "answers": {}}

    def put(name: str, word: str) -> None:
        facts[name][word] = facts[name].get(word, 0) + 1

    def digest(rec: Mapping[str, Any] | None) -> str | None:
        got = ((rec or {}).get("digests") or {}).get(criterion)
        return str(got["digest"]) if isinstance(got, dict) and got.get("digest") else None

    latest = by_visit.get(now, [])
    before = by_visit.get(earlier[-1], []) if earlier else []
    a, b = digest(latest[-1] if latest else None), digest(before[-1] if before else None)
    put("text", "not recorded" if a is None or b is None else "same" if a == b else "different")
    since = (latest[0].get("files_since") if latest else None) or {}
    fact = since.get(criterion) if isinstance(since, dict) else None
    if isinstance(fact, dict) and int(fact.get("cited") or 0) > 0:
        put("files", "changed" if int(fact.get("changed") or 0) > 0 else "unchanged")
    else:
        put("files", "not recorded")
    human = next((r for r in log[at + 1:] if r.get("kind") == "human" and str(r.get("unit")) == unit
                  and _item(r) == item), None)
    given = None if human is None else human.get("operator_reason")
    put("answers", "not answered" if human is None else given if given in OPERATOR_REASONS else "not given")
    return {k: v for k, v in facts.items() if v}


def _row_json(unit: str, crit: str, r: _Row, minimum: int) -> dict[str, Any]:
    out: dict[str, Any] = {"gate": unit, "criterion": crit, "graded": r.graded, "statuses": dict(r.statuses)}
    for name in FIGURES:
        out[name] = _fig(r.figs[name], minimum)
    out["judge_error"]["not_given"] = r.figs["judge_error"].not_given
    out["fault_share"] = _fig(_Count(count=len(r.faulted), of=r.graded), minimum)
    return out


def _order(minimum: int) -> Any:
    def key(r: dict[str, Any]) -> tuple[Any, ...]:
        share = r["fault_share"]
        if share["too_few"]:
            return (1, 0, -share["count"], r["gate"], r["criterion"])
        return (0, -share["rate"], -share["count"], r["gate"], r["criterion"])
    return key


def top_faults(table: list[dict[str, Any]]) -> dict[str, Any]:
    """JBC-B14: up to three rows with the largest share among the rows at the minimum, or `not enough runs` with the
    number of rows and of rows that reach the minimum."""
    at_minimum = [r for r in table if not r["fault_share"]["too_few"]]
    top = [{"gate": r["gate"], "criterion": r["criterion"], "faulted": r["fault_share"]["count"],
            "graded": r["graded"]} for r in at_minimum[:3]]
    return {"label": LABEL, "rows": top, "not_derived": None if top else NOT_ENOUGH,
            "rows_total": len(table), "rows_at_minimum": len(at_minimum)}


def report(root: Path, workflow: str, window: str, since: datetime | None) -> dict[str, Any]:
    return {"schema_version": 1, "workflow": workflow, "window": window, "since": since.isoformat() if since else None,
            "label": LABEL, "params": [params.PARAMS[MIN_CASES].to_json()], "rows": rows(root, workflow, since)}


def _fig_text(f: Mapping[str, Any]) -> str:
    s = f"{f['count']} of {f['of']}" + (" too few cases" if f["too_few"] else f" ({f['rate']:.0%})")
    return s + (f", {f['not_recorded']} not recorded" if f["not_recorded"] else "")


def text(doc: Mapping[str, Any]) -> str:
    lines = [f"judges of {doc['workflow']}, window {doc['window']}: {doc['label']}"]
    for p in doc["params"]:
        lines.append(f"param {p['name']} = {p['value']} ({p['provenance']}, {p['source']})")
    if not doc["rows"]:
        lines.append("no judgement inside the window")
    for r in doc["rows"]:
        st = ", ".join(f"{k} {v}" for k, v in r["statuses"].items())
        lines.append(f"{r['gate']} {r['criterion']}: graded {r['graded']} ({st}); fault share {_fig_text(r['fault_share'])}")
        lines.append("  " + "; ".join(f"{k.replace('_', ' ')} {_fig_text(r[k])}" for k in FIGURES))
    return "\n".join(lines) + "\n"
