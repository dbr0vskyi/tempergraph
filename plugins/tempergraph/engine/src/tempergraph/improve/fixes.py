"""The fix record of a filed finding and the listing of filed findings (FFR-B1 to FFR-B15).

A person or an agent records a fix for a fingerprint with `improve fix`: one line of `improve/fixes.jsonl` in the state
root, holding ids, a time, a commit and a version, never a text. `improve filed` joins the loop logs, the findings, the
run logs and these records per fingerprint. Reading builds no code host, calls no model and writes nothing; only
`record` writes. A file that cannot be read is skipped, as `held.py` does.
"""

from __future__ import annotations

import json
import re
from collections.abc import Iterable, Mapping, Sequence
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

from tempergraph.improve.held import _lines, _when
from tempergraph.improve.loop_reads import Reads
from tempergraph.improve.record import read_findings

STORE = "improve/fixes.jsonl"
LOCK = "improve/fixes.lock"
KIND = "fix_recorded"
STATES = ("no_fix_recorded", "fix_recorded", "seen_again_after_fix")

_COMMIT = re.compile(r"[0-9a-f]{40}|[0-9a-f]{64}")
_VERSION = re.compile(r"\d+\.\d+\.\d+(\+[0-9a-f]{12})?")


class FixRefused(ValueError):
    """A refusal that names an option or says that no finding holds the fingerprint, never a value."""


def validate(commit: str | None, version: str | None) -> None:
    """FFR-B3: a fix names a full commit id, a workflow version or both."""
    if commit is None and version is None:
        raise FixRefused("improve fix needs --commit or --version")
    if commit is not None and not _COMMIT.fullmatch(commit):
        raise FixRefused("--commit is not a full commit id (40 or 64 lowercase hexadecimal digits)")
    if version is not None and not _VERSION.fullmatch(version):
        raise FixRefused("--version is not a workflow version (N.N.N, or N.N.N+ and 12 lowercase hexadecimal digits)")


def _findings(root: Path, reads: Reads | None = None) -> list[tuple[str, str, dict[str, Any]]]:
    """Every finding of the state root with the workflow folder and the task folder that hold it."""
    out: list[tuple[str, str, dict[str, Any]]] = []
    if reads is not None:
        for name in reads.workflows():
            for thread in reads.threads(name):
                out += [(name, thread, f) for f in reads.findings(name, thread)]
        return out
    base = root / "runs"
    for wf in sorted(base.glob("*")) if base.is_dir() else []:
        for task in sorted(wf.glob("*")) if wf.is_dir() else []:
            if task.is_dir():
                out += [(wf.name, task.name, f) for f in read_findings(root, wf.name, task.name)]
    return out


def workflow_of(root: Path, fingerprint: str) -> str | None:
    """FFR-B1, FFR-B4: the workflow of the earliest finding that holds the fingerprint (then the workflow name), the
    `workflow` member of the finding, else the name of the run folder; None when no finding holds it."""
    best: tuple[datetime, str] | None = None
    for folder, _task, f in _findings(root):
        if f.get("fingerprint") != fingerprint:
            continue
        at = _when(f.get("at")) or datetime.max.replace(tzinfo=UTC)
        cand = (at, str(f.get("workflow") or folder))
        if best is None or cand < best:
            best = cand
    return best[1] if best else None


def _stored(root: Path) -> list[dict[str, Any]]:
    return [r for r in _lines(root / STORE) if r.get("kind") == KIND and r.get("fingerprint")
            and _when(r.get("recorded_at")) is not None]


def record(root: Path, fingerprint: str, commit: str | None, version: str | None, now: datetime
           ) -> tuple[dict[str, Any], bool]:
    """FFR-B1, FFR-B5: appends one fix record under a lock, unless a record of the fingerprint already names the same
    commit and version; returns the record that names the fix and whether this call added it."""
    from tempergraph.durability.lock import exclusive

    workflow = workflow_of(root, fingerprint)
    if workflow is None:
        raise FixRefused("no finding of the state root holds that fingerprint")
    with exclusive(root / LOCK):
        for r in _stored(root):
            if r.get("fingerprint") == fingerprint and r.get("commit") == commit and r.get("version") == version:
                return r, False
        row = {"kind": KIND, "schema_version": 1, "workflow": workflow, "fingerprint": fingerprint,
               "recorded_at": now.astimezone(UTC).isoformat(timespec="seconds"), "commit": commit, "version": version}
        path = root / STORE
        path.parent.mkdir(parents=True, exist_ok=True)
        torn = path.is_file() and path.stat().st_size > 0 and not path.read_bytes().endswith(b"\n")
        with path.open("a", encoding="utf-8") as fh:  # a torn last line (a crash mid-write) must not swallow this one
            fh.write(("\n" if torn else "") + json.dumps(row) + "\n")
    return row, True


def _issue(row: Mapping[str, Any]) -> dict[str, Any]:
    url = str(row.get("url") or "")
    m = re.search(r"/issues/(\d+)\s*$", url)
    repo = row.get("repo")
    if not repo:
        m2 = re.search(r"[^/]+/([^/]+/[^/]+)/issues/\d+", url)
        repo = m2.group(1) if m2 else None
    return {"repo": repo, "number": int(m.group(1)) if m else None}


