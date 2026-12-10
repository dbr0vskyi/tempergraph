"""The judge prompt, the judgement block and verdict derivation (JDG-B11, JDG-B12, JDG-B13; SSN-B8, SSN-B9, SSN-B10; OVR-B6).

The engine derives the verdict by rule from the grades; a verdict the judge writes is ignored, and so is its
`gap` flag (JDG-B26). A judging failure never passes.
"""

from __future__ import annotations

import json
import re
from collections.abc import Mapping, Sequence
from dataclasses import dataclass, field
from typing import Any

from tempergraph.contracts import CheckResult, Criterion, CriterionFinding, GateSpec, Judgement, Verdict
from tempergraph.security.scrub import head_tail

REQUEST_LIMIT = 32_000
ACCOUNT_LIMIT = 8_000
REASK_TAIL = 8_000
STATUSES = frozenset({"MET", "PARTIAL", "UNMET", "N/A", "UNVERIFIABLE"})
OWNERS = frozenset({"step", "earlier", "criterion", "unknown"})
MAX_REMARKS = 10
REMARK_CHARS = 300
_FENCE = re.compile(r"```(?:json)?\s*\n(.*?)\n```", re.S)

ENGINE_BRIEF = (
    "You are an independent reviewer. Grade the work below against each numbered criterion. Read the files "
    "yourself with the read-only tools you have; the step's own account is a claim to verify, not a fact. "
    "You cannot change anything. Use only the tools you were given: a call to any other tool, a shell or git "
    "included, voids the whole review. Report one finding per criterion, each graded on its own: what you "
    "could not confirm for one criterion does not lower another.")
CHECK_EVIDENCE = ("Check evidence (the engine ran the workflow's deterministic check after the step; it is not "
                  "the step's claim. Take what it lists as given, and do not count it as out of reach):")
MECHANICAL_SENTENCE = "The deterministic check verified this criterion; take its evidence as given."
NOT_DECIDED_SENTENCE = ("The check could not decide this criterion ({reason}). That is neither a pass nor a failure: "
                        "grade it yourself from what you read.")
NOT_DECIDED_SECTION = ("## What the check could not decide\nThe deterministic check answered \"not decided\": "
                       "neither a pass nor a failure. Its reason: {reason}\nGrade the criteria it concerns from what "
                       "you read yourself.")
OUT_OF_REACH = ("You cannot read {key} with your tools. Report UNVERIFIABLE for criteria that depend on it; "
                "do not accept the step's word for it.")
ANSWER_FORMAT = """## How to answer
End your answer with one fenced JSON block:
```json
{"criteria": [{"n": 1, "id": "<id or null>", "status": "MET|PARTIAL|UNMET|N/A|UNVERIFIABLE",
  "evidence": "<what you saw, with file and line>", "place": "<where>", "fix": "<one line>",
  "owner": "step", "defect_in": null, "no_change": false, "unread": false}],
 "gap": false, "gap_unread": false, "confidence": 0.0, "summary": "<one line>", "remarks": []}
```
Confidence: 1.0 you checked every criterion directly; 0.75 most, with small gaps; 0.5 several criteria rest on
indirect evidence; 0.25 you could check little.
Grade UNVERIFIABLE a criterion whose grade rests on something your tools cannot reach.
Set `gap` true when anything you needed was out of reach, and say in `summary` what was out of reach.
`gap` decides no verdict: the grades alone do, and `gap` is kept for the person who reads the run.
Use `defect_in` with an earlier artifact key when the defect is in that earlier output. Use `no_change` when the
step's own output cannot fix it (a missing source, a person's decision, an outside system).
Set `unread` true on a PARTIAL or UNVERIFIABLE grade, and `gap_unread` true beside `gap`, when the grade or the gap
rests on a place your own tools can open and you did not open it. Give the path and lines to open in that
finding's `fix` (in `summary` for a gap no finding carries). Never mark a place that is out of reach for your tools.
On a PARTIAL or UNMET grade, set `owner` to whose the defect is: `step` (this step's artifact; `place` names where in
it), `earlier` (an earlier unit's artifact, named in `defect_in`), `criterion` (the criterion itself as written cannot
be met), or `unknown` when you cannot tell. A grade you cannot place in this step's artifact never retries the step.
Put a point that no criterion requires (an option, a suggestion, a style preference) in `remarks`, one line each,
never in a criterion's grade: remarks never block and are passed on as notes.
This line is an example and not valid JSON: {criteria: [n: 1, status: MET]}"""


