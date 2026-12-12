"""The typed result of a cause analysis as one comment on the cause's open loop issue (spec loop-analysis-result,
LAR-B1 to LAR-B6).

The comment holds fields of declared types only: the remedy classes and places as `enum`s, the confidence and the
shares as `number`s and the analysis's id as a `digest`. No sentence, candidate, file name or citation of the record is
read. This module imports nothing from `filing`.
"""

from __future__ import annotations

import hashlib
import json
from collections.abc import Mapping
from pathlib import Path
from typing import Any

from tempergraph.improve import report_fields, report_sets
from tempergraph.improve.loop_text import first_line

KIND = "analysis_commented"  # the record kind the loop's log holds for a written analysis (LAR-B3)
_REAL_PLACES = ("engine", "environment", "request")


def newest_recorded(root: Path, workflow: str, cluster_id: str) -> dict[str, Any] | None:
    """LAR-B2: the newest analysis of the cluster, and only when its state is `recorded`."""
    from tempergraph.improve import analysis

    try:
        rec = analysis.newest(root, workflow, cluster_id)
    except Exception:  # noqa: BLE001 - an unreadable store writes nothing (SIL-B1)
        return None
    return rec if rec is not None and rec.get("state") == "recorded" else None


def digest(analysis_id: str) -> str:
    """The analysis's id as a `digest` (hex and `-`, at most 64 characters); an id of another form is hashed."""
    return analysis_id if report_fields.admit("digest", analysis_id) is not None \
        else hashlib.sha256(analysis_id.encode()).hexdigest()[:12]


def place_word(place: Any) -> str:
    """LAR-B5: the word `engine`, `environment` or `request`, and `withheld` for anything else (a path)."""
    return place if place in _REAL_PLACES else "withheld"


def _is_number(v: Any) -> bool:
    return report_fields.admit("number", v) is not None


def _emit(collector: Any, field: str, value: Any, allowed: Any = None) -> None:
    if collector is not None:
        collector.emit("comment", field, value, allowed)


def comment(rec: Mapping[str, Any], collector: Any = None) -> str | None:
    """LAR-B1, LAR-B4: the comment of a `recorded` analysis, or None when its typed fields cannot be read. The gate
    collector gets each field as it is written."""
    classes = report_sets.ANALYSIS_CLASSES
    places = report_sets.ANALYSIS_PLACES
    cls, conf = rec.get("remedy_class"), rec.get("confidence")
    if cls not in classes or not _is_number(conf) or not isinstance(rec.get("analysis_id"), str):
        return None
    subs = []
    for s in rec.get("sub_causes") or ():
        if not isinstance(s, Mapping) or s.get("remedy_class") not in classes or not _is_number(s.get("share")):
            return None
        subs.append(s)
    aid = digest(str(rec["analysis_id"]))
    _emit(collector, "first_line", first_line())
    _emit(collector, "analysis_id", aid)
    _emit(collector, "analysis_remedy_class", cls, classes)
    place = place_word(rec.get("place"))
    _emit(collector, "analysis_place", place, places)
    _emit(collector, "analysis_confidence", conf)
    rows = [first_line(), "", f"**Cause analysis** `{aid}`", f"- Remedy class: `{cls}`", f"- Place: `{place}`",
            f"- Confidence: {conf}"]
    for n, s in enumerate(subs, 1):
        sub_place = place_word(s.get("place"))
        _emit(collector, "analysis_remedy_class", s["remedy_class"], classes)
        _emit(collector, "analysis_place", sub_place, places)
        _emit(collector, "analysis_share", s["share"])
        rows.append(f"- Sub-cause {n}: remedy class `{s['remedy_class']}`, place `{sub_place}`, share {s['share']}")
    return "\n".join(rows)


def written(root: Path) -> set[tuple[str, int, str]]:
    """LAR-B3: `(repository, issue number, analysis id)` of every `analysis_commented` record of every thread's loop
    log of the state root, and of every analysis comment the reports ledger holds as sent (the one `improve outbox
    send` sends leaves no loop record). An unreadable file or line is skipped."""
    out: set[tuple[str, int, str]] = set()
    try:
        from tempergraph.improve import reports

        for row in reports.ledger_rows(root):
            parts = str(row.get("key") or "").split("|")  # `repo|fingerprint|analysis id`, a "seen again" row has two
            if row.get("state") == "sent" and row.get("kind") == reports.COMMENT and len(parts) == 3:
                out.add((parts[0], int(row["number"]), parts[2]))
    except (ValueError, TypeError, KeyError, OSError):
        pass
    for path in sorted((root / "runs").glob("*/*/loop.jsonl")):
        try:
            lines = path.read_text(encoding="utf-8").splitlines()
        except OSError:
            continue
        for ln in lines:
            try:
                rec = json.loads(ln)
                if rec.get("kind") == KIND:
                    out.add((str(rec["repo"]), int(rec["number"]), str(rec["analysis_id"])))
            except (ValueError, TypeError, KeyError, AttributeError):
                continue
    return out
