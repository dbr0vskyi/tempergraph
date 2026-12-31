"""What the proposer is offered of the cluster's newest cause record (PBR-B2 to PBR-B5) and how its reply's
`CANDIDATE:` line is read (PBR-B6 to PBR-B8).

A recorded analysis becomes one scrubbed, `^`-marked file in a reading folder of the proposer's own; any other
state, or no record, becomes the sentence that no cause is recorded.
"""

from __future__ import annotations

import contextlib
import os
import re
from collections.abc import Mapping
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from tempergraph.improve.judgement_files import DATA_STATEMENT
from tempergraph.security.scrub import clip, scrub

CAUSE_FILE = "cause.md"


@dataclass(frozen=True)
class CauseOffer:
    """The proposer's cause input: prompt text, the folder to read (none when no file is offered), the analysis
    offered and its candidate count."""

    section: str
    folder: Path | None
    analysis_id: str | None
    candidates: int


def no_cause_sentence(state: str | None, cause: str | None = None) -> str:
    """PBR-B4, PBR-B11: the sentence that no cause is recorded, naming the newest record's state (`none` when no
    record); given the cluster's cause, it adds that a change is for that cause and for no other, or none."""
    text = f"\n## Recorded cause\nNote: no cause is recorded for this cluster (newest analysis: {state or 'none'}).\n"
    if cause:
        text += (f"A change is for this cluster's own cause, {_one(cause)}, and for no other cause, or none: "
                 "do not change anything for another symptom.\n")
    return text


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


def newest_record(root: Path, workflow: str, cl: Mapping[str, Any], reads: Any = None) -> dict[str, Any] | None:
    """CAN-B24: the newest analysis record under the cluster's id, its twin's id or the id the backlog lists it by."""
    from tempergraph.improve import analysis
    from tempergraph.improve import proposals as prp

    ids = {str(cl.get("cluster_id")), str(cl.get("twin_of"))} - {"None", ""}
    with contextlib.suppress(Exception):
        ids |= {str(c["cluster_id"]) for c in prp.clusters(root, workflow, reads=reads)
                if ids & {str(c["cluster_id"]), str(c.get("twin_of"))}}
    found = [r for i in sorted(ids) if (r := analysis.newest(root, workflow, i)) is not None]
    return max(found, key=lambda r: (str(r.get("at", "")), str(r["analysis_id"]))) if found else None


def cause_offer(root: Path, workflow: str, cl: Mapping[str, Any], folder: Path, reads: Any = None) -> CauseOffer:
    """PBR-B2 to PBR-B5: the section of the proposer's prompt and, for a recorded newest analysis, the cause file
    written in `folder` (0700, the file 0600)."""
    rec = newest_record(root, workflow, cl, reads)
    if rec is None or rec.get("state") != "recorded":
        return CauseOffer(no_cause_sentence(str(rec["state"]) if rec else None, cl.get("cause")), None, None, 0)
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
        return CauseOffer(no_cause_sentence(str(rec["state"]), cl.get("cause")), None, None, 0)
    aid = str(rec["analysis_id"])
    index = (f"{folder / CAUSE_FILE} analysis={aid} {n} candidates {len(text)} characters "
             f"{len(text.splitlines())} lines")
    section = (f"\n## Recorded cause\nThe cluster's newest analysis is recorded. Its cause file, which you may "
               f"open:\n- {index}\n{DATA_STATEMENT}\n"
               "End your reply with one line: `CANDIDATE: <n>`, n being the number of the candidate of the cause "
               "file you took, or `CANDIDATE: none: <reason>` when you took none.\n")
    return CauseOffer(section, folder.resolve(), aid, n)


# PBR-B8: the word in either letter case, behind markdown emphasis, a quote mark, a list mark or spaces
_CANDIDATE_LINE = re.compile(r"^[ \t>*_`#-]*candidate[*_`]*[ \t]*:(.*)$", re.I | re.M)
_EMPHASIS = "*_` \t"
_TWO_NUMBERS = re.compile(r"[0-9]+[ \t]*(?:,|/|&|\+|and|or)[ \t]*([0-9]+)", re.I)


@dataclass(frozen=True)
class CandidateSaid:
    """What a reply says of the candidate it took: `stated` is false when no line names one candidate of the record
    or `none`, or when the lines name different ones (PBR-B7)."""

    stated: bool
    number: int | None = None
    reason: str | None = None


def read_candidate(text: str, candidates: int) -> CandidateSaid:
    """PBR-B6 to PBR-B8: the candidate a reply names, read from every `CANDIDATE:` line, tolerant of form and never
    of meaning: one number of the record's candidates, or `none` with its reason; anything else is unstated."""
    numbers: set[int] = set()
    reasons: list[str] = []
    for rest in _CANDIDATE_LINE.findall(text):
        said = rest.strip(_EMPHASIS)
        if (none := re.match(r"none\b[ \t:.,;*_`-]*(.*)$", said, re.I)) is not None:
            reasons.append(none.group(1).strip(_EMPHASIS))
        elif (num := re.match(r"#?([0-9]{1,6})(?![0-9])", said)) is not None:
            numbers.add(int(num.group(1)))
            if (two := _TWO_NUMBERS.match(said.lstrip("#"))) is not None:
                numbers.add(int(two.group(1)))
    if len(numbers) == 1 and not reasons:
        n = next(iter(numbers))
        return CandidateSaid(1 <= n <= candidates, n if 1 <= n <= candidates else None)
    if reasons and not numbers:
        return CandidateSaid(True, None, clip(scrub(reasons[-1]), 300))
    return CandidateSaid(False)
