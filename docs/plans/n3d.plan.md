---
task: n3d
complexity: complex
status: planned
specs: [plugins/tempergraph/docs/specs/proposal-case-isolation.spec.md, plugins/tempergraph/docs/specs/improvement-proposals.spec.md, plugins/tempergraph/docs/specs/judge-calibration.spec.md, plugins/tempergraph/docs/specs/improvement-data.spec.md]
---

# Plan: both arms of a grader trial are scored on the same labels

## 0. Hand-off

- Triage note: `docs/tasks/n3d.triage.md`; hand-off: `docs/tasks/n3d.handoff.md`
- Specs read: `plugins/tempergraph/docs/specs/proposal-case-isolation.spec.md` (PCI-B1 to PCI-B18, PCI-AC1 to PCI-AC20; discovery already wrote PCI-B14 to PCI-B18 and PCI-AC15 to PCI-AC20, so this plan edits no spec), and, through the hand-off's reading list, PRP-B8, PRP-B19, PRP-B22, PRP-B25, JCL-B9, JCL-B12, JCL-B14, IMD-B22, LRF-B2, LRF-B3.
- Files opened beyond the hand-off's list: `tempergraph.commands.json` and `tempergraph.regenerations.json` (commands; no row names a regenerated file), `plugins/tempergraph/engine/tests/test_proposals.py` and `test_loop_issues.py` and `test_autonomy.py` only for the helpers named in the list, and `plugins/tempergraph/engine/tests/test_spec_form.py` (it globs the spec folder). The guide and the change note were read at the lines the list names.
- Why this design: the change is in four engine files (`improve/trials.py`, `improve/proposals.py`, `improve/loop_report.py`, `cli/improve.py`) and the guide, with no spec edit. The reason words are computed in `trial_grader` from what `cal.usable` already returns (the skipped list of arm B and each `Usable.labels`), so `calibration.py` is not edited and `evals score` keeps its `skipped` list. The files the rows name are about 360 KB (`proposals.py` and `cli/improve.py` alone are about 160 KB), over the 200,000-byte limit for `simple`, so the plan is `complex`; phase 3 is marked `heavy (large-context)` because its rows read `proposals.py` (`_put_back`, the withhold and the restore in `propose`) and `cli/improve.py` (the output of `improve propose`) whole, the two largest files of the change; the expand step writes the rows.

Design the expand step follows (every item names the requirement it serves):

- R1, R2 (`trial_grader`): score arm A's labels for both arms. For each case of arm A's `usable` list: arm B pairs it only when the case is in arm B's `usable` list and arm B's labels hold every criterion id of arm A's labels; otherwise it is listed whole. `why` is the `why` of arm B's skipped entry of that case when it is one of `invalid`, `candidate`, `fixture_changed`, `labels_stale`; `labels_stale` when arm B scores the case on fewer labels; `other` for every remaining case. `agreement` for both arms is computed over arm A's labels of the case and no others. An entry holds `case` and `why` only (PCI-B9). `cal.score` still refuses a trial whose arm has no scorable case, as today; fixtures give a further scorable case (as `seed` does). Both arms are still judged before the pairs form: no criterion or spec states a refusal before spend, so this is not changed.
- R4 (`result_text`, `report_body`): one helper in `trials.py` reads `unscorable` of a trial record and returns the line `Unscorable cases: <count> (<why> <n>, ...).`, reasons in the order of the closed set, only those with a case, a `why` outside the set counted as `other`, nothing else of a case; no line when the record holds no `unscorable` or a count of 0. `result_text` places it after the `Pairs:` line; `report_body` (lazy import, as `open_pr` imports `load_trial`) places it after its `Pairs:` line. LRF-B3 lists the ids a published text may show and a calibration case is none of them, so the two texts hold counts and reason words, no case id (PCI-B16); `improve trial`, `--json` and `improve show` keep the ids (PCI-B10). No label count exists because the design lists whole cases.
- R3: `cli/improve.py` already prints the count and each case with its reason for `improve trial`, and `improve show` prints the record; the new tests pin both with the new reasons, and no code row is needed unless a test shows otherwise.
- R5 (`loop_report.workflow_figures` and `text`): `shown_better_unscorable` is the sum of `unscorable.count` over the window's trials whose `decision` is `shown_better`, 0 for a document with none; the text line reads `shown better <n> (<m> cases unscorable)` and the figure is in the JSON of every workflow. `observe_cli.py` is not edited.
- R6 (`_put_back` and the `finally` of `propose`): a withheld `evals` that is a link is moved back as that link when the path is free; a link that is not moved back stays beside the worktree and is named by the next call; when the session wrote the path, the held link is removed. An absent `evals` is left absent (no copy is made).
- R7 (`propose`): before the worktree is added, glob `improve--*.evals` in the worktrees folder; for each copy the record key `leftover_evals` holds `path` and `worktree`, and the output of `improve propose` names each, saying it can be deleted or moved back into that worktree. At withhold time the session writes a marker beside the copy, `improve--<id>.evals.from` (a JSON object with the worktree path and the package path inside it), before it moves the folder; the marker and the copy are removed together after a successful put-back and stay together when the put-back raises. The worktree named is the marker's; a copy with no marker (left earlier) names the sibling `improve--<id>`, which is the worktree whose id the copy's name holds. The call goes on and the copy is never touched (PCI-B18); `improve propose --patch` runs no session and names none. The fixture of PCI-AC20 plants one copy with a marker and one without.
- Left to the plan, settled: U6 by the report line above; a leftover in a failed call that raises before a record exists is named by the next successful call; an `evals` that is a file or a dangling link is not withheld, as now; the folders `.reading`, `.judgements`, `.judge` and the note `loop_trialled` are not named (no criterion asks); each new test carries its criterion id and the report says by reading the base code why it fails there.
- Reach checked, no change: `autonomy.py` (saves what `propose` returns), `calibration.py`, `analysis.py`, `held.py`, `child.py`, `observe_cli.py`.
- AC 2 and the case id: `loop-report-fields.spec.md` admits no case id (LRF-B3), so published text holds counts and reason words alone.
- Tests of the verification list that a row does not change but that pin what it edits are run (ids of PCI, tests that glob the spec folder, tests that name `improve.py`, `loop_report` figures or the guide). Not run, with why: `test_update.py`, `test_migration.py`, `test_repository_tags.py`, `test_repository_versions.py` and `test_command_turn_text.py` read the change-note folder as a whole for versions and tags, not the note this plan adds; `test_release_content.py` and `test_version_places.py` check the notes' form and run.