CLAIM_CRITERION_ID = "upstream-claim"
COUNCIL_DISSENT_ID = "council-dissent"


def council_inputs(values: Mapping[str, Any]) -> tuple[dict[str, str], dict[str, str]]:
    """CNL-B4: what a council's judge is given. The subject is `decision` alone, and `positions` (each member's final
    answer and its rounds, under labels) is among its references. Returns the subject and the references to add."""
    return ({"decision": str(values.get("decision", ""))}, {"positions": str(values.get("positions", ""))})


def council_dissent_blocker(unit: str) -> dict[str, str]:
    """CNL-B12: the blocker of the built-in, retryable check that a `synthesize` chair's answer names the dissent when
    the members' final positions differ."""
    return {"criterion": COUNCIL_DISSENT_ID, "place": unit,
            "problem": "the chair's answer names no dissent although the members' final positions differ",
            "fix": "name where the members still disagree in the dissent of the answer block"}


def claim_criterion(target: str, defect: str) -> Criterion:
    """The one criterion a step's upstream claim is judged against (BUD-B10): MET confirms the claim."""
    return Criterion(
        id=CLAIM_CRITERION_ID, no_change_policy="retry",
        text=(f"The step claims a defect in the output of the earlier unit `{target}` that it cannot work around. "
              f"The claim, to verify and not to trust: {head_tail(defect, 1000)}"),
        check_method=(f"Read the output of `{target}` listed under What to grade. MET only when the defect is there "
                      f"as claimed and the claiming step could not do its work without `{target}` changing its "
                      f"output; UNMET when the defect is absent or the step could have worked around it; "
                      f"UNVERIFIABLE when you cannot read what the claim is about."))


@dataclass(frozen=True, kw_only=True)
class JudgeInputs:
    gate: GateSpec
    stance: str
    brief: str
    request: str
    references: Mapping[str, str] = field(default_factory=dict)  # key -> pointer or value
    subject: Mapping[str, str] = field(default_factory=dict)
    out_of_reach: Sequence[str] = ()
    check: CheckResult | None = None
    step_account: str = ""
    workspace_facts: Mapping[str, Any] = field(default_factory=dict)
    feedback: str = ""
    rulings: Sequence[str] = ()
    previous_blockers: Sequence[Mapping[str, Any]] = ()
    visit_reason: str = ""


def brief_digest(stance: str, brief: str) -> str:
    """FBK-B8, JCL-B14 binding field: the judge's stance and brief as the judge reads them."""
    import hashlib

    return hashlib.sha256(json.dumps([stance.strip(), brief.strip()]).encode()).hexdigest()[:16]


def judged(g: Any) -> Any:
    """The gate as its judge sees it (OUT-B10, OUT-B12): without the criteria a person signs or nobody verifies, which
    go to the approval payload or the outcome record. A gate with nothing else keeps its criteria."""
    import dataclasses

    graded = tuple(c for c in g.criteria if c.verified_by not in ("person", "none"))
    return dataclasses.replace(g, criteria=graded) if graded and len(graded) != len(g.criteria) else g


def criteria_digest(criteria: Sequence[Criterion]) -> str:
    """FBK-B8, JCL-B9, JCL-B10 binding field: the criterion texts, check methods and severities a judge grades."""
    import hashlib

    rows = [[c.id, c.text, c.check_method, c.severity] for c in criteria]
    return hashlib.sha256(json.dumps(rows).encode()).hexdigest()[:16]


