# Triage: ec1

## Task

`batch-queue/tasks/ec1-a-checks-stored-evidence-is-cut-where-it-is-marked-with-how-much-was-left-out-and-never-twice.md` (issue #752): a check's evidence is cut to 8,000 characters with no mark, and the judge then cuts the clipped copy, so its marker counts too few characters left out.

## Acceptance criteria

1. Evidence a check returns that is longer than the stored limit is kept so that the cut is marked where it falls with the number of characters left out, in the same wording family as the judge's marker; evidence within the limit is stored unchanged.
2. The judge's cut of stored evidence counts what was left out of the original evidence, not of the already clipped copy: a fixture with evidence over 8,000 characters shows the judge's input naming the true number left out.
3. A person can read the stored evidence's mark in `status --detail` or `logs --kind check` without a new verb, and the mark holds no text of the evidence.
4. The stored limit is stated once in the spec of CHK-B14 (or the spec that holds the stored evidence), with a behaviour and an acceptance criterion a test can decide; no number appears in the engine without a spec behaviour naming it.
5. A test with a large fixture change shows that a fact written in the check's first part and one written past the old limit are each either in the judge's input or named by the marker as left out; no test depends on a model.
6. The existing behaviours stay: scrubbing of evidence, RDR-B11's head and tail sizes for the judge, `environmental` and the result words.
7. Every changed behaviour has a spec behaviour with an acceptance criterion a test can decide; ids are numbered on with each spec's own prefix; each spec stays within 30,720 bytes and 400 lines.

## Intent

- Goal: a long check evidence is cut once, visibly, with the true count of what was left out, so no reader (judge or person) takes a clipped copy for the whole or sees a wrong count.
- In scope: the cut of evidence in the check's normalisation; the judge's count of what was left out; how the mark shows in the check record that `status --detail` and `logs --kind check` read; a spec behaviour that states the stored limit; tests with engine fixtures that name no workflow; one changelog note.
- Out of scope: raising or removing any limit, changing what a workflow's check writes, the judge's head and tail sizes (RDR-B11), files kept by a workflow, the other 200-character clips of the check record (facts, findings) beyond what the mark needs.
- Assumptions:
  - A1: the stored limit stays 8,000 characters. If wrong: the number in the spec and its tests change.
  - A2: the work is generic engine work, so no workflow is named in a spec, test or code (EWB-B2, EWB-B6). If wrong: the suite fails on the name.
  - A3: the views named in criterion 3 read the check record's `evidence`, which `check_evidence` (`run/nodes.py:117`) builds as the first line up to 1000 characters plus the evidence clipped to 200 (EVT-B28), so a mark at the end of 8,000 characters is not shown there today. If wrong: the mark is already visible and G4 shrinks.

## Existing documents

- `plugins/tempergraph/docs/specs/check-contract-and-command-runs.spec.md`: CHK-B14 says `evidence` is "bounded text for the judge" and names no length and no mark. The file is near its 30,720-byte limit, so a behaviour cannot be added without compressing it.
- `plugins/tempergraph/docs/specs/gate-readers.spec.md`: RDR-B11 and RDR-AC12 state the judge's cut to 4,000 characters with a marker that names the characters left out. They count from the text the judge is given, and say nothing of an earlier cut.
- `plugins/tempergraph/docs/specs/run-events.spec.md`: EVT-B28 and EVT-AC12 state the evidence of a check record (first line to 1000 characters, then a 200-character clip). They say nothing of a mark of a cut.
- `plugins/tempergraph/docs/specs/judge-evidence.spec.md`: concerns the evidence about a judge's judgements, not a check's stored evidence. Not the owner.
- `plugins/tempergraph/docs/specs/engine-workflow-boundary.spec.md`: architectural (see below).
- Code read: `run/checks.py:1447` (`scrub(res.evidence)[:8000]`), `run/judging.py:26,229` (`EVIDENCE_LIMIT`, `head_tail`), `security/scrub.py:50` (`head_tail` and its marker `⟨… {n} chars omitted …⟩`), `run/nodes.py:117-123` (`check_evidence`).

## Architectural behaviours

- EWB-B2: meets. The change names no workflow and no identifier a package declares.
- EWB-B6: meets. The need is met as a mechanism any workflow can use, with fixtures that name none.

## Uncertainties

- U1 limits: does the stored mark count inside the 8,000-character limit, or is it added after it, and what exact wording is it? Shapes the behaviour of CHK-B14 and criteria 1 and 4. Route: docs
- U2 existing behaviour: how does the judge learn the true size when it cuts an already marked copy (marker parsing, a stored count, or a count carried beside the evidence)? Shapes which behaviours are written for criterion 2 and whether RDR-B11 is reworded. Route: code
- U4 limits: the CHK spec is near its byte limit; where does the stored-limit behaviour live (a compression of CHK-B14's spec, or a split, or another spec such as a new one for stored evidence)? Shapes criteria 4 and 7. Route: docs
- U5 limits: the 4,000-character head and tail of the judge, and the case of stored evidence of 4,001 to 8,000 characters that the judge cuts, give a judge marker only; is a text with both marks expected to keep both? Detail of the fixture for criterion 5. Route: plan

## Gaps

- G1 spec update: the stored limit and the mark of a cut of a check's evidence. Owner spec `plugins/tempergraph/docs/specs/check-contract-and-command-runs.spec.md` (CHK-B14 names no length). Searched `docs/specs/` for "8,000", "evidence" and "stored evidence": only judge-side limits and the unrelated 8,000-character clips of other texts. Findable
- G2 spec update: the judge's marker counts what was left out of the original evidence, not of a clipped copy. Owner spec `plugins/tempergraph/docs/specs/gate-readers.spec.md` (RDR-B11, which counts from the text given). Searched `docs/specs/` for "chars omitted", "left out" and "head and tail": RDR-B11 and STD-B22 only. Findable
- G3 existing behaviour: the code cuts evidence to 8,000 characters with no mark (`run/checks.py:1447`), and no spec states that length. Owner spec `plugins/tempergraph/docs/specs/check-contract-and-command-runs.spec.md`. Searched the specs for "8,000" and "bounded text": nothing for check evidence. Findable
- G4 spec update: how a person reads the mark of a cut of stored evidence in `status --detail` and `logs --kind check`. The check record's `evidence` is built by `check_evidence` (`run/nodes.py:117-123`) as the first line up to 1000 characters then a 200-character clip (EVT-B28), so a mark at the end of 8,000 characters is hidden. Owner spec `plugins/tempergraph/docs/specs/run-events.spec.md` (EVT-B28, EVT-AC12). Searched `docs/specs/` for "EVT-B28", "mark" and "left out": EVT-B28 and its users state the clip and no mark. Findable

## Owner decisions

None

## Route

- Deliver: code
- Route: discovery