def _ended(root: Path, workflow: str, reads: Reads | None = None) -> dict[str, datetime]:
    """PRO-B12: the real runs of the workflow, each with the time of its last `run_exit`; read once per workflow."""
    from tempergraph.improve import promotion
    from tempergraph.observe import report
    from tempergraph.run.events import records as read_records

    out: dict[str, datetime] = {}
    base = root / "runs" / workflow
    if reads is not None:
        logs = [base / task / "run.jsonl" for task in reads.threads(workflow) if (base / task / "run.jsonl").exists()]
    else:
        logs = sorted(base.glob("*/run.jsonl")) if base.is_dir() else []
    for log in logs:
        try:
            recs = reads.run_records(workflow, log.parent.name) if reads is not None else list(read_records(log))
            t = report.fold(recs, log.parent)
        except OSError:
            continue
        if t is None or not promotion.real_run(recs, t):
            continue
        at = next((_when(r.get("ts")) for r in reversed(recs) if r.get("kind") == "run_exit"), None)
        if at is not None:
            out[log.parent.name] = at
    return out


def filed(root: Path, now: datetime | None = None, reads: Reads | None = None) -> list[dict[str, Any]]:
    """FFR-B7 to FFR-B12: one record per fingerprint with an `issue_filed` row, the latest first filed first. With a
    holder the loop logs, findings and run logs come from it, each opened once for its call (IMD-B32)."""
    issues: dict[str, tuple[datetime, str, dict[str, Any], str]] = {}  # fingerprint -> earliest row
    logs: list[tuple[str, Iterable[dict[str, Any]]]]
    if reads is not None:
        logs = [(wf, rows) for wf, _task, rows in reads.all_loop_logs()]
    else:
        logs = [(log.parent.parent.name, _lines(log)) for log in sorted((root / "runs").glob("*/*/loop.jsonl"))]
    for folder_name, rows_of_log in logs:
        for r in rows_of_log:
            at, fingerprint = _when(r.get("ts")), str(r.get("fingerprint") or "")
            if r.get("kind") != "issue_filed" or at is None or not fingerprint:
                continue
            if fingerprint not in issues or at < issues[fingerprint][0]:
                issues[fingerprint] = (at, str(r.get("ts")), r, folder_name)
    if not issues:
        return []
    found: dict[str, list[tuple[str, str, str, Any, str]]] = {}  # fingerprint -> (workflow, folder, task, at, thread)
    for folder, task, f in _findings(root, reads):
        fingerprint = str(f.get("fingerprint") or "")
        if fingerprint in issues and f.get("class") != "designed":
            found.setdefault(fingerprint, []).append((str(f.get("workflow") or folder), folder, task, f.get("at"),
                                                      str(f.get("thread") or f"{folder}/{task}")))
    fixes: dict[str, dict[str, Any]] = {}
    for r in _stored(root):  # the record written last is the fix (FFR-B6)
        fixes[str(r["fingerprint"])] = r
    ends: dict[str, dict[str, datetime]] = {}
    rows: list[dict[str, Any]] = []
    for fingerprint, (_when_filed, first_filed, row, folder_of_issue) in issues.items():
        mine = found.get(fingerprint, [])
        first = min(mine, key=lambda s: (_when(s[3]) or datetime.max.replace(tzinfo=UTC), s[0]), default=None)
        workflow = first[0] if first else folder_of_issue
        mine = [s for s in mine if s[0] == workflow]
        seen = [(t, str(s[3])) for s in mine if (t := _when(s[3])) is not None]
        rec: dict[str, Any] = {
            "workflow": workflow, "fingerprint": fingerprint, "issue": _issue(row),
            "first_seen": min(seen, key=lambda p: p[0])[1] if seen else None,
            "first_filed": first_filed, "sightings": len(mine), "threads": len({s[4] for s in mine}),
            "state": "no_fix_recorded", "fix": None, "runs_since": None, "sightings_since": None,
            "threads_since": None}
        fix = fixes.get(fingerprint)
        if fix is not None:
            since = _when(fix["recorded_at"])
            assert since is not None
            real = ends.setdefault(workflow, _ended(root, workflow, reads))
            after = [s for s in mine if s[2] in real and (t := _when(s[3])) is not None and t > since]
            rec.update(fix={"recorded_at": fix["recorded_at"], "commit": fix.get("commit"),
                            "version": fix.get("version")},
                       runs_since=sum(1 for t in real.values() if t > since), sightings_since=len(after),
                       threads_since=len({s[4] for s in after}),
                       state="seen_again_after_fix" if after else "fix_recorded")
        rows.append(rec)
    rows.sort(key=lambda r: r["fingerprint"])
    rows.sort(key=lambda r: _when(r["first_filed"]) or datetime.min.replace(tzinfo=UTC), reverse=True)
    return rows


def text(rows: Sequence[Mapping[str, Any]]) -> str:
    lines = [f"{len(rows)} filed"]
    for r in rows:
        i = r["issue"]
        line = (f"{r['workflow']} {r['fingerprint']} issue {i['repo'] or '-'}#{i['number'] or '-'} "
                f"first seen {r['first_seen'] or '-'} first filed {r['first_filed']} sightings {r['sightings']} "
                f"threads {r['threads']} {r['state']}")
        if r["fix"] is not None:
            line += f" runs since {r['runs_since']}" if r["runs_since"] else " no run since"
            line += f" sightings since {r['sightings_since']} threads since {r['threads_since']}"
        lines.append(line)
    return "\n".join(lines) + "\n"


def document(rows: Sequence[Mapping[str, Any]]) -> dict[str, Any]:
    return {"schema_version": 1, "count": len(rows), "filed": list(rows)}
