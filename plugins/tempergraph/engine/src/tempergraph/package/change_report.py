"""The report of what changed in a registered package between the state the registry saw before and the one it sees now
(WCR-B1 to WCR-B4, UPD-B25 to UPD-B27, WUP-B22).

One function reads a registry entry and the files of the entry's `path`: the change-note entries of
`changes/<version>.json` above `previous.version` up to `version`, oldest first, and the outcome revision notes of
`outcome.json` above `previous.outcome_revision` up to `outcome_revision`. Read-only, model-free, never raises.
"""

from __future__ import annotations

import json
from collections.abc import Mapping
from pathlib import Path
from typing import Any

from tempergraph.package.changelog import releases, semver


def _empty(version: Any) -> dict[str, Any]:
    return {"previous_version": None, "version": version, "entries": [], "revisions": [], "missing": [],
            "reason": None}


def _int(value: Any) -> int | None:
    try:
        return None if value is None else int(value)
    except (TypeError, ValueError):
        return None


def _entries(root: Path, lo: tuple[int, int, int], hi: tuple[int, int, int], version: str,
             missing: list[str]) -> list[dict[str, Any]]:
    out: list[dict[str, Any]] = []
    seen_hi = False
    for v, path in releases(root / "changes"):
        if not (lo < v <= hi):
            continue
        seen_hi = seen_hi or v == hi
        try:
            doc = json.loads(path.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            missing.append(f"changes/{path.name}")
            continue
        for e in doc.get("entries") or [] if isinstance(doc, Mapping) else []:
            if isinstance(e, Mapping) and e.get("id"):
                out.append({"version": path.stem, "id": str(e["id"]), "kind": e.get("kind"),
                            "breaking": bool(e.get("breaking")), "subject": e.get("subject")})
    if not seen_hi:
        missing.append(f"changes/{version}.json")
    return out


def _revisions(root: Path, lo: int | None, hi: int | None) -> list[dict[str, Any]]:
    if lo is None or hi is None:
        return []
    try:
        doc = json.loads((root / "outcome.json").read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return []
    rows = []
    for r in doc.get("revisions") or [] if isinstance(doc, Mapping) else []:
        n = _int(r.get("revision")) if isinstance(r, Mapping) else None
        if n is not None and lo < n <= hi:
            rows.append({"revision": n, "at": r.get("at"), "origin": r.get("origin"), "note": r.get("note")})
    return sorted(rows, key=lambda r: r["revision"])


def count(report: Mapping[str, Any]) -> int:
    """The number of change-note entries of a report; revision notes are not counted."""
    return len(report.get("entries") or [])


_REASONS = {"version-not-moved": "the version did not move", "version-lowered": "the version went down"}


def lines(report: Mapping[str, Any]) -> list[str]:
    """WCR-B6: the text form of a report; no lines when the entry has no previous version."""
    if not report.get("previous_version"):
        return []
    out = [f"{report['previous_version']} -> {report.get('version')}"]
    for e in report.get("entries") or []:
        out.append(f"  {e['id']} {e['kind']} {'breaking' if e['breaking'] else 'not breaking'}: {e['subject']}")
    for r in report.get("revisions") or []:
        out.append(f"  revision {r['revision']}: {r['note']}")
    for m in report.get("missing") or []:
        out.append(f"  missing: {m}")
    if report.get("reason") in _REASONS:
        out.append(f"  no change notes are listed because {_REASONS[report['reason']]}")
    return out


def build(entry: Mapping[str, Any]) -> dict[str, Any]:
    """WCR-B1 to WCR-B4: the report of one registry entry; the empty form when it holds no `previous`."""
    version = entry.get("version")
    prev = entry.get("previous")
    if not isinstance(prev, Mapping) or not prev.get("version"):
        return _empty(version)
    rep = _empty(version)
    rep["previous_version"] = prev["version"]
    try:
        lo, hi = semver(str(prev["version"])), semver(str(version))
    except ValueError:
        return rep
    if hi == lo:
        rep["reason"] = "version-not-moved"
        return rep
    if lo > hi:
        rep["reason"] = "version-lowered"
        return rep
    try:
        root = Path(str(entry.get("path") or ""))
        rep["entries"] = _entries(root, lo, hi, str(version), rep["missing"])
        rep["revisions"] = _revisions(root, _int(prev.get("outcome_revision")), _int(entry.get("outcome_revision")))
    except (OSError, ValueError):
        pass
    return rep
