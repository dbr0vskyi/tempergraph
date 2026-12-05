An agent may prepare proposed labels for calibration cases and a person confirms them in bulk from a review sheet; the person stays the one who labels, and only what the sheet showed is confirmed (issue: #447; umbrella `j1-judges-scored-from-real-runs.md`; related #446, #448, #34)

Ready (2026-12-04). Slot 2, after `j1a`; second of the three slices of `j1`. ENGINE (generic), `plugins/tempergraph`: every criterion is stated for any workflow and proven with an engine fixture workflow that names no workflow. Owner decision of 2026-12-04 (D39, rule 3, `HANDOVER.md`, "Decided 2026-12-04, judge calibration").

Generic first (owner, 2026-12-04; `HANDOVER.md`, rule 18): nothing specific to one workflow is built into the engine. One workflow's figures stand under "Example (one workflow)" only.

If a criterion conflicts with an accepted decision record or spec, stop and ask the owner. Name the record or spec behaviour that owns the constraint, and say whether its stated reason applies.

Known to bear on it, read before the plan:

- `judge-calibration.spec.md`: JCL-B18 (`evals label` writes or confirms one label with the caller block; a label by a caller that is no person is a `candidate`, not gold), JCL-B9 (a label holds `criterion_id`, `expected`, `reason`, `reviewer` and the digest of the criterion's text; one label per criterion; only reviewed cases are scored; `second_review`), JCL-B12 (a changed criterion text or fixture makes a label or a case stale until a reviewer confirms or changes it), JCL-B11 and JCL-B4 with the record `calibration-cases-split-tune-and-holdout` (the holdout rule), JCL-B15 (`review_agreement`), JCL-B17 with the record `judges-accepted-on-labelled-error-rates` (what `accepted` licenses rests on labels a person reviewed). These stay: an agent never writes a gold label, and a prepared proposal or a bulk confirmation moves no case to `tune` and does not weaken who is recorded as reviewer.
- `caller-provenance.spec.md` (who counts as a person: `decided_by`), `eval-suites.spec.md` (EVS-B16: the grader order ends with a person; EVS-B18: `evals grade` records a person's grade). These stay.
- The evals skill: it never grades for the person and never writes a gold label itself. This stays; what it may do on the person's word is the run's to state.
- The spec's open question "Who may act as a reviewer of gold labels in a team?" is not answered by this request.

## The owner's decision (D39, 2026-12-04, rule 3)

An agent may prepare proposed labels. A person confirms them in bulk from a review sheet. The person stays the one who labels: the engine rule that an agent never writes a gold label stays.

## Measured

Engine 0.11.0, trunk `d4679eee` (`batch-queue/drafts/judge-calibration-review.md`):

- `improve/calibration.py` (`write_label`): a case is `reviewed` once every criterion of its gate holds a label from a person, the check-verified criteria too, which count in no figure (JCL-B10 counts blocker findings of judged criteria). `evals label` takes one criterion of one case per call.
- A label an agent wrote keeps the case a `candidate`. No verb lists the labels that wait for a person, and no verb confirms more than one. A person who agrees with a prepared label types its status and reason again.
- Example (one workflow): one gate has 29 criteria (5 judged, 24 check-verified), another 5 (1 judged, 4 check-verified). The bar needs at least 20 known-bad findings from 8 cases and 20 known-good from 5 (JCL-B16). The two sets proposed for those gates are 28 and 50 cases: 812 and 250 label commands, of which 672 and 200 are for check-verified criteria.

## Acceptance criteria

1. A caller that is no person can write a proposed label for a criterion of a case: the expected status, a reason and its own caller block. A case that holds proposals only stays `candidate`, is not scored and counts in no figure and in no state of a gate. A proposal never replaces or changes a label a person wrote.
2. One verb prints, with no model call, the review sheet of a gate: each proposal that waits for a person with its case, criterion, proposed status, reason and who prepared it, the judged criteria ahead of the check-verified ones, and one digest of what it printed; `--json` holds the same. Proposals whose criterion text or whose case's fixture changed after they were prepared are listed apart as stale and are not on the sheet.
3. A person confirms a set of proposals in one command that names the sheet's digest and the set (a gate, cases, or cases with criteria), with exceptions in the same command or by `evals label` first. Each confirmed label is written as that person's label, with the person as `reviewer`, the caller block of the confirmation, and beside it who prepared it. A case becomes `reviewed` when every label JCL-B9 asks of it is a person's. An engine fixture gate with two cases proves that one confirmation makes both `reviewed` and that both are then among the cases a score reads, shown with no model call.
4. A confirmation covers only what the person was shown. The command writes nothing and exits 2 when its digest is not the digest of the current sheet, and names what changed. Run by a caller that is no person, it writes no label, changes no case state and exits 2. A proposal added, changed or made stale after the sheet was printed is confirmed by no earlier digest.
5. Preparing, printing and confirming move no case from `holdout` to `tune` and change no split. A proposal is no second review: `review_agreement` and `second_review` read persons only. Each score and `evals bar` show, per gate, how many scored labels were prepared by a caller that is no person and confirmed in bulk, so a reader of a state sees it. A case whose labels were prepared in a session that the authoring skill or the proposer runs to edit that gate's brief, stance or criteria is `tune`, as JCL-B11 has it today.

The specs state the behaviour within their byte budgets, the evals skill says when it may prepare proposals (on the person's word, saying that they are proposals) and that it never confirms them, each new test carries the id it proves, nothing in the engine names a workflow, and the test files named below and `ruff` and `mypy` pass.

Generated files: stamps, `authoring.json`, the diagram and the outcome revision are renewed by the regeneration step or by the operator at merge, never by a task row; version numbers and change-note ids are assigned at merge. No criterion depends on a model call, on a live score or on a case of a workflow package.

Verify: `cd plugins/tempergraph/engine && python -m pytest tests/test_calibration.py tests/test_judge_risk_calibration.py` with each test file the run creates, `cd plugins/tempergraph/engine && ruff check src tests` and `cd plugins/tempergraph/engine && mypy`.

## Proposed design (not binding)

Checked: `judge-calibration.spec.md` (JCL-B9, JCL-B11, JCL-B12, JCL-B15, JCL-B18), `caller-provenance.spec.md`, `improve/calibration.py` (`write_label`, `usable`, `mark_tune`, `read_for_edit`), `cli/improve.py` (`cmd_evals`, the `label` action and its `decide` call), `skills/evals/SKILL.md`. Discovery may choose otherwise and says why.

- A label an agent writes with `evals label` is already a candidate (JCL-B18): the proposal of criterion 1 may be that label, kept apart from the person's labels in `case.json` (`proposals[]`), so that a person's label is never overwritten.
- `evals label <workflow>/<gate> --sheet [--json]` prints the sheet; `evals label <workflow>/<gate> --confirm <digest> [--case <id>]... [--except <case>:<criterion>]...` confirms. The digest covers, per proposal, the case id, the criterion id, the criterion text's digest, the fixture digest, the status and the reason.
- A label keeps `reviewer` (the person) and gains `prepared_by` (the preparer's caller kind and name) and `confirmed` (`single` or `bulk`). The count of criterion 5 is read from these.
- Check-verified criteria: where a fixture holds a recorded `check.json`, the proposal for a check-verified criterion can be derived from it with no model and no agent. Whether such a criterion needs a label at all for a case to be scored is JCL-B9's ("one per criterion") and is not changed here; if discovery finds the bulk confirmation does not make it bearable, it says so and the owner decides.
- The engine cannot see a person reading. The sheet says, in one fixed line, that a person who confirms and later edits the gate's brief has seen the holdout set, and names the authoring path.

An accepted record is never rewritten: pointer or superseding record only, or ask the owner.

## Out of scope

Building a case from a visit, neutral text and the reach declaration (`j1a`, #446); defects no criterion covers (`j1c`, #448); who may review in a team; a second reviewer's flow; preparing proposals with a model inside the engine (the preparer is a caller of the verbs, not an engine session); the bar's numbers; any label of a workflow package.

Likely files: `improve/calibration.py`, `cli/improve.py`, `judge-calibration.spec.md`, `engine-cli.spec.md`, `skills/evals/SKILL.md`, `tests/test_calibration.py` or a new test file; the version files and one change note.

Must not run beside: `j1a` or `j1c`; a request that edits `cli/improve.py` (`f5`, `f4b`, `f2b`, `m5`, `i282`, `i280`, `i295b`, `i296`, `i256`, `i210b`, `i196c`, `i301b`), `improve/calibration.py` (`i296`, `i303`), the evals skill (no other queued request), `engine-cli.spec.md` where a verb is added there (`a1`, `a3`, `a3b`, `o1b`, `o1c`, `o2`, `o2b`, `o4`, `i277c`). It shares no file with a package-only run and may run beside each. Expected lane: standard.

After it lands: the label commands a person ran to bring the next gate to `reviewed` are counted against the criteria count times the case count, and stated on #447.

Order: slot 2, after `j1a`, before `j1c`.
