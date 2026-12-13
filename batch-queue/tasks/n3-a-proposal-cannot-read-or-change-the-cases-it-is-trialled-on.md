A proposal of the improvement loop cannot read or change the calibration cases it is graded on: a patch from the proposer that touches the package's `evals/` is refused, the proposer's session reads no holdout case, and a grader trial takes the labels and the case list from the package as it was before the patch (issue: #590; hand-over #617)

Ready (2026-12-13), standard. ENGINE (generic), `plugins/tempergraph`: every criterion is stated for any workflow and proven with an engine fixture that names no workflow; the engine names no workflow, no suite and no command of a repository.

If a criterion conflicts with an accepted decision record or spec, stop and ask the owner. Name the record or spec behaviour that owns the constraint, and say whether its stated reason applies.

Known to bear on it, read before the plan:

- `judge-calibration.spec.md`: JCL-B11 (a case becomes `tune` the first time the proposer shows it to anyone editing a gate's brief, stance or criteria), JCL-B4, JCL-B9. `improvement-proposals.spec.md`: PRP-B16 (refusals; `evals/` is outside the base digest), PRP-B14, PRP-B5 (a grader proposal is scored on labels), PRP-B17, PRP-B18 to PRP-B20 (trial record, decision rule, judge-graded targets). The spec is within 199 bytes of its 30,720-byte budget: new behaviour goes to a spec of its own.
- Decision records `calibration-cases-split-tune-and-holdout` (its "Risk": reading outside the tools cannot be enforced beyond the tools; the engine does control the proposer's tools and workdir) and `paired-trial-on-a-fixed-case-set`.
- Later issues of #617 share these files and stay out: see Out of scope.

## Measured

Base: trunk `e6c459ba5`, engine 0.12.0 (unreleased). Paths under `plugins/tempergraph/engine/src/tempergraph/improve/`. The defect is on the base: no change since the issue was read touched these files in a way that closes it.

- `proposals.py` near line 773: the proposer's session runs in the package folder of a worktree of `HEAD` (`workdir=work_pkg`) with tools read, search, list, edit and write. That folder holds `evals/` with the calibration cases and their labels.
- `proposals.py` near lines 573 to 620 (`record`): the refusals are `engine_side`, `empty_patch`, `outside_package`, `literal`, `stale_base`, `invalid`, `growth`, `no_change`, `mixed_sides`, `weakening`, `candidate_unstated`. None names `evals/`. A patch that edits a label and a brief is classified by the brief and recorded `drafted`; a patch that edits only `evals/` is `no_change`. `package_digest` (near line 523) leaves `evals/` out, so the base does not go stale either.
- `calibration.py` near lines 255 and 269: `mark_tune` and `read_for_edit` are called by the authoring trial only (`author/trial.py` near line 122), never for the proposer: a case the proposer could read stays `holdout`.
- `trials.py` near lines 417 to 440 (`trial_grader`): arm B is scored from `cal.usable(arm_spec, gate)` of the patched copy, so the labels and the case list of arm B are the patch's.
- Reproduction (the issue's): a package with reviewed calibration cases; a stand-in proposer executor that opens a case file under `evals/` and edits a label in the same patch as a brief. The cases stay `holdout`, the proposal is `drafted`, the grader trial reads the edited label.
- Tests that claim the behaviour and miss it: `tests/test_calibration.py` (JCL-AC4 source test: no code sets a case back to `holdout`) and `tests/test_author_trial.py` (seeds become `tune` after an author's edit) cover the authoring path only. `tests/test_proposals.py` drives `propose` with stand-in sessions that write only `prompts/`, never `evals/`, and checks no case split. No test drives `trial_grader` at all (no test names `label_agreement`).

## Acceptance criteria

1. A proposal drafted by the proposer or the loop whose patch changes, adds or removes a path under the package's `evals/` is recorded `refused` with a code of its own and is never trialled; the same patch without the `evals/` part is drafted as on the base. A fixture drives `propose` with a stand-in session that edits a label of a reviewed case and a brief in one patch, and shows the refusal, the code, and that no case file changed. A patch from a person is recorded as on the base.
2. A proposer session cannot read a holdout case: in a fixture whose stand-in session lists and opens every file under the package folder it was given, either it finds no case file of the package's `evals/`, or every case it could open is `tune` when the session ends (JCL-B11). Cases it could not open stay `holdout`; a refused or failed session leaves no case marked that the session could not read. The fixture carries JCL-B11.
3. A grader trial scores both arms with the labels and the case list of the package before the patch. A fixture drives `improve trial` on a grader proposal, from a person, whose patch changes a brief and relabels one case, and shows that arm B is scored against the unpatched label and that a case the patch adds or removes does not enter or leave the pairs. It fails without the change and passes with it.
4. Everything else is as on the base: producer trials, the refusals of PRP-B16, the authoring trial's tune marking, the case-set digest and the base digest give the same records, proven by the existing tests unchanged. Existing tests that change are only those whose stand-in session reads or edits `evals/` or whose patch carries an `evals/` path; each is listed in the report with its reason, and a change to any other existing assertion is a finding.

The new behaviour is stated in a spec of its own (a prefix not in use) that depends on the two above; `improvement-proposals.spec.md` and `judge-calibration.spec.md` stay within 30,720 bytes (`wc -c`), and a pointer line, if one is added, fits the 199 bytes free. Each new test carries the id of the behaviour it proves. The generated files stay as the generators write them. Version numbers and change-note ids are assigned at merge; the change adds one note, with a human `line` of at most 25 words and a `group` already in use (`Improvement loop`), to `plugins/tempergraph/engine/src/tempergraph/data/changelog/0.12.0.json`. No criterion depends on a step running the verification verb, a generator script, a command outside `tempergraph.commands.json` or the full suite.

Verify: `cd plugins/tempergraph/engine && python -m pytest tests/test_proposals.py tests/test_calibration.py tests/test_author_trial.py tests/test_label_proposals.py tests/test_proposal_judge.py` with each test file the run creates, `cd plugins/tempergraph/engine && ruff check src tests` and `cd plugins/tempergraph/engine && mypy`.

## Proposed design (not binding)

- Withhold `evals/` from the proposer's folder for the session and leave it out of the patch it returns; or keep it and mark every case of the package's gates `tune` before the session (the first form spends no holdout).
- `record()` refuses a path under `evals/` for the proposer and the loop; `trial_grader` passes the unpatched package as the source of `usable()` for both arms.

## Out of scope

- #589 (a first-pass-yield trial waits for an accepted judge), #598, #599, #600 (trial rules), #596, #597, #607 (calibration figures), #618: they share `improve/trials.py` and `improve/calibration.py`. #612 to #616 (what a step of a run may change).
- Producer trials: they read the cases from the live package.
- Whether a person's patch may touch `evals/`.

Likely files: `improve/proposals.py` (`propose`, `record`), `improve/trials.py` (`trial_grader`), `improve/calibration.py`, `docs/specs/` (a new spec), tests, one change note.

Must not run beside a request that edits `improve/trials.py`, `improve/calibration.py` or `improve/proposals.py` (#589, #598 to #600, #596, #597, #607) or `judge-calibration.spec.md`.