def _criterion_line(i: int, c: Criterion, check: CheckResult | None) -> str:
    line = f"{i}. [{c.id or '-'}] ({c.severity}) {c.text}"
    if c.check_method:
        line += f"\n   How to check: {c.check_method}"
    scale = (c.verifier or {}).get("scale") if c.verified_by == "judge" else None
    if isinstance(scale, Mapping):  # OUT-B11: what each status means for this criterion
        for word, label in (("met", "MET means"), ("partial", "PARTIAL means"), ("unmet", "UNMET means"),
                            ("evidence", "Cite for MET"), ("n_a", "N/A only when")):
            if scale.get(word):
                line += f"\n   {label}: {scale[word]}"
    found = [f for f in (check.findings if check else []) if c.id and f.criterion == c.id]
    if found and found[0].status == "maybe":  # HUM-B28: a finding not decided is the judge's to grade
        line += "\n   " + NOT_DECIDED_SENTENCE.format(reason=found[0].message or "no reason given")
    elif c.mechanical and found:
        f = found[0]
        line += f"\n   Check finding: {f.status} {f.place} {f.message}".rstrip() + f"\n   {MECHANICAL_SENTENCE}"
    elif found and found[0].status == "n_a":
        line += f"\n   The check found this not applicable: {found[0].message}"
    return line


def not_decided_reason(check: CheckResult) -> str:
    """HUM-B27: the check's own reason, else the messages of its `maybe` findings, else a fixed line."""
    found = "; ".join(f.message for f in check.findings if f.status == "maybe" and f.message)[:300]
    return check.reason or found or "the check returned MAYBE and gave no reason"


def render_judge(inp: JudgeInputs) -> str:
    parts = [ENGINE_BRIEF]
    if inp.stance:
        parts.append("## Stance\n" + inp.stance.strip())
    if inp.brief:
        parts.append("## Brief\n" + inp.brief.strip())
    if inp.workspace_facts:
        parts.append("## Workspace facts\n" + "\n".join(f"- {k}: {v}" for k, v in inp.workspace_facts.items()))
    refs = [f"### request\n{head_tail(inp.request, REQUEST_LIMIT)}"]
    refs += [f"### {k}\n{v}" for k, v in inp.references.items()]
    parts.append("## References\n" + "\n\n".join(refs))
    subj = [f"- {k}: {v}" for k, v in inp.subject.items()]
    if inp.check is not None and (inp.check.evidence or inp.check.findings):
        subj.append(f"Check result: {inp.check.result}")
        if inp.check.evidence:
            subj.append(CHECK_EVIDENCE + "\n" + head_tail(inp.check.evidence, 4000))
        for f in inp.check.findings:
            subj.append(f"- finding {f.status} {f.criterion or ''} {f.place} {f.message} {f.fix}".rstrip())
    if subj:
        parts.append("## What to grade\n" + "\n".join(subj))
    if inp.check is not None and inp.check.result == "MAYBE":  # HUM-B28: put to the judge with its reason
        parts.append(NOT_DECIDED_SECTION.format(reason=not_decided_reason(inp.check)))
    for key in inp.out_of_reach:
        parts.append(OUT_OF_REACH.format(key=key))
    if inp.step_account:
        parts.append("## The step's account (claims to verify, not facts)\n" + head_tail(inp.step_account, ACCOUNT_LIMIT))
    if inp.feedback or inp.rulings:
        fb = ["## Direction from a person (wins over a reference)"]
        fb += [inp.feedback] if inp.feedback else []
        fb += [f"- Ruling: {r}" for r in inp.rulings]
        if inp.rulings:  # one engine blocker per attempt (RRN-B14, RRN-B15, JDG-B11, JDG-B12)
            fb.append("Grade one more blocker, `ruling`: the output follows every ruling above. A blocker you "
                      "cannot fix without breaking a ruling is `no_change`.")
        parts.append("\n".join(fb))
    if inp.previous_blockers:
        parts.append("## Re-check these blockers first, then grade the full rubric\n" + "\n".join(
            f"- {b.get('criterion')}: {b.get('problem', '')}" for b in inp.previous_blockers))
    if inp.visit_reason:
        parts.append("## This unit was sent back\nAn extra blocker: every point of this reason is addressed.\n"
                     + inp.visit_reason)
    parts.append("## Criteria\n" + "\n".join(_criterion_line(i, c, inp.check)
                                              for i, c in enumerate(inp.gate.criteria, 1)))
    parts.append(ANSWER_FORMAT)
    return "\n\n".join(parts) + "\n"


