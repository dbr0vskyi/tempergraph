"""Kept review findings that reach a person (SRV-B28, ALN-B19, ALN-B34).

A `review_repeat` finding files through the loop's normal path. An artifact observation files only once it is
corroborated: by the same category kept on the same unit by the artifact reviews of `review.repeat_runs` runs of the
workflow, by a `review_repeat` finding on that unit in the run, or by a model-free fault of the run on that unit. It
is then recorded as one `artifact_observation:<category>` finding per unit and category in the run, with ids and
numbers only, never a note. An observation that is not corroborated stays in `improve backlog` and files nothing.
"""

from __future__ import annotations

from collections.abc import Mapping
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

from tempergraph.improve import causes as causemod
from tempergraph.improve import params
from tempergraph.improve.record import _jsonl, append_findings, fingerprint, read_findings
from tempergraph.store.layout import run_dir

PREFIX = "artifact_observation:"
# lenses whose findings rest on a model or are not faults; a `defect` record is a review's reading written down (PPD-B17)
NOT_MODEL_FREE = frozenset({"review", "artifact", "cost", "defect"})


def kept(root: Path, workflow: str, task_id: str) -> set[tuple[str, str]]:
    """The (unit, category) pairs the run's latest artifact review kept, one per unit it is about."""
    done = [r for r in _jsonl(run_dir(root, workflow, task_id) / "loop.jsonl") if r.get("kind") == "artifact_review_done"]
    if not done:
        return set()
    return {(str(u), str(o.get("category"))) for o in done[-1].get("observations") or ()
            if isinstance(o, Mapping) and o.get("check") == "kept" for u in o.get("units") or ()}


def _runs_keeping(root: Path, workflow: str) -> dict[tuple[str, str], list[str]]:
    base = root / "runs" / workflow
    out: dict[tuple[str, str], list[str]] = {}
    for d in sorted(base.iterdir()) if base.is_dir() else ():
        for pair in kept(root, workflow, d.name):
            out.setdefault(pair, []).append(d.name)
    return out


def _model_free(f: Mapping[str, Any]) -> bool:
    base = str(f.get("cause") or "").split(":", 1)[0]
    return f.get("class") == "fault" and f.get("lens") not in NOT_MODEL_FREE and base != "outcome_unmet"


def record_artifact(root: Path, workflow: str, task_id: str, thread: str) -> list[dict[str, Any]]:
    """ALN-B34: one finding per kept and corroborated (unit, category) of the run, not yet recorded in the run;
    appended to the thread's findings and returned."""
    from tempergraph.improve.repeat import CARRIED

    mine = kept(root, workflow, task_id)
    if not mine:
        return []
    existing = read_findings(root, workflow, task_id)
    done = {(str(f.get("unit")), str(f.get("cause"))) for f in existing}
    carried = {k: existing[0][k] for k in CARRIED if existing and k in existing[0]}
    across = _runs_keeping(root, workflow)
    need = int(params.value("review.repeat_runs"))
    at = datetime.now(UTC).isoformat(timespec="seconds")
    lines: list[dict[str, Any]] = []
    for unit, category in sorted(mine):
        cause = PREFIX + category
        if (unit, cause) in done:
            continue
        runs = across.get((unit, category), [])
        by: str | None = None
        if len(runs) >= need:
            by = "repeat"
        elif any(f.get("unit") == unit and str(f.get("cause") or "").startswith("review_repeat:")
                 and f.get("class") == "fault" for f in existing):
            by = "review_repeat"
        else:
            hit = next((f for f in existing if f.get("unit") == unit and _model_free(f)), None)
            if hit is not None:
                by = "finding:" + str(hit.get("cause") or "").split(":", 1)[0]
        if by is None:
            continue
        c = causemod.cause_of(cause)
        lines.append({"kind": "finding", "thread": thread, "workflow": workflow, **carried, "segment_exit": None,
                      "unit": unit, "cause": cause, "class": c.klass, "side": c.side, "count": max(len(runs), 1),
                      "remedy": c.remedy, "fingerprint": fingerprint(c.side, workflow, cause, unit), "at": at,
                      "lens": "artifact", "category": category, "runs": runs, "corroborated_by": by})
    append_findings(root, workflow, task_id, thread, lines)
    return lines
