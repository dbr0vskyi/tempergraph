"""What a mute holds back (MUT-B1 to MUT-B4; task dc1).

A filing keeps one sighting for each report and muting cause it holds back, in `improve/muted-sightings.jsonl` of the
state root: ids, words and times only, never the text of a run. `listing` groups them into the running mutes, with
their counts and workflow versions; `improve mutes` and `report --loop` print the rows. Read-only and model-free; no
code host is asked.
"""

from __future__ import annotations

import json
import re
from collections.abc import Mapping, Sequence
from datetime import UTC, datetime, timedelta
from pathlib import Path
from typing import Any

from tempergraph.improve import params

FILE = Path("improve") / "muted-sightings.jsonl"
NOT_RECORDED = "not recorded"


def _when(value: Any) -> datetime | None:
    try:
        at = datetime.fromisoformat(str(value or "").replace("Z", "+00:00"))
    except ValueError:
        return None
    return at if at.tzinfo else at.replace(tzinfo=UTC)


def issue_number(url: Any) -> int | None:
    m = re.search(r"/issues/(\d+)/?$", str(url or ""))
    return int(m.group(1)) if m else None


def keep(root: Path, rows: Sequence[Mapping[str, Any]]) -> None:
    """MUT-B1: append the sightings of one filing; a row with no issue number or close time is not a mute's."""
    good = [dict(r) for r in rows if isinstance(r.get("issue"), int) and r.get("closed_at")]
    if not good:
        return
    path = root / FILE
    path.parent.mkdir(parents=True, exist_ok=True, mode=0o700)
    with open(path, "a", encoding="utf-8") as fh:
        for r in good:
            fh.write(json.dumps(r) + "\n")


def _read(root: Path) -> list[dict[str, Any]]:
    try:
        lines = (root / FILE).read_text(encoding="utf-8").splitlines()
    except OSError:
        return []
    out = []
    for ln in lines:
        try:
            r = json.loads(ln)
        except ValueError:
            continue
        if isinstance(r, dict):
            out.append(r)
    return out


def _versions_before(root: Path, workflow: str, close: datetime) -> set[str]:
    """MUT-B4: the versions of the workflow that a finding recorded before `close` holds."""
    from tempergraph.improve.record import read_findings

    base = root / "runs" / workflow
    seen: set[str] = set()
    for d in sorted(base.iterdir()) if base.is_dir() else ():
        for f in read_findings(root, workflow, d.name):
            at = _when(f.get("at"))
            if at is not None and at < close and f.get("workflow_version"):
                seen.add(str(f["workflow_version"]))
    return seen


def listing(root: Path, now: datetime | None = None, reads: Any = None) -> list[dict[str, Any]]:
    """MUT-B2, MUT-B4: each muted cause that the machine holds a sighting of and whose mute still runs (`mute.days`
    from the close), oldest close first."""
    now = now or datetime.now(UTC)
    days = timedelta(days=float(params.value("mute.days")))
    groups: dict[tuple[str, str, str, int, str], list[dict[str, Any]]] = {}
    for s in _read(root):
        close = _when(s.get("closed_at"))
        if close is None or now - close >= days or not isinstance(s.get("issue"), int):
            continue
        groups.setdefault((str(s.get("workflow") or ""), str(s.get("cause_key") or ""), str(s.get("repo") or ""),
                           int(s["issue"]), str(s["closed_at"])), []).append(s)
    cache: dict[tuple[str, str], set[str]] = {}
    rows = []
    for (workflow, cause, repo, issue, closed), ss in groups.items():
        versions = sorted({str(s["workflow_version"]) for s in ss if s.get("workflow_version")})
        if (workflow, closed) not in cache:
            close = _when(closed)
            cache[workflow, closed] = _versions_before(root, workflow, close) if close and workflow else set()
        newer = next((v for v in versions if v not in cache[workflow, closed]), None) if workflow else None
        rows.append({"workflow": workflow, "cause_key": cause, "repo": repo, "issue": issue,
                     "url": next((s["url"] for s in ss if s.get("url")), None), "since": closed,
                     "sightings": len(ss), "versions": versions, "newer_version": newer})
    rows += _logged(root, now, days, {(str(r["repo"]), int(str(r["issue"]))) for r in rows}, reads)
    return sorted(rows, key=lambda r: (str(r["since"]), str(r["cause_key"]), str(r["repo"])))


def _logged(root: Path, now: datetime, days: timedelta, known: set[tuple[str, int]], reads: Any = None
            ) -> list[dict[str, Any]]:
    """MUT-B5: a mute that only the loop logs of the machine know, from before the sightings were kept: its issue, the
    findings its `muted` records of the last `mute.days` held back, and `not recorded` for the close time and the
    versions. A mute that no sighting and no record of the machine names is known to the code host alone."""
    from tempergraph.improve.loop_reads import Reads

    found: dict[tuple[str, str, str, int], dict[str, Any]] = {}
    try:
        logs = (reads or Reads(root)).all_loop_logs()
    except OSError:
        return []
    for workflow, _task, records in logs:
        for r in records:
            at, number = _when(r.get("ts")), issue_number(r.get("url"))
            m = re.search(r"github\.com/([^/]+/[^/]+)/issues/", str(r.get("url") or ""))
            if r.get("op") != "muted" or at is None or now - at >= days or number is None or m is None \
                    or (m.group(1), number) in known:
                continue
            row = found.setdefault((workflow, str(r.get("cause_key") or ""), m.group(1), number), {
                "workflow": workflow, "cause_key": str(r.get("cause_key") or ""), "repo": m.group(1), "issue": number,
                "url": str(r["url"]), "since": NOT_RECORDED, "sightings": 0, "versions": [], "newer_version": None})
            row["sightings"] += 1
    return list(found.values())


def for_workflow(rows: Sequence[Mapping[str, Any]], workflow: str) -> list[dict[str, Any]]:
    return [dict(r) for r in rows if r.get("workflow") == workflow]


def document(rows: Sequence[Mapping[str, Any]]) -> dict[str, Any]:
    return {"schema_version": 1, "mutes": [dict(r) for r in rows], "params": [params.PARAMS["mute.days"].to_json()]}


def line(r: Mapping[str, Any]) -> str:
    return (f"mute {r['cause_key']} {r['repo']}#{r['issue']} closed {r['since']}: {r['sightings']} held back, versions "
            + (", ".join(r["versions"]) or "not recorded")
            + (f", seen in version {r['newer_version']} newer than the close" if r.get("newer_version") else ""))


def text(rows: Sequence[Mapping[str, Any]]) -> str:
    if not rows:
        return "no running mute holds a sighting\n"
    return "".join(f"{r['workflow'] or '-'}: {line(r)}\n" for r in rows)