def reask_prompt(first_answer: str, gate: GateSpec) -> str:
    return ("Your previous review ended without a valid judgement block. Here is its end:\n\n"
            + first_answer[-REASK_TAIL:] + "\n\nReply with only the fenced JSON block for these criteria:\n"
            + "\n".join(f"{i}. [{c.id or '-'}] {c.text}" for i, c in enumerate(gate.criteria, 1))
            + "\n\n" + ANSWER_FORMAT + "\n")


class Unparsed(ValueError):
    pass


def parse_judgement(text: str, gate: GateSpec) -> Judgement:
    """The last fenced JSON block; a criterion id must match its number (JDG-B2)."""
    blocks = _FENCE.findall(text or "")
    if not blocks:
        raise Unparsed("no judgement block")
    try:
        data = json.loads(blocks[-1])
    except ValueError as exc:
        raise Unparsed("judgement block is not JSON") from exc
    if not isinstance(data, dict) or not isinstance(data.get("criteria"), list):
        raise Unparsed("judgement block has no criteria list")
    ids = {i: c.id for i, c in enumerate(gate.criteria, 1)}
    findings = []
    for row in data["criteria"]:
        if not isinstance(row, dict) or not isinstance(row.get("n"), int):
            raise Unparsed("criterion without a number")
        n = row["n"]
        status = str(row.get("status", "")).upper()
        if status not in STATUSES:
            raise Unparsed(f"criterion {n} has status {status!r}")
        rid = row.get("id")
        if rid not in (None, "", "-") and n in ids and ids[n] and rid != ids[n]:
            raise Unparsed(f"criterion {n} id {rid!r} does not match {ids[n]!r}")
        # an artifact key or nothing: a list, an object or a number there names no key (and is no key of a mapping)
        where = row.get("defect_in")
        findings.append(CriterionFinding(
            n=n, status=status, id=rid or None, evidence=str(row.get("evidence") or ""),  # type: ignore[arg-type]
            place=str(row.get("place") or ""), fix=str(row.get("fix") or ""),
            defect_in=(where.strip() or None) if isinstance(where, str) else None, no_change=bool(row.get("no_change")),
            unread=bool(row.get("unread")), owner=_owner(row.get("owner"))))
    conf = data.get("confidence")
    return Judgement(criteria=tuple(findings), gap=bool(data.get("gap")), gap_unread=bool(data.get("gap_unread")),
                     confidence=float(conf) if isinstance(conf, int | float) else 0.0,
                     summary=str(data.get("summary") or "")[:300], remarks=_remarks(data.get("remarks")),
                     coverage=dict(data["coverage"]) if isinstance(data.get("coverage"), dict) else {})


def _owner(raw: Any) -> Any:
    """JDG-B30: one of the four owners, else none named (a block that names none is read as JDG-B13 reads it)."""
    word = raw.strip().lower() if isinstance(raw, str) else ""
    return word if word in OWNERS else None


def _remarks(raw: Any) -> tuple[str, ...]:
    """JDG-B29: at most 10 remarks, each one scrubbed line of at most 300 characters; anything else is dropped."""
    from tempergraph.security.scrub import clip, scrub

    items = raw if isinstance(raw, list) else [raw] if isinstance(raw, str) else []
    lines = [clip(scrub(" ".join(r.split())), REMARK_CHARS) for r in items if isinstance(r, str)]
    return tuple(ln for ln in lines if ln)[:MAX_REMARKS]


