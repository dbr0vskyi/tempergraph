"""`improve review recheck`: the current citation check applied to stored observations, with no model call and
nothing written (SRV-B62, SRV-B63).

An observation is not checked, and counts as no move, when its session has no stored digest, or when the turns its
view held or the judge's answer are needed and the session's logs are pruned.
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


def _view_turns(done: Mapping[str, Any], earlier: Sequence[Mapping[str, Any]], d: Mapping[str, Any],
                session_dir: Path) -> set[int] | None:
    """The turns the review's view held: stored with it, else those of the plan's slices, with the cited turns of an
    observation it kept; None when they cannot be told."""
    held = done.get("view_turns")
    if held is None:
        held = _slices(earlier, str(done.get("session_key")))
    if held == "all":
        held = [[1, int(d.get("turns") or 0)]]
    if held is None:
        logged = digestmod.turns(session_dir)[0]
        if not logged:
            return None
        held = [[1, len(logged)]]
    out = {n for a, b in held for n in range(int(a), int(b) + 1)}
    for o in done.get("observations") or []:
        if o.get("check") == "kept":
            out.update(int(n) for n in o.get("turns") or [] if str(n).isdigit())
    return out


def recheck(root: Path, workflow: str | None = None, version: str | None = None, window: str = "all",
            units: Units | None = None) -> dict[str, Any]:
    """Per category, how many stored observations of the reviews named would now move from dropped to kept, from kept
    to dropped, or could not be checked."""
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
            view_turns: set[int] | None = None
            beyond: bool | None = None  # None: the judge's answer cannot be read
            if stored is not None:
                decl = declared[wf].get(digestmod.parse_key(key)[0])
                d, had = digestmod.restated(session_dir, stored, decl, run_records)
                view_turns = _view_turns(done, records[:i], d, session_dir)
                if digestmod.answered(session_dir) is not None:
                    beyond = review.out_of_reach(session_dir, d, had)
            for o in done.get("observations") or []:
                category = str(o.get("category"))
                row = moves.setdefault(category if category in review.CATALOG else "unknown",
                                       {"to_kept": 0, "to_dropped": 0, "not_checked": 0})
                if category not in review.CATALOG:  # decided before any turn or log is needed
                    why: str | None = "unknown_category"
                elif view_turns is None:
                    row["not_checked"] += 1
                    continue
                else:
                    why = review.reason(o, d, sorted(view_turns), beyond_reach=bool(beyond))
                    if (why == "fact_not_held" and category == "judge_out_of_reach" and beyond is None
                            and d.get("kind") in digestmod.JUDGE_KINDS):
                        row["not_checked"] += 1
                        continue
                was_kept = o.get("check") == "kept"
                if was_kept != (why is None):
                    row["to_dropped" if was_kept else "to_kept"] += 1
    return {"schema_version": 1, "workflow": workflow, "version": version, "window": window,
            "moves": [{"category": c, **row} for c, row in sorted(moves.items())]}
