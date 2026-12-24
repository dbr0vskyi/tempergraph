"""`improve review recheck`: the current citation check applied to stored observations, with no model call and
nothing written (SRV-B62, SRV-B63).

An observation counts as no move, and apart, in two cases: `not_checked` when its session has no stored digest or the
judge's answer is needed and the session's logs are pruned (SRV-B62), and `view_unknown` when it would be kept only if
its view held a turn the stored review cannot show it held (SRV-B64).
"""

from __future__ import annotations

from collections.abc import Callable, Mapping, Sequence
from pathlib import Path
from typing import Any

from tempergraph.improve import digest as digestmod
from tempergraph.improve import review
from tempergraph.observe import report

Units = Callable[[str], Mapping[str, Any]]  # workflow -> its unit declarations, empty when it cannot be loaded


def _slices(records: Sequence[Mapping[str, Any]], key: str) -> Any:
    """The slices of the latest `review_planned` among `records` that targets the session; None without one."""
    for r in reversed(records):
        if r.get("kind") != "review_planned":
            continue
        for target in r.get("targets") or []:
            if target.get("session_key") == key:
                return target.get("slices", "all")
    return None


def _turns_in(ranges: Sequence[Sequence[Any]]) -> set[int]:
    return {n for a, b in ranges for n in range(int(a), int(b) + 1)}


def _view_turns(root: Path, workflow: str, task: str, records: Sequence[Mapping[str, Any]], i: int,
                d: Mapping[str, Any]) -> tuple[set[int], set[int]] | None:
    """For the review at `records[i]`: the turns its view certainly held and those it may have held (SRV-B64); None
    when no plan that read the session is stored. A review stored without `view_turns` may have cut its earliest turns
    for size."""
    done = records[i]
    stored = done.get("view_turns")
    if stored is not None:
        got = _turns_in(stored)
        return got, got
    if done.get("intent_cut"):
        return set(), set()  # SRV-B17: the intent alone was over the cap and no turn was left
    key = str(done.get("session_key"))
    slices = _slices(records[:i], key)
    if slices is None:
        return None
    planned = _turns_in([[1, int(d.get("turns") or 0)]] if slices == "all" else slices)
    # the evidence holds the view of the session's latest review only
    latest = not any(r.get("kind") == "review_done" and str(r.get("session_key")) == key for r in records[i + 1:])
    if latest and review.held_whole(root, workflow, task, key):
        return planned, planned
    kept = {n for o in done.get("observations") or [] if o.get("check") == "kept" for n in review._turns(o)}
    # the earliest turns are cut first: a planned turn after one the view held was held too
    return kept | {n for n in planned if kept and n > min(kept)}, planned | kept


def recheck(root: Path, workflow: str | None = None, version: str | None = None, window: str = "all",
            units: Units | None = None) -> dict[str, Any]:
    """Per category, how many stored observations of the reviews named would now move from dropped to kept or from kept
    to dropped, and how many are `not_checked` or `view_unknown`."""
    moves: dict[str, dict[str, int]] = {}
    declared: dict[str, Mapping[str, Any]] = {}
    for wf, tdir, _, records, picked in review.reviews(root, workflow, version, report.window(window)):
        if wf not in declared:
            declared[wf] = units(wf) if units is not None else {}
        run_records = review._jsonl(tdir / "run.jsonl")
        for i in picked:
            done = records[i]
            key = str(done.get("session_key"))
            session_dir = tdir / "sessions" / key
            stored = digestmod.read(root, wf, tdir.name, key)
            d: dict[str, Any] = {}
            seen: tuple[set[int], set[int]] | None = None
            beyond: bool | None = None  # None: the judge's answer cannot be read
            if stored is not None:
                decl = declared[wf].get(digestmod.parse_key(key)[0])
                d, had = digestmod.restated(session_dir, stored, decl, run_records)
                seen = _view_turns(root, wf, tdir.name, records, i, d)
                if digestmod.answered(session_dir) is not None:
                    beyond = review.out_of_reach(session_dir, d, had)
            for o in done.get("observations") or []:
                category = str(o.get("category"))
                row = moves.setdefault(category if category in review.CATALOG else "unknown",
                                       {"to_kept": 0, "to_dropped": 0, "not_checked": 0, "view_unknown": 0})
                if category not in review.CATALOG:  # decided before any turn or log is needed
                    why: str | None = "unknown_category"
                elif stored is None:
                    row["not_checked"] += 1
                    continue
                elif seen is None:
                    row["view_unknown"] += 1
                    continue
                else:
                    known, possible = seen  # checked as if every turn the view may have held was in it
                    why = review.reason(o, d, sorted(possible), beyond_reach=bool(beyond))
                    if (why == "fact_not_held" and category == "judge_out_of_reach" and beyond is None
                            and d.get("kind") in digestmod.JUDGE_KINDS):
                        row["not_checked"] += 1
                        continue
                    if why is None and not set(review._turns(o)) <= known:  # kept only if a turn not shown was held
                        row["view_unknown"] += 1
                        continue
                was_kept = o.get("check") == "kept"
                if was_kept != (why is None):
                    row["to_dropped" if was_kept else "to_kept"] += 1
    return {"schema_version": 1, "workflow": workflow, "version": version, "window": window,
            "moves": [{"category": c, **row} for c, row in sorted(moves.items())]}
