A calibration case is built from a judged visit of a finished thread with no hand copying; text of the project enters a package only as a neutral rewrite; a case declares what each judged blocker reaches, so the required `out_of_reach` variant can be built (issue: #446; umbrella `j1-judges-scored-from-real-runs.md`; related #447, #448, #34, #182)

Ready (2026-12-04). Slot 2, after `g3` and `q8`; first of the three slices of `j1`. ENGINE (generic), `plugins/tempergraph`: every criterion is stated for any workflow (a gate, a judge, a criterion, a reference, a thread, a visit) and proven with an engine fixture workflow that names no workflow. Owner decision of 2026-12-04 (D39, rules 1 and 2, `HANDOVER.md`, "Decided 2026-12-04, judge calibration").

Generic first (owner, 2026-12-04; `HANDOVER.md`, rule 18): nothing specific to one workflow is built into the engine. One workflow's figures stand under "Example (one workflow)" only.

If a criterion conflicts with an accepted decision record or spec, stop and ask the owner. Name the record or spec behaviour that owns the constraint, and say whether its stated reason applies.

Known to bear on it, read before the plan:

- `judge-calibration.spec.md`: JCL-B9 (the fields of a case and of its fixture: `workspace/`, `account.md`, `request.md`, `references.json`, `subject.json`, an optional `check.json`; a harvested case starts `candidate`; the list names no `reach`), JCL-B11 and JCL-B4 with the record `calibration-cases-split-tune-and-holdout` (a case is written `holdout`; it becomes `tune` only when the authoring skill or the proposer shows it to an editor of that gate's brief, stance or criteria; never back), JCL-B12 (a fixture changed after its labels were reviewed makes the case stale), JCL-B13 with the record `judge-robustness-by-metamorphic-variants` (a variant is built by a fixed template with no model call; `out_of_reach` removes the read view of one reference a blocker depends on), JCL-B16 with the record `judges-accepted-on-labelled-error-rates` (the bar requires `out_of_reach`; a package raises a bar, never lowers it), JCL-B18 (a label by a caller that is no person is a candidate, not gold). These stay. JCL-B9's field list is the run's to extend.
- `lifecycle-and-evals.spec.md`: LIF-B14 and LIF-AC5 (a harvest candidate lies under the state root, holds no request text and no label, and is never written outside the state root until a person commits it), LIF-B17 (an escape is a candidate; no request or review text). The rule that nothing reaches the package without a person's act stays. Whether the fixture built from a visit is part of the candidate or lies beside it is the run's to state.
- `security.spec.md` (SEC-B9: a request, a person's feedback and step outputs stay in local evidence) and `feedback-and-judge-reliability.spec.md` (FBK-B15: review text stays local; FBK-B9: the label kinds; FBK-B11 and FBK-B2: figures count labels of source `person` or `fact` only). These stay.
- The record `the-engine-names-no-workflow` and `engine-workflow-boundary.spec.md`.

## The owner's decision (D39, 2026-12-04, rules 1 and 2)

1. Text of the project (a request, a step's account, a person's feedback, a review) does not go into a workflow package. A case from a real run enters a package only as a neutral rewrite.
2. Real misses become cases through a verb, not by hand: a review trip back, a person's pushback, an escape found after the run.

## Measured

Engine 0.11.0, trunk `d4679eee`, read while two gates of one workflow were prepared for scoring (`batch-queue/drafts/judge-calibration-review.md`, `judge-calibration-evidence.md`):

- `improve/harvest.py` (`harvest`, `_escape_candidates`): a candidate holds the origin and a pointer to the run's workspace. No verb builds `fixture/` from a thread, so each real case is a fixture assembled by hand from the run store and the run branch.
- A candidate exists only where a recorded label disagreed with a judged attempt (FBK-B9). A visit a gate passed and a later gate of the same thread sent back (a trip back) writes no label, so it is no candidate. A visit nobody disagreed with is no candidate either, and the bar needs 20 known-good findings (JCL-B16).
- A candidate's label names no criterion, so it suggests the same status for every blocker of the gate.
- JCL-B9's fixture holds `request.md` and `account.md`; nothing says how a real case is added without that text (D39, rule 1).
- `improve/calibration.py` (`Case.reach`, `variant`, `failing_rules`): `out_of_reach` is built only for a case whose `case.json` holds `reach` (criterion id to reference key). No verb writes `reach` and JCL-B9 does not name it. A case without it has no such variant, and the bar then fails on "variant out_of_reach scored" whatever the labels are.
- Example (one workflow): `evals bar` shows 12 of 12 judged gates `unscored`; the package holds 12 cases for the two gates read, all `synthetic`, all `candidate`, none with `reach`. `evals harvest` wrote 20 candidates for one gate, 0 for the other and 1 for the outcome gate. Of 28 real known-bad rows proposed for the first gate, 21 are trip backs found by reading run stores by hand and 6 come from fixes after the run. For the second gate 94 judged visits lie in the run stores and none is a candidate.

## Acceptance criteria

1. For a finished thread and one judged visit of a gate (a unit and an attempt), one verb builds under the state root, with no model call, what the gate's judge was given at that visit: the workspace at the commit the judge graded, the subject, the references with their keys, the recorded check result and the criteria digest, with the origin as ids only. It writes nothing in a package, no label and no score. It takes any judged visit, a harvest candidate or not. An engine fixture thread with two visits of one gate proves that the judge's input rebuilt from each draft has the subject, reference keys and criteria digests recorded at that visit.
2. `evals harvest` also lists a trip back: a judged attempt whose gate proceeded and which a later gate of the same thread sent the run back to or past. The candidate names the later gate's unit and attempt and its kind; it holds no text and writes no label, and every reliability figure is unchanged by it (FBK-B11). Where the record that sent the run back, a person's label or an escape names criteria, the candidate suggests a status for those criteria only; otherwise it says that no criterion is named and suggests none.
3. A case from a real visit enters a package through one verb only, and only as a rewrite. The verb refuses with exit 2 and writes nothing while a file of the offered fixture holds a line of the thread's request, of a step's account, of a person's answer or feedback, or of a review read for the thread. The refusal names the file and the line number and prints none of the text. The case it writes records provenance `harvested` and its origin as ids. A fixture thread whose request, account and feedback each carry a canary proves it: the canary is in no file of the package and in no output of the verb, before and after the case is added.
4. A case can declare, for a judged blocker, the reference that blocker depends on, through a verb that makes no model call and refuses an id that is no judged blocker of the gate and a key the fixture's references do not hold. With the declaration the `out_of_reach` variant is built, with the same digest on two builds, and scored; without one `evals bar` names the cases that lack it under the cases still needed. Declaring it makes no label stale. A draft of criterion 1 carries the declaration wherever the gate's own declaration of what a criterion reads settles it.
5. A case built, added or given a reach declaration this way is `candidate` and `holdout` with no label; none of these verbs moves a case to `tune`, changes a reviewer or writes a score; the suggested statuses of a candidate are never read as labels. A fixture gate with one reviewed case and one new case proves that the reviewed case's state, split, labels and reviewers are byte-equal before and after.

The specs state the behaviour within their byte budgets (JCL-B9 names every field a case may hold), the evals skill gives the path from a visit to a case in the order the verbs need and still writes no gold label, each new test carries the id it proves, nothing in the engine names a workflow, and the test files named below and `ruff` and `mypy` pass.

Generated files: stamps, `authoring.json`, the diagram and the outcome revision are renewed by the regeneration step or by the operator at merge, never by a task row; version numbers and change-note ids are assigned at merge. No criterion depends on a model call, on a live score or on a case of a workflow package.

Verify: `cd plugins/tempergraph/engine && python -m pytest tests/test_calibration.py tests/test_eval_harvest_replay.py tests/test_feedback.py` with each test file the run creates, `cd plugins/tempergraph/engine && ruff check src tests` and `cd plugins/tempergraph/engine && mypy`.

## Proposed design (not binding)

Checked: `judge-calibration.spec.md`, `lifecycle-and-evals.spec.md` (LIF-B13 to LIF-B17), `eval-suites.spec.md` (EVS-B8, EVS-B16, EVS-B18), `feedback-and-judge-reliability.spec.md` (FBK-B6, FBK-B8, FBK-B9, FBK-B15), `security.spec.md` (SEC-B9), `improve/calibration.py`, `improve/harvest.py`, `cli/improve.py` (`cmd_evals`), `skills/evals/SKILL.md`. Discovery may choose otherwise and says why.

- Criterion 1: `evals harvest` gains a way to name a visit (`<thread> <unit> --attempt n`), or a second verb reads a candidate. The commit a judge graded is recorded in the run log beside the judge's session (the session's starting commit and the unit's commit); where a run log does not hold it, the verb says so and builds nothing. The draft holds the real request and account: it is local evidence (SEC-B9) and lies under the state root only.
- Criterion 3: the rewrite is written by a person, or by an agent a person asked; the engine does not write it and calls no model for it. The verb compares lines of a minimum length after trimming, against the thread's local evidence; it is a floor that stops a verbatim copy, not a proof that a text is neutral. Whether the workspace of a fixture counts as text of the project is the owner's where discovery cannot settle it from D39: until answered, the request, the account, feedback and reviews are compared, and the workspace is the rewriter's to reduce.
- Criterion 4: `evals reach <workflow>/<gate>/<case> --criterion <id> --reference <key>`, written to `case.json` outside the fixture digest. Open for discovery, and an owner question if the answer would lower the bar: a gate none of whose judged blockers depends on a reference can never build `out_of_reach`, and JCL-B16 requires the variant. The records `judge-robustness-by-metamorphic-variants` and `judges-accepted-on-labelled-error-rates` own that rule; state what they say for such a gate and ask.
- Criterion 2: a trip back is read from the thread's gate records (a PROCEED of unit A, then a BACK of a later gate whose target is A or a unit before it); it is a `fact`, not a person's label, and it is weaker evidence than a pushback: the later gate may be the one at fault. The candidate says which it is and a person decides.

An accepted record is never rewritten: pointer or superseding record only, or ask the owner. If D39's rule 1 is written as a decision record, it stands beside the records named above and changes none of them.

## Out of scope

Proposed labels and their confirmation in bulk (`j1b`, #447); defects no criterion covers (`j1c`, #448); writing a rewrite with a model; workflow cases from merged changes (#182); labelling the cases of the example workflows (#34); the bar's numbers; any case, label or score of a workflow package.

Likely files: `improve/harvest.py`, `improve/calibration.py`, `cli/improve.py`, perhaps a new module under `improve/`; `judge-calibration.spec.md`, `lifecycle-and-evals.spec.md`, `engine-cli.spec.md`, perhaps `feedback-and-judge-reliability.spec.md`; `skills/evals/SKILL.md`; `tests/test_calibration.py`, `tests/test_eval_harvest_replay.py` or new test files; perhaps one decision record with its row in `docs/adr/README.md`; the version files and one change note.

Must not run beside: `j1b` or `j1c`; a request that edits `cli/improve.py` (`f5`, `f4b`, `f2b`, `m5`, `i282`, `i280`, `i295b`, `i296`, `i256`, `i210b`, `i196c`, `i301b`), `improve/calibration.py` (`i296`, `i303`), `improve/harvest.py` or the evals skill (no other queued request), `engine-cli.spec.md` where a verb is added there (`a1`, `a3`, `a3b`, `o1b`, `o1c`, `o2`, `o2b`, `o4`, `i277c`); if it writes a decision record, a run that adds an engine decision record (`h2a`, `g2`, `p1`). It shares no file with `g3`, `q8`, `d3`, `h1`, `q5`, `q6`, `q7`, `m7`, `f9` or `m6` and may run beside each. Expected lane: standard.

After it lands: the cases of the first gate the owner calibrates are rebuilt with the verbs and compared with the hand-built ones (count of cases a verb could not build, with the reason), and the count is stated on #446.

Order: slot 2, after `g3` and `q8`; then `j1b`, then `j1c`.