## 1. Requirements

| Req | Criteria | Statement | Spec ids |
|---|---|---|---|
| R1 | AC 1 | A grader trial pairs a case only when arm B scores it on every label arm A scored, with both figures over arm A's labels; a case arm B cannot is listed whole and is in no pair | PCI-B14, PCI-B9, PCI-AC16, PCI-AC10 |
| R2 | AC 4 | Every case arm A scores and arm B does not is listed with one reason of `invalid`, `candidate`, `fixture_changed`, `labels_stale`, `other`, the first that applies | PCI-B15, PCI-AC17 |
| R3 | AC 2 | `improve trial`, `--json` and `improve show` show the number of listed cases and each case with its reason | PCI-B10, PCI-AC11 |
| R4 | AC 2 | The result comment and the draft pull request body state the number of listed cases and the number for each reason, and no case id, label, criterion or fixture text; a trial that lists none keeps its text | PCI-B16, PCI-AC18 |
| R5 | AC 2 | `report --loop` gives `shown_better_unscorable` beside `shown_better`, in the JSON and the text line | PCI-B17, PCI-AC19 |
| R6 | AC 3 | After a proposer's session `evals` is as it was: a folder, a link to a folder or absent, and a link alone does not refuse the proposal | PCI-B13, PCI-AC15 |
| R7 | AC 3 | `improve propose` names, in its output and its record, each withheld copy an earlier session left beside the worktrees, with its worktree and what a person can do, and does not touch it | PCI-B18, PCI-AC20 |

## 2. Phases

### Phase 1: Both arms on arm A's labels

Goal: a grader trial pairs a case only when arm B scores every label arm A scored, both figures are over arm A's labels, and every other case arm A scores is listed once with a reason of the closed set.
Weight: medium

### Phase 2: Counts where the verdict is read

Goal: the result comment, the draft pull request body and the loop report state the number of listed cases beside the verdict with reason words only, `improve trial`, `--json` and `improve show` show the listing, and a trial that lists none reads as before.
Weight: light

### Phase 3: `evals` comes back whatever it is

Goal: a session over a package whose `evals` is a link or absent ends as it began, a copy a killed session left is named by the next `improve propose` with its worktree and what a person can do, and the guide and the change note say so.
Weight: heavy (large-context)

## 3. Verification

- `cd plugins/tempergraph/engine && python -m pytest tests/test_grader_trial_case_set.py tests/test_proposer_evals_restore.py tests/test_unscorable_counts.py tests/test_proposal_case_isolation.py tests/test_proposals.py tests/test_calibration.py tests/test_author_trial.py tests/test_label_proposals.py tests/test_proposal_judge.py tests/test_analysis_case_isolation.py tests/test_propose_caller_kind.py tests/test_loop_issues.py tests/test_autonomy.py tests/test_pr_state.py tests/test_cause_analysis_cli.py tests/test_cause_rates_cli.py tests/test_loop_report_rates.py tests/test_spec_form.py tests/test_spec_budget.py tests/test_contract_tables.py tests/test_cause_bindings_documents.py tests/test_specs_name_no_workflow.py tests/test_engine_names_no_workflow_setting.py tests/test_answer_docs.py tests/test_hold_filing_guide.py tests/test_improving_guide_reports.py tests/test_loop_issue_cap_guide.py tests/test_pause_findings_at_final_exit.py tests/test_calibration_case_intake.py tests/test_loop_finding_local_report.py tests/test_release_content.py tests/test_version_places.py`
- `cd plugins/tempergraph/engine && ruff check src tests`
- `cd plugins/tempergraph/engine && mypy`

## 4. Docs to update

- `plugins/tempergraph/docs/guides/improving-workflows.guide.md`: its paragraphs on `improve propose` and on the trial say the proposer's `evals/` is put back as a folder only, that a grader trial lists two reasons, and that the comment and the body hold no count of listed cases; they now state the link and absent cases, the leftover copy named at the next call, both arms on arm A's labels, the five reasons and the counts in the comment, the body and `report --loop`
