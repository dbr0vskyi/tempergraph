"""The listing of held findings (HLF-B8 to HLF-B10): the findings the loop holds back, from the loop logs and findings
of the state root.

Read-only and model-free: it reads files only, builds no code host and prints ids, cause codes, reason words and
numbers, never a text of a run.
"""

from __future__ import annotations

import json
from collections.abc import Iterable, Mapping, Sequence
from datetime import UTC, datetime, timedelta
from pathlib import Path
from typing import Any

from tempergraph.improve import filing, hold, params
from tempergraph.improve.record import read_findings

REASONS = ("one_run", "never_filed", "hold_unavailable")
FILED_KINDS = ("issue_filed", "issue_commented", "comment_edited")


def _when(value: Any) -> datetime | None:
    try:
        at = datetime.fromisoformat(str(value).replace("Z", "+00:00"))
    except ValueError:
        return None
    return at if at.tzinfo else at.replace(tzinfo=UTC)


def _lines(path: Path) -> Iterable[dict[str, Any]]:
    try:
        text = path.read_text(encoding="utf-8")
    except OSError:
        return
    for ln in text.splitlines():
        try:
            rec = json.loads(ln)
        except ValueError:
            continue
        if isinstance(rec, dict):
            yield rec


def _root_rows(root: Path, now: datetime) -> list[dict[str, Any]]:
    since = now - timedelta(days=int(params.value("pattern_rule.window_days")))
    logs = sorted((root / "runs").glob("*/*/loop.jsonl"))
    filed: dict[tuple[str, str], list[datetime]] = {}  # (workflow, fingerprint) -> when a filing touched it
    held: list[tuple[str, str, str, str, datetime, bool]] = []  # workflow, task, fingerprint, reason, when, dry run
    for log in logs:
        workflow, task = log.parent.parent.name, log.parent.name
        for r in _lines(log):
            at = _when(r.get("ts"))
            fingerprint = str(r.get("fingerprint") or "")
            if at is None or not fingerprint:
                continue
            kind, op = r.get("kind"), r.get("op")
            if kind in FILED_KINDS or (kind == "loop_result" and op == "grouped"):
                filed.setdefault((workflow, fingerprint), []).append(at)
            elif kind == "loop_result" and op == "recorded" and r.get("reason") in REASONS and at >= since:
                held.append((workflow, task, fingerprint, str(r["reason"]), at, r.get("dry_run") is True))
    findings: dict[str, list[dict[str, Any]]] = {}
    reruns: dict[str, dict[str, str]] = {}
    rows: list[tuple[datetime, dict[str, Any]]] = []
    latest: dict[tuple[str, str, str], tuple[str, datetime, bool]] = {}  # HLF-B12: the latest hold of each thread's finding
    for workflow, task, fingerprint, reason, at, dry in held:
        key3 = (workflow, task, fingerprint)
        if key3 not in latest or at >= latest[key3][1]:
            latest[key3] = (reason, at, dry)
    for (workflow, task, fingerprint), (reason, at, dry) in latest.items():
        if any(t > at for t in filed.get((workflow, fingerprint), ())):
            continue  # HLF-B9: a later filing took it off the list
        if workflow not in findings:
            findings[workflow] = [f for d in sorted((root / "runs" / workflow).iterdir()) if d.is_dir()
                                  for f in read_findings(root, workflow, d.name)]
            reruns[workflow] = hold.rerun_map(root, workflow)
        thread = f"{workflow}/{task}"
        own = next((f for f in findings[workflow]
                    if f.get("thread") == thread and f.get("fingerprint") == fingerprint), None)
        if own is None:
            continue
        runs = hold.runs_seen(filing.Candidate(finding=own), findings[workflow], reruns[workflow], now)
        row: dict[str, Any] = {"workflow": workflow, "thread": thread, "cause": str(own.get("cause") or ""),
                               "unit": str(own.get("unit") or ""), "reason": reason, "runs": runs}
        if dry:
            row["dry_run"] = True
        rows.append((at, row))
    rows.sort(key=lambda r: r[0], reverse=True)
    return [r for _, r in rows]


def listing(roots: Iterable[Path], now: datetime | None = None) -> list[dict[str, Any]]:
    """HLF-B8, HLF-B9: the findings still held, newest first, each with the runs that saw it now."""
    now = now or datetime.now(UTC)
    out: list[tuple[datetime, dict[str, Any]]] = []
    for root in roots:
        out += [(now, r) for r in _root_rows(Path(root), now)]
    return [r for _, r in out]


def text(rows: Sequence[Mapping[str, Any]]) -> str:
    lines = [f"{len(rows)} held"]
    lines += [f"{r['workflow']} {r['thread']} {r['cause']} {r['unit']} {r['reason']} runs {r['runs']}"
              + (" dry run" if r.get("dry_run") else "") for r in rows]
    return "\n".join(lines) + "\n"


def document(rows: list[dict[str, Any]]) -> dict[str, Any]:
    return {"schema_version": 1, "count": len(rows), "held": rows}