@dataclass(kw_only=True)
class Outcome:
    verdict: Verdict
    blockers: list[dict[str, Any]] = field(default_factory=list)
    notes: list[str] = field(default_factory=list)
    gap: bool = False
    confidence: float = 0.0
    confidence_source: str = "judge"
    back_to: str | None = None
    reason: str = ""
    statuses: list[dict[str, Any]] = field(default_factory=list)
    remarks: list[str] = field(default_factory=list)  # JDG-B29: kept with the judgement, never part of the verdict

    def to_json(self) -> dict[str, Any]:
        return {"verdict": str(self.verdict), "blockers": self.blockers, "notes": self.notes, "gap": self.gap,
                "confidence": self.confidence, "confidence_source": self.confidence_source,
                "back_to": self.back_to, "reason": self.reason, "statuses": self.statuses,
                **({"remarks": self.remarks} if self.remarks else {})}


def _graded(judgement: Judgement, gate: GateSpec,
            check: CheckResult | None) -> list[tuple[int, Criterion, CriterionFinding | None, str]]:
    """JDG-B13: each criterion of the gate with its finding and the status the engine reads it as (MET with no
    evidence is PARTIAL, N/A with no evidence and no check reason is UNMET, a missing finding is UNMET)."""
    by_n = {f.n: f for f in judgement.criteria}
    na_reasons = {f.criterion for f in (check.findings if check else []) if f.status == "n_a" and f.message}
    rows: list[tuple[int, Criterion, CriterionFinding | None, str]] = []
    for i, c in enumerate(gate.criteria, 1):
        f = by_n.get(i)
        status = f.status if f else "UNMET"
        if f and status == "MET" and not f.evidence.strip():
            status = "PARTIAL"
        if f and status == "N/A" and not f.evidence.strip() and c.id not in na_reasons:
            status = "UNMET"
        rows.append((i, c, f, status))
    return rows


@dataclass(kw_only=True)
class Marking:
    """JDG-B15: the failing blockers of a judgement (numbers of the gate's criteria) that count as the judge's own
    reading (`marked`) and those that do not (`unmarked`), and whether its `gap` is marked."""
    marked: list[int] = field(default_factory=list)
    unmarked: list[int] = field(default_factory=list)
    gap_marked: bool = False


def marked_reading(judgement: Judgement, gate: GateSpec, check: CheckResult | None) -> Marking:
    out = Marking(gap_marked=bool(judgement.gap and judgement.gap_unread))
    for i, c, f, status in _graded(judgement, gate, check):
        if status in ("MET", "N/A") or c.severity != "blocker":
            continue
        (out.marked if f is not None and f.unread and status in ("PARTIAL", "UNVERIFIABLE") else out.unmarked).append(i)
    return out


def reread_needed(judgement: Judgement, gate: GateSpec, check: CheckResult | None) -> bool:
    """JDG-B17: a failing blocker or a `gap`, no failing blocker unmarked, and the `gap`, if set, marked."""
    m = marked_reading(judgement, gate, check)
    if m.unmarked or (judgement.gap and not m.gap_marked):
        return False
    return bool(m.marked) or judgement.gap


def reread_prompt(first_prompt: str, judgement: Judgement, marked: Sequence[int], gate: GateSpec) -> str:
    """JDG-B18: the first prompt with one added section before the answer format: the first `summary`, the `fix` of
    each marked criterion, and the instruction to open those places and grade every criterion of the gate."""
    by_n = {f.n: f for f in judgement.criteria}
    lines = []
    for i, c in enumerate(gate.criteria, 1):
        if i in marked:
            f = by_n.get(i)
            lines.append(f"- {i}. [{c.id or '-'}]: {(f.fix if f else '').strip() or 'open the place it names'}")
    if judgement.gap and judgement.gap_unread:
        lines.append(f"- gap: {judgement.summary}")
    section = ("## Your first review marked places you did not open\n"
               f"Your summary: {judgement.summary}\n" + "\n".join(lines)
               + "\nOpen each of these places with the read tool now, then grade every criterion of the gate again "
               "from what you read. This is the last review: it alone gives the verdict.")
    head, sep, tail = first_prompt.rpartition(ANSWER_FORMAT)
    if not sep:
        return first_prompt + "\n\n" + section + "\n"
    return head + section + "\n\n" + ANSWER_FORMAT + tail


