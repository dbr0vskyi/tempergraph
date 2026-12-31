"""The loop's summary (SIL-B22): what one loop child left, short enough to show beside what waits on a person.

One `loop_summary` record per ticket in the thread's `loop.jsonl`: the findings the thread holds, the issues this
child opened or commented on, and the three kept review observations with the highest confidence, as category, unit
and confidence and never a note, and `review_failed`, the reviews that ended failed counted by error class (SIL-B24):
a review ended failed when the latest `review_done` or `review_failed` record of its session is `review_failed`, and
a `review_failed` record naming no session counts as one review of class `error`. `capped` is the creates the exit kept
for the daily issue cap (0 in a dry run) and `issue_cap` the ticket's cap or the word `none` for no cap (SIL-B53). `held_back` is the findings
recorded instead of filed counted by reason, `{}` when none, in a filing, a dry run and under autonomy `record`
(SIL-B54). `undeclared_field` is the reports withheld because they would hold a field the list of report fields
does not declare, held only when above 0 (LRF-B20). `attention` and the detail
document read it (CLI-B20, RDD-B7).
"""

from __future__ import annotations

from collections.abc import Mapping, Sequence
from pathlib import Path
from typing import Any

from tempergraph.improve import digest as digestmod
from tempergraph.improve import review
from tempergraph.improve.record import _jsonl, read_findings
from tempergraph.store.layout import now_iso, run_dir

TOP = 3
FILED_OPS = frozenset({"filed", "commented"})
SPEND_KINDS = ("judges", "reviews", "analyses", "proposals", "trials")


def _top(records: Sequence[Mapping[str, Any]]) -> list[dict[str, Any]]:
    kept: list[dict[str, Any]] = []
    for r in records:  # plan order: the order the reviews ran in
        if r.get("kind") != "review_done":
            continue
        unit = digestmod.parse_key(str(r.get("session_key")))[0]
        for o in r.get("observations") or []:
            if o.get("check") == "kept":
                conf = o.get("confidence")
                kept.append({"category": o.get("category"), "unit": unit,
                             "confidence": float(conf) if isinstance(conf, int | float) else None})
    kept.sort(key=lambda o: -(o["confidence"] if o["confidence"] is not None else -1.0))  # stable: ties keep plan order
    return kept[:TOP]


def _review_failed(records: Sequence[Mapping[str, Any]]) -> dict[str, int]:
    """SIL-B24: the failed reviews by `error_class`; a record with no class counts as `error`."""
    counts: dict[str, int] = {}
    for r in review.failed_records(records):
        cls = str(r.get("error_class") or "error") if r.get("session_key") else "error"
        counts[cls] = counts.get(cls, 0) + 1
    return counts


def _held_back(results: Sequence[Mapping[str, Any]]) -> dict[str, int]:
    """SIL-B54: the findings recorded instead of filed, counted by reason; no reason counts as `unknown`."""
    counts: dict[str, int] = {}
    for r in results:
        if r.get("op") == "recorded":
            reason = str(r.get("reason") or "unknown")
            counts[reason] = counts.get(reason, 0) + 1
    return counts


