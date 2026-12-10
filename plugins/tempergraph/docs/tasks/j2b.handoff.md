# Hand-off: j2b

## Problem

A judge grade that rests on a file the judge session never opened costs a paid step retry, or reaches an operator without the facts to answer. The specs written by j2's phase 1 already state the engine's count of opened cited files as a second trigger of the one re-read, the verdict with no retry (reason `unread_place`), the pause payload, the record keys and the two document forms. This short visit confirms that each cited behaviour answers its gap; the work left is code, tests and the plan's check of phase 1 against the specs.

## Gaps closed

- G1: JUO-B4 answers it: the count of a session's opened cited files marks a failing blocker that is not `owner_unknown` and cites files none of which the session opened, while it opened none of the changed paths. JDG-B17 takes the mark as a trigger of the one re-read, and JDG-B20 bounds the re-read to one (JUO-AC4, JDG-AC11 prove it)
- G2: JUO-B3 answers it: the changed paths and their count are those of SRV-B34 to SRV-B37, and a session whose reads are not recorded has no count and marks nothing
- G3: JUO-B8 answers it: the `judgement` record holds `cited` with `files` and `opened` for each failing blocker, from the re-read's session where there was one, and an old record without it reads as not recorded. JUO-B9 gives the record's `reread_trigger` (`mark`, `count`, `both`), which the criterion also asks for
- G4: JUO-B5 answers it: when every failing blocker of the judgement that gives the verdict is marked by the judge or by the count, the verdict is ESCALATE with the reason `unread_place`, the retry budget is unchanged, and a blocker that rests on an opened place, or one that cites no file and carries no mark, keeps RETRY. JDG-B13, JDG-B20 (second scenario) and JBP-B5 (third scenario) agree with it
- G5: JUO-B6 answers it: the pause is one escalation for the attempt with the reason `unread_place`, with the question "no retry was started: the judge did not open the places its grades rest on", and JUO-B7 gives the `not_opened` entries. HUM-B7 lists the case among the escalations
- G6: JUO-B10 answers it: `why` gives `pause.question` and `pause.not_opened` in both forms, scrubbed and clipped as STD-B20 says (STD-B18 holds the two forms equal). JUO-B11 gives `status --detail` the same `not_opened` beside RDD-B13 and RDD-B22's `question` and `blockers`
- G7: JUO-B9 answers it: it names the words of `reread_trigger`, and JUO-AC9 names `unread_place` and the closed list as LRF-B4 defines it (a word of the engine's closed list for its field is written, any other is left out)

## Changed documents

- None

## Decisions

- The owner's answers at the first run's triage stand (reason `unread_place`, one pause for each attempt, no retry budget used); JUO-B5 and JUO-B6 state them.
- A failing blocker that cites no file and carries no mark keeps RETRY (JUO-B5, third scenario), which settles triage's U1.

## Left to the plan

- U1: the reading of "no failing blocker that rests on a place it did open" is settled by JUO-B5; the fixture of JUO-AC5 pins it.
- U2: which existing tests besides the five of criterion 5 pin RETRY for a blocker resting on an unopened place (the j2 hand-off points to `tests/test_proposal_judge.py` and `tests/test_loop_report_closed_sets.py`); any other changed assertion is a finding.
- U3: phase 1's code (`run/unopened.py`, `run/judging.py`) is an unchecked draft, and `run/nodes.py`, the gate, the stop document, `detail.py` and `report_sets.py` may still lack the change. This visit read no code and did not re-check that phase 1's code matches its specs. The plan marks each row by what the code does.
- U4: a judge with no recorded calls or hidden `tool_inputs` has no count (JUO-B3); the fixtures of criterion 5 settle it.
- RDD-B22 and STD-B13 do not name `not_opened`; JUO-B10 and JUO-B11 state it, and the plan decides whether the code report notes this.
- `judge-and-verdict.spec.md` and `session-review.spec.md` sit near their size limits: check the byte count before any edit.

## Reading list

- `plugins/tempergraph/docs/specs/judge-unopened-places.spec.md` (JUO-B1 to JUO-B11, JUO-AC1 to JUO-AC11): the behaviours the plan implements and the criteria its tests carry
- `plugins/tempergraph/docs/specs/judge-and-verdict.spec.md` (JDG-B13, JDG-B15 to JDG-B21, JDG-AC11, JDG-AC13): the verdict, the marks, the one re-read and its bound
- `plugins/tempergraph/docs/specs/judge-block-place.spec.md` (JBP-B3, JBP-B5): `owner_unknown` and `no_place`, and the precedence over `unread_place`
- `plugins/tempergraph/docs/specs/gate-and-human.spec.md` (HUM-B7, HUM-B22): the escalation list and the pause's blockers
- `plugins/tempergraph/docs/specs/judge-read-share.spec.md` (SRV-B34 to SRV-B37, SRV-B42): the changed paths and the count that JUO-B3 and JUO-B4 reuse
- `plugins/tempergraph/docs/specs/loop-report-fields.spec.md` (LRF-B4, LRF-AC9): the closed lists the new words join
- `plugins/tempergraph/docs/specs/stop-document.spec.md` (STD-B18, STD-B20): equal forms, scrubbing and clipping of `why`
- `plugins/tempergraph/docs/specs/run-detail-document.spec.md` (RDD-B13, RDD-B22): the `pause` block of `status --detail`
- `plugins/tempergraph/docs/tasks/j2b.triage.md` (Acceptance criteria 1 to 5, U1 to U4): the criteria, the five named tests and the uncertainties for the plan