def derive(judgement: Judgement | None, gate: GateSpec, check: CheckResult | None,
           back_units: Mapping[str, str] | None = None) -> Outcome:
    """JDG-B13, JDG-B26. ``back_units``: artifact key -> producing unit, for the allowed back targets on this path.
    The verdict comes from the grades alone: `gap` is kept on the outcome and decides nothing."""
    if judgement is None:
        return Outcome(verdict=Verdict.ESCALATE, gap=True, confidence=0.0, confidence_source="engine_placeholder",
                       reason="unparsed")
    failing: list[tuple[Criterion, CriterionFinding, str]] = []
    escalate = False
    out = Outcome(verdict=Verdict.PROCEED, gap=judgement.gap, confidence=judgement.confidence,
                  remarks=list(judgement.remarks))
    for i, c, f, status in _graded(judgement, gate, check):
        out.statuses.append({"n": i, "id": c.id, "status": status})
        if status in ("MET", "N/A"):
            continue
        if c.severity != "blocker":
            out.notes.append(f"{c.id or i}: {c.text} ({status})")
            continue
        if status == "UNVERIFIABLE":
            escalate = True
        failing.append((c, f or CriterionFinding(n=i, status="UNMET"), status))
    out.blockers = [{"criterion": c.id or str(f.n), "place": f.place, "problem": f"{status}: {f.evidence}".strip(),
                     "fix": f.fix, **({"no_change": True} if f.no_change else {}),
                     **({"defect_in": f.defect_in} if f.defect_in else {}),
                     **({"owner": f.owner} if f.owner else {}),
                     **({"unread": True} if f.unread and status in ("PARTIAL", "UNVERIFIABLE") else {})}
                    for c, f, status in failing]  # JDG-B15: the mark counts on these two grades only
    if escalate:
        out.verdict, out.reason = Verdict.ESCALATE, "unresolved_gap"
        return out
    if not failing:
        return out
    back_units = back_units or {}
    targets = [back_units.get(f.defect_in or "") for _, f, _ in failing]
    if all(targets):
        out.verdict, out.back_to, out.reason = Verdict.BACK, _earliest(targets, list(back_units.values())), "defect_in"
        return out
    if all(f.no_change and c.no_change_policy == "escalate" for c, f, _ in failing):
        out.verdict, out.reason = Verdict.ESCALATE, "no_change"
        return out
    placed = [_placed(f, status, back_units) for _, f, status in failing]  # JDG-B30
    if "step" in placed:
        out.verdict, out.reason = Verdict.RETRY, "blockers"
    elif "criterion" in placed:
        out.verdict, out.reason = Verdict.ESCALATE, "criterion_defect"
    else:
        out.verdict, out.reason = Verdict.ESCALATE, "defect_not_placed"
    return out


def _placed(f: CriterionFinding, status: str, back_units: Mapping[str, str]) -> str:
    """JDG-B30: where a failing blocker places its defect. `step` (this step's artifact: a retry can fix it), `earlier`
    (an earlier unit's artifact), `criterion` (the criterion itself), or `nowhere` (the judge did not open the place,
    marked `unread`, or could not tell). A blocker that names no owner is read as JDG-B13 reads it: `step`, or
    `earlier` when its `defect_in` names an allowed back target."""
    if f.unread and status == "PARTIAL":
        return "nowhere"
    if f.owner == "unknown":
        return "nowhere"
    if f.owner in ("step", "criterion"):
        return f.owner
    if f.defect_in and back_units.get(f.defect_in):
        return "earlier"
    return "nowhere" if f.owner == "earlier" else "step"


def _earliest(targets: list[str | None], order: list[str]) -> str:
    return min((t for t in targets if t), key=lambda t: order.index(t) if t in order else len(order))