def build(root: Path, workflow: str, task_id: str, results: Sequence[Mapping[str, Any]], *,
          filing: str | None = None, filing_source: str | None = None,
          issue_cap: int | str | None = None, sent: Sequence[Mapping[str, Any]] = (), waiting: int = 0,
          withheld: int = 0, notice: str | None = None,
          lens_rows: Sequence[Mapping[str, Any]] = (),
          spend: Mapping[str, Mapping[str, float]] | None = None) -> dict[str, Any]:
    """The `loop_summary` record of the child that has just handled the thread's ticket (LFS-B5, LFS-B6, SIL-B52).

    `capped` is the creates the exit kept for the daily cap (0 in a dry run); `issue_cap` is the ticket's cap or the word `none` for no cap (SIL-B53).
    `sent` is each report sent at this exit with kind, repository, number and link, `waiting` the outbox's entries when
    the child ended, `withheld` the reports withheld at this exit and `notice` the text of SIL-B57, held only when
    given (SIL-B55, SIL-B56)."""
    records = _jsonl(run_dir(root, workflow, task_id) / "loop.jsonl")
    out: dict[str, Any] = {"ts": now_iso(), "kind": "loop_summary", "thread": f"{workflow}/{task_id}",
                           "recorded": len(read_findings(root, workflow, task_id)),
                           "filed": sum(1 for r in results if r.get("op") in FILED_OPS), "top": _top(records),
                           "review_failed": _review_failed(records),
                           "capped": sum(1 for r in results if r.get("op") == "capped"),
                           "held_back": _held_back(results), "sent": [dict(r) for r in sent],
                           "waiting": int(waiting), "withheld": int(withheld)}
    unread = sum(1 for r in results if r.get("op") == "list_unreadable")
    if unread:  # SIL-B53: the creates kept because an issue list could not be read (LFS-B18), held only when any
        out["list_unreadable"] = unread
    undeclared = sum(1 for r in results if r.get("op") == "undeclared_field")
    # a report withheld for a refused value (LRG-B2) counts in `withheld` only: the child counts it from the ledger
    # rows, and the summary holds no member of its own for it
    if undeclared:  # LRF-B20: the reports withheld for a field the list does not declare, held only when any
        out["undeclared_field"] = undeclared
    if spend is not None:  # SIL-B66: by kind of work, a kind that cost nothing left out, empty when nothing was spent
        paid = {k: {"reported": round(float((spend.get(k) or {}).get("reported") or 0), 4),
                    "estimated": round(float((spend.get(k) or {}).get("estimated") or 0), 4)}
                for k in SPEND_KINDS}
        out["spend"] = {k: v for k, v in paid.items() if v["reported"] > 0 or v["estimated"] > 0}
    if notice:
        out["notice"] = notice
    if lens_rows:  # LCR-B8: the cross-run rules' findings of this child, held only when any
        out["rules"] = [dict(r) for r in lens_rows]
    if issue_cap is not None:
        out["issue_cap"] = issue_cap
    if filing is not None:
        out["filing"] = filing
    if filing_source is not None:
        out["filing_source"] = filing_source
    return out


# HLF-B16: one failing pass in a row names nothing (a failure followed by a good pass is a transient, and the newest pass
# alone may be the first of many); two in a row is the first that repeats. A constant of the spec, not a parameter.
HOLD_STREAK_FROM = 2


def ordered_passes(per_thread: Mapping[str, Sequence[Mapping[str, Any]]]) -> list[dict[str, Any]]:
    """Every `loop_summary` record with a `ts`, oldest first: by the `ts` text, then thread name, then place in its log."""
    rows = [(str(r["ts"]), thread, i, dict(r)) for thread, recs in per_thread.items()
            for i, r in enumerate(recs) if r.get("kind") == "loop_summary" and r.get("ts")]
    rows.sort(key=lambda t: t[:3])
    return [r[3] for r in rows]


def hold_streak(passes: Sequence[Mapping[str, Any]]) -> tuple[int, str | None]:
    """The failing passes in a row from the newest, and the `ts` of the oldest counted (HLF-B14, HLF-B15).

    A pass whose `held_back` holds `hold_unavailable` above 0 counts; an idle pass (`filed` 0 and a `held_back`
    that is missing, empty or counts no finding) is skipped; any other pass ends the walk."""
    count, since = 0, None

    def positive(v: Any) -> bool:
        return isinstance(v, int) and not isinstance(v, bool) and v > 0

    for p in reversed(passes):
        held = p.get("held_back")
        n = held.get("hold_unavailable") if isinstance(held, dict) else None
        if positive(n):
            count, since = count + 1, str(p.get("ts"))
        elif (p.get("filed") or 0) == 0 and not (isinstance(held, dict) and any(positive(v) for v in held.values())):
            continue
        else:
            break
    return count, since


def workflow_passes(root: Path, workflow: str) -> list[dict[str, Any]]:
    """Every pass of a workflow over all its threads, each thread's `loop.jsonl` read once."""
    base = root / "runs" / workflow
    per_thread = {d.name: _jsonl(d / "loop.jsonl") for d in (sorted(base.iterdir()) if base.is_dir() else ())
                  if d.is_dir()}
    return ordered_passes(per_thread)


def thread_newest(root: Path, workflow: str, task_id: str) -> dict[str, Any] | None:
    """The newest `loop_summary` record of one thread, or None until a loop child has ended."""
    found = [r for r in _jsonl(run_dir(root, workflow, task_id) / "loop.jsonl") if r.get("kind") == "loop_summary"]
    return max(found, key=lambda r: str(r.get("ts") or "")) if found else None


def newest(root: Path, workflow: str, task_id: str | None = None) -> dict[str, Any] | None:
    """The newest summary of a thread, or of the workflow when no thread is named (the latest of its threads)."""
    if task_id is not None:
        return thread_newest(root, workflow, task_id)
    base = root / "runs" / workflow
    found = [s for d in (sorted(base.iterdir()) if base.is_dir() else ()) if d.is_dir()
             for s in [thread_newest(root, workflow, d.name)] if s is not None]
    return max(found, key=lambda r: str(r.get("ts") or "")) if found else None
