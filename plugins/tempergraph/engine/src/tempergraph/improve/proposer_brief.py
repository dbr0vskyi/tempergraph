"""What the proposer is offered of the cluster's newest cause record (PBR-B2 to PBR-B5).

A recorded analysis becomes one scrubbed, `^`-marked file in a reading folder of the proposer's own; any other
state, or no record, becomes the sentence that no cause is recorded.
"""

from __future__ import annotations

import contextlib
import os
from collections.abc import Mapping
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from tempergraph.improve.judgement_files import DATA_STATEMENT
from tempergraph.security.scrub import scrub

CAUSE_FILE = "cause.md"


@dataclass(frozen=True)
class CauseOffer:
    """The proposer's cause input: prompt text, the folder to read (none when no file is offered), the analysis
    offered and its candidate count."""

    section: str
    folder: Path | None
    analysis_id: str | None
    candidates: int


def no_cause_sentence(state: str | None) -> str:
    """PBR-B4: the sentence that no cause is recorded, naming the newest record's state (`none` when no record)."""
    return f"\n## Recorded cause\nNote: no cause is recorded for this cluster (newest analysis: {state or 'none'}).\n"


def _one(value: Any) -> str:
    return scrub(" ".join(str(value).split())) or "not recorded"


def _lines(rec: Mapping[str, Any]) -> list[str]:
    out = [f"cause: {_one(rec.get('cause'))}", f"place: {_one(rec.get('place'))}",
           f"class: {_one(rec.get('remedy_class'))}", f"confidence: {_one(rec.get('confidence'))}"]
    subs = [s for s in rec.get("sub_causes") or () if isinstance(s, Mapping)]
    if not subs:
        out.append("sub-causes: no sub-cause is recorded")
    for i, s in enumerate(subs, 1):
        out += [f"sub-cause {i}: {_one(s.get('cause'))}", f"  place: {_one(s.get('place'))}",
                f"  class: {_one(s.get('remedy_class'))}", f"  share: {_one(s.get('share'))}%"]
    for i, c in enumerate(rec.get("candidates") or (), 1):
        c = c if isinstance(c, Mapping) else {}
        out += [f"candidate {i}:", f"  files: {_one(', '.join(str(f) for f in c.get('files') or ()) or 'none')}",
                f"  change: {_one(c.get('change'))}", f"  test: {_one(c.get('test'))}"]
    return ["^ " + line for line in out]


def newest_record(root: Path, workflow: str, cl: Mapping[str, Any]) -> dict[str, Any] | None:
    """CAN-B24: the newest analysis record under the cluster's id, its twin's id or the id the backlog lists it by."""
    from tempergraph.improve import analysis
    from tempergraph.improve import proposals as prp

    ids = {str(cl.get("cluster_id")), str(cl.get("twin_of"))} - {"None", ""}
    with contextlib.suppress(Exception):
        ids |= {str(c["cluster_id"]) for c in prp.clusters(root, workflow)
                if ids & {str(c["cluster_id"]), str(c.get("twin_of"))}}
    found = [r for i in sorted(ids) if (r := analysis.newest(root, workflow, i)) is not None]
    return max(found, key=lambda r: (str(r.get("at", "")), str(r["analysis_id"]))) if found else None


def cause_offer(root: Path, workflow: str, cl: Mapping[str, Any], folder: Path) -> CauseOffer:
    """PBR-B2 to PBR-B5: the section of the proposer's prompt and, for a recorded newest analysis, the cause file
    written in `folder` (0700, the file 0600)."""
    rec = newest_record(root, workflow, cl)
    if rec is None or rec.get("state") != "recorded":
        return CauseOffer(no_cause_sentence(str(rec["state"]) if rec else None), None, None, 0)
    text = "\n".join(_lines(rec)) + "\n"
    n = len(rec.get("candidates") or ())
    try:
        folder.mkdir(parents=True, exist_ok=True, mode=0o700)
        target = folder / CAUSE_FILE
        fd = os.open(target, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600)
        with os.fdopen(fd, "w") as fh:
            fh.write(text)
        target.chmod(0o600)
    except OSError:
        return CauseOffer(no_cause_sentence(str(rec["state"])), None, None, 0)
    aid = str(rec["analysis_id"])
    index = (f"{folder / CAUSE_FILE} analysis={aid} {n} candidates {len(text)} characters "
             f"{len(text.splitlines())} lines")
    section = (f"\n## Recorded cause\nThe cluster's newest analysis is recorded. Its cause file, which you may "
               f"open:\n- {index}\n{DATA_STATEMENT}\n"
               "End your reply with one line: `CANDIDATE: <n>`, n being the number of the candidate of the cause "
               "file you took, or `CANDIDATE: none: <reason>` when you took none.\n")
    return CauseOffer(section, folder.resolve(), aid, n)
