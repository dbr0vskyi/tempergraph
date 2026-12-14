Both arms of a grader trial are scored on the same labels of the same cases, every case or label a patch made unscorable is counted wherever the verdict is shown, and the withheld `evals/` comes back whatever it is or is named when it cannot (issue: #590; follow-up of n3c; hand-over #617)

Ready (2026-12-14), standard. ENGINE (generic), `plugins/tempergraph`: every criterion is stated for any workflow and proven with an engine fixture that names no workflow; the engine names no workflow, no suite and no command of a repository.

If a criterion conflicts with an accepted decision record or spec, stop and ask the owner. Name the record or spec behaviour that owns the constraint, and say whether its stated reason applies.

Start note (2026-12-14, operator): where this request says a new test must be shown to fail on the base commit, that proof is made at the landing review, outside the run. Inside the run it is enough that the report says, by reading the base code, why each new test would fail there. The missing base run is not a blocker for any gate. The plan gate's check can take 15 to 30 minutes on this repository until request `n7` lands; that is known and is not a fault of this run.

Known to bear on it, read before the plan:

- `proposal-case-isolation.spec.md`: PCI-B2, PCI-B4, PCI-B9 to PCI-B13 (19,525 bytes; new behaviour goes here). `improvement-proposals.spec.md`: PRP-B18, PRP-B19, PRP-B25 (30,666 bytes: a pointer line at most). `judge-calibration.spec.md`: JCL-B9, JCL-B12, JCL-B14 (23,244 bytes). Publishing: `loop-report-fields.spec.md` (LRF-B2 types, LRF-B9) and `loop-issue-text.spec.md` (LIT-B2).
- Decision record `paired-trial-on-a-fixed-case-set`. PRP-B19 and PCI-B11 ("listed, not counted") are accepted: this request does not change them.

## Measured

Base: trunk `50fa68ee3`, engine 0.12.0 (unreleased). Paths under `plugins/tempergraph/engine/src/tempergraph/`. Landing review of n3c, "Is #590 now true?", each point re-read.

- Partial labels (confirmed). `improve/calibration.py` near lines 225 to 244 (`usable`): a reworded criterion goes to `stale`, a case keeps only its `cur` labels and is skipped only when none is left. `improve/trials.py` near lines 421 to 446 (`trial_grader`): each arm is scored on its own `labels`; `lost` lists only a case absent from arm B. A two-label case with one criterion reworded stays in the pairs, arm B scored on one label against arm A on two, and is not listed.
- Counts not published (confirmed). `unscorable` is in the record, `cli/improve.py` near lines 761 to 766 and `--json`, and `improve show` prints the record. `improve/trials.py` near lines 468 to 486 (`result_text`, the issue comment) and `improve/proposals.py` near lines 988 to 1020 (`report_body`, the draft pull request) show `decision` and the pair counts and no lost count. `improve/loop_report.py` near line 94 counts `shown_better` trials alone.
- Link (confirmed). `improve/proposals.py` near lines 827 to 831: `withheld` is true for a link to a folder and the link is moved; near line 763 `_put_back` returns when `held` is a link, so it is never restored and the proposal is refused `evals_touched`.
- Other reasons (confirmed). `improve/trials.py` near line 432 admits `invalid` and `labels_stale` only; `usable` also skips `candidate` and `fixture_changed`, so a case that arm A scored and arm B cannot is dropped unlisted.
- Orphans (confirmed). `improve/proposals.py` near lines 833 to 838: a hard kill leaves the `*.evals` folder beside the worktree; a failed restore raises before the removal. Nothing reads such a folder at the next `improve propose`.

## Acceptance criteria

1. In a grader trial both arms are scored on the labels arm A scored on the package before the patch. A label the patch made unscorable for arm B (reworded, renamed, removed) is never left out of arm B's score unsaid: either the whole case is listed as lost with a closed-set reason word, or the lost labels are listed per case with their count and ids and the pair says it was made on fewer labels. The spec states which, and no pair figure shows arm B winning a case on a subset of arm A's labels without saying so. MUST-FAIL, through `improve trial` and `--json`, with the model call stubbed: a two-label case where the patch rewords one criterion, one where it renames one, one where it rewords both (today's listed case, unchanged).
2. Wherever the engine shows or publishes a grader trial's verdict (the output of `improve trial`, `--json`, `improve show`, the result comment, the draft pull request body, the loop report) the count of lost cases, and of lost labels if criterion 1 lists labels, stands beside it. Published text holds counts and reason words only: no label, criterion or fixture text. A case id is published only where `loop-report-fields.spec.md` admits a declared name (LRF-B2, LRF-B9); the plan says what it admits for a case id and, if nothing, publishes counts alone. MUST-FAIL: a fixture trial that loses a case and a label, against a fake code host, shows the counts in both texts; a trial that loses none shows today's text.
3. After a proposer's session the package copy's `evals` is as it was: a folder, a link to a folder, or absent; a link is no reason for refusal by itself. A withheld copy left by a killed or failed session is found at the next `improve propose` for that workflow and put back or reported by name with what a person can do; it is never overwritten or left unnamed. MUST-FAIL: a stand-in session over a package whose `evals` is a link ends `drafted`; a leftover copy is named at the next call.
4. Every case arm A scored and arm B did not is listed, with a reason word from a closed set that has a word for "other". MUST-FAIL: a case that becomes `fixture_changed` or `candidate` for arm B is listed.

Everything else is as on the base, proven by the existing tests unchanged. Existing tests that change are, by rule, only a test that pins the pair figures of a case whose labels a patch partly changed, or the text of a result comment or draft body that gains the count; each is listed in the report with its reason, and any other changed assertion is a finding.

The new behaviour is in `proposal-case-isolation.spec.md` or a spec of its own, each within 30,720 bytes (`wc -c`); `improvement-proposals.spec.md` and `judge-calibration.spec.md` are near budget (a pointer line at most). Generated files stay as the generators write them. One change note, with a human `line` of at most 25 words and the `group` `Improvement loop`, goes to `plugins/tempergraph/engine/src/tempergraph/data/changelog/0.12.0.json`. No criterion depends on a step running the verification verb, a generator script, a command outside `tempergraph.commands.json` or the full suite.

Verify: `cd plugins/tempergraph/engine && python -m pytest tests/test_proposal_case_isolation.py tests/test_proposals.py tests/test_calibration.py tests/test_author_trial.py tests/test_label_proposals.py tests/test_proposal_judge.py` with each test file the run creates, `cd plugins/tempergraph/engine && ruff check src tests` and `cd plugins/tempergraph/engine && mypy`.

## Proposed design (not binding)

- Score arm B on the labels `cal.usable` gives arm A; list the stale labels it holds already (`stale_labels`).
- Give the closed reason set one word per `usable` skip reason and `other`.
- Put the withheld folder back by moving it, treat a link as a unit, and name a leftover by its path.

## Out of scope

- Owner question Q67 (whether a case a patch made unscorable counts as a loss in PRP-B19 or bars `shown_better`) stays as built: listed, not counted. PRP-B19's rule and its tests do not change; if the run finds that a criterion needs it, it says so and stops.
- #589, #598 to #600, #596, #597, #607 of the hand-over; whether a person's patch may touch `evals/`.

Likely files: `improve/trials.py`, `improve/calibration.py` (a listing helper), `improve/proposals.py`, `cli/improve.py`, `improve/loop_report.py`, `docs/specs/proposal-case-isolation.spec.md`, tests, one change note.

Must not run beside a request that edits `improve/trials.py`, `improve/calibration.py`, `improve/proposals.py` or the proposal's result comment and draft body.
