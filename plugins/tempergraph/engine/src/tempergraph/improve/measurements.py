"""What a live measurement keeps in the state root (LVM-B2, LVM-B3, LVM-B4).

`evals/kept/judge/<measurement_id>/` holds one scoring or seed grading: `measurement.json`, written before the first
session, and `<n>.json` for each judge session, written when it ends. Folders are 0700 and files 0600, the judge's
text is scrubbed, and nothing here is ever written into a package.
"""

from __future__ import annotations

import json
import os
import time
import uuid
from collections.abc import Mapping, Sequence
from pathlib import Path
from typing import Any

from tempergraph.docs import write_json
from tempergraph.improve.calibration import PASS
from tempergraph.security.scrub import scrub
from tempergraph.store.layout import ensure_state_root

JUDGE = ("evals", "kept", "judge")


def _private(root: Path, *parts: str) -> Path:
    """The folder `parts` under the state root, each level owner-only."""
    path = ensure_state_root(root)
    for part in parts:
        path = path / part
        path.mkdir(exist_ok=True, mode=0o700)
        os.chmod(path, 0o700)
    return path


class JudgeKeeper:
    """Keeps the judge sessions of one scoring (`score`) or seed grading (`seeds`): `start` once, with each gate
    and risk level to be graded, then one call for each session before the next one starts."""

    def __init__(self, root: Path, source: str, workflow: str) -> None:
        self.root, self.source, self.workflow = root, source, workflow
        self.folder: Path | None = None
        self.kept = 0

    def start(self, gates: Sequence[tuple[str, str | None]]) -> None:
        self.folder = _private(self.root, *JUDGE, uuid.uuid4().hex[:16])
        self.kept = 0
        write_json(self.folder / "measurement.json",
                   {"schema_version": 1, "source": self.source, "workflow": self.workflow,
                    "gates": [list(g) for g in gates], "started_ns": time.time_ns()})

    def __call__(self, session: Mapping[str, Any]) -> None:
        assert self.folder is not None, "start() comes before the first session"
        self.kept += 1
        words = {cid: {k: scrub(str(v)) for k, v in row.items()} for cid, row in session["criteria"].items()}
        write_json(self.folder / f"{self.kept}.json",
                   {"schema_version": 1, **session, "criteria": words,
                    "remarks": [scrub(str(r)) for r in session["remarks"]]})


def _doc(path: Path) -> dict[str, Any] | None:
    try:
        doc = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return None
    return doc if isinstance(doc, dict) else None


def _latest(root: Path, workflow: str, gate: str) -> list[tuple[str, str | None, Path]]:
    """(source, level, folder) of the latest scoring of each level and of the latest seed grading of the gate."""
    best: dict[tuple[str, str | None], tuple[int, Path]] = {}
    for path in root.joinpath(*JUDGE).glob("*/measurement.json"):
        m = _doc(path)
        if m is None or m.get("workflow") != workflow:
            continue
        for name, level in m.get("gates") or []:
            key = (str(m.get("source")), level if m.get("source") == "score" else None)
            at = int(m.get("started_ns") or 0)
            if name == gate and (key not in best or at > best[key][0]):
                best[key] = (at, path.parent)
    return [(source, level, folder) for (source, level), (_, folder) in sorted(best.items(), key=str)]


def _expected_instead(variant: str, criterion: str, label: str | None, got: str, removed_for: str | None
                      ) -> str | None:
    """What the variant expects (JCL-B13) where `got` is otherwise, else None."""
    if variant == "out_of_reach" and criterion == removed_for:
        return None if got in ("UNVERIFIABLE", "N/A") else "UNVERIFIABLE or N/A"
    if label is None:
        return None
    if variant in ("base", "reordered"):  # the status itself; the other variants compare pass with fail
        return label if got != label else None
    return label if (got in PASS) != (label in PASS) else None


def graded_otherwise(root: Path, workflow: str, gate: str) -> tuple[bool, list[dict[str, Any]]]:
    """LVM-B4: whether anything is kept for the gate, and each pair of the latest gradings graded otherwise."""
    found = _latest(root, workflow, gate)
    pairs: list[dict[str, Any]] = []
    for source, level, folder in found:
        numbered = sorted((p for p in folder.glob("*.json") if p.stem.isdigit()), key=lambda p: int(p.stem))
        for s in (d for d in map(_doc, numbered) if d is not None):
            if s.get("gate") != gate or (source == "score" and s.get("level") != level):
                continue
            labels, removed = dict(s.get("expected") or {}), s.get("removed_for")
            for cid, got in (s.get("statuses") or {}).items():
                want = _expected_instead(str(s.get("variant")), cid, labels.get(cid), str(got), removed)
                if want is None:
                    continue
                words = (s.get("criteria") or {}).get(cid) or {}
                pairs.append({"source": source, "level": s.get("level"), "case": s.get("case"),
                              "split": s.get("split"), "round": s.get("round"), "variant": s.get("variant"),
                              "criterion": cid, "expected": want, "given": got,
                              "evidence": words.get("evidence", ""), "place": words.get("place", ""),
                              "fix": words.get("fix", ""), "confidence": s.get("confidence"),
                              "remarks": s.get("remarks") or [], "unread": s.get("unread")})
    return bool(found), pairs
