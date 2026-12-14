A grader trial scores a case set that the package fixed before the patch, says which of those cases the patch left unscorable, records a digest of the unpatched cases it used, and the withheld `evals/` of a proposer session comes back whole (issue: #590; follow-up of n3; hand-over #617)

Ready (2026-12-13), standard. ENGINE (generic), `plugins/tempergraph`: every criterion is stated for any workflow and proven with an engine fixture that names no workflow; the engine names no workflow, no suite and no command of a repository.

If a criterion conflicts with an accepted decision record or spec, stop and ask the owner. Name the record or spec behaviour that owns the constraint, and say whether its stated reason applies.

Start note (2026-12-14, operator): where this request says a new test must be shown to fail on the base commit, that proof is made at the landing review, outside the run (a step of this workflow can run only read-only git and the declared test commands, so it cannot run a test file against a checkout of the base). Inside the run it is enough that the report says, by reading the base code, why each new test would fail there. The missing base run is not a blocker for any gate.

Known to bear on it, read before the plan:

- `proposal-case-isolation.spec.md`: PCI-B2, PCI-B4 (landed in n3, 5,681 bytes; new behaviour goes here). `improvement-proposals.spec.md`: PRP-B5, PRP-B17 to PRP-B20 (30,521 bytes, 199 free: a pointer line at most). `judge-calibration.spec.md`: JCL-B9, JCL-B12 (a label whose criterion text changed is `stale`, a label naming an undeclared criterion makes the case `invalid`; neither is scored), JCL-B14.
- Decision record `paired-trial-on-a-fixed-case-set`. PRP-B19 (the decision counts out-of-sample non-tied pairs; `too_few_pairs` under 8) is an accepted rule: this request does not change it.

## Measured

Base: trunk `138131603`, engine 0.12.0 (unreleased). Paths under `plugins/tempergraph/engine/src/tempergraph/improve/`. Landing review of n3, findings 4 to 7, re-read on this commit.

- `trials.py` near lines 417 to 446 (`trial_grader`): arm B's `evals/` is the live one (PCI-B4), but each arm's cases come from `cal.usable(arm_spec, gate)` of its own gates, and `pairs` are the cases in both arms (`set(a) & set(b)`). `calibration.py` near lines 225 to 244 (`usable`): a patch that rewords a criterion makes its labels `labels_stale`, and one that renames a criterion id makes the case `invalid`; the case is skipped for arm B only, so it leaves the pairs unseen. No count and no case id of such cases reaches the trial record or the output of `improve trial`.
- `trials.py` near line 400 to 460: the grader trial record carries no `case_set_digest` (the producer trial writes one near line 360; PRP-B18 names it for a trial), so the cases a grader trial used cannot be told from the live ones later.
- `proposals.py` near lines 807 to 821 (`propose`): `evals/` is moved beside the worktree and put back by `rglob` and `copy2` of files only. A symlink to a folder (not a file, not followed) and an empty folder are not restored, and a symlinked file is copied as a file: the diff shows a type change or a removal and the proposal is refused `evals_touched` for a change the session did not make.
- Tests: `tests/test_proposal_case_isolation.py` `test_pci_ac4_*` drives `trial_grader` with `cal.score` stubbed and a relabelled, an added and a removed case; by reading it fails on the base (a relabelled case scores against the patched label). Its `test_pci_ac3_*` (no case marked `tune`) passes on the base too (nothing is marked there); it proves no behaviour of its own. Neither test has a stale or invalid case or a restore of a link.

## Acceptance criteria

1. The pairs of a grader trial are the cases arm A scores on the package before the patch, the same for both arms. A case the patch makes unscorable for arm B (`labels_stale`, `invalid`) is not dropped silently: the trial record, the output of `improve trial` and its `--json` give the count and the case ids with the JCL-B12 reason, and the spec says the PRP-B19 count is made on the pairs that exist. A fixture drives `improve trial` on a person's grader patch that (a) rewords a criterion whose label a reviewed case holds, (b) renames a criterion id, (c) both, and shows the listed cases, the count, and the same pair set as for a patch that changes neither. MUST-FAIL: on the base these cases are absent from the record, so the test fails there; the report says how that was shown (the run may run one test file on the base commit). OWNER QUESTION, not settled here and not by the run: whether PRP-B19 should count a listed case as a loss, or bar `shown_better`. If the run finds that stating the treatment needs that, it states "listed, not counted" and says so in its report.
2. A grader trial record holds `case_set_digest` of the cases it used: those of the package before the patch, with the labels and the fixture they held then. It is equal for two trials of one package state whatever their patches, differs after a case of the package is relabelled, and is the digest `judge-calibration` computes for those cases. A fixture runs `improve trial` for two grader patches, one of which changes `evals/`, and a third after a relabel. MUST-FAIL: the key is absent on the base; same report demand. Producer trials, `noise_floor` and the digest `improve aa` writes are as on the base.
3. After a proposer session ends, in failure too, `evals/` in the worktree is as it was before the session: every file with its bytes and mode, a symlink to a file or to a folder as a symlink, an empty folder, and nothing the session wrote is overwritten (PCI-B2). A fixture drives `improve propose` with a stand-in session over a package whose `evals/` holds a symlinked file, a symlink to a folder and an empty folder, and shows a `drafted` proposal when the session edits only a brief, no path under `evals/` in its patch, and the judge's worktree holding the same entries. MUST-FAIL: on the base that proposal is `refused` with `evals_touched`; same report demand.
4. Everything else is as on the base: the refusals of PRP-B16 and PCI-B1 to PCI-B3, producer trials, `improve aa`, the record of a trial whose cases all stay scorable, proven by the existing tests unchanged, the n3 test file included. Existing tests that change are, by rule, only those that pin the absence of a field in a grader trial's record; each is listed in the report with its reason, and a change to any other existing assertion is a finding.

The new behaviour is stated in `proposal-case-isolation.spec.md` (new behaviours and acceptance lines), which stays within 30,720 bytes (`wc -c`); `improvement-proposals.spec.md` has 199 bytes free. Each new test carries the id of the behaviour it proves. The generated files stay as the generators write them. Version numbers and change-note ids are assigned at merge; the change adds one note, with a human `line` of at most 25 words and the `group` `Improvement loop`, to `plugins/tempergraph/engine/src/tempergraph/data/changelog/0.12.0.json`. No criterion depends on a step running the verification verb, a generator script, a command outside `tempergraph.commands.json` or the full suite.

Verify: `cd plugins/tempergraph/engine && python -m pytest tests/test_proposal_case_isolation.py tests/test_proposals.py tests/test_calibration.py tests/test_author_trial.py tests/test_label_proposals.py tests/test_proposal_judge.py` with each test file the run creates, `cd plugins/tempergraph/engine && ruff check src tests` and `cd plugins/tempergraph/engine && mypy`.

## Proposed design (not binding)

- Take the set from `cal.usable` of the unpatched package; for arm B, list the cases of that set it cannot score, with `skipped` reasons.
- Put the withheld folder back by moving it, not by copying files.

## Out of scope

- #589, #598 to #600, #596, #597, #607, #618 (trial rules, calibration figures); #612 to #616; reads outside the tools; whether a person's patch may touch `evals/`.
- The cause-analysis session and `improve propose --patch` by an agent: request `n3b`.

Likely files: `improve/trials.py` (`trial_grader`), `improve/proposals.py` (`propose`), `improve/calibration.py` (read only, unless the run needs a listing helper), `docs/specs/proposal-case-isolation.spec.md`, tests, one change note.

Must not run beside a request that edits `improve/trials.py`, `improve/calibration.py`, `improve/proposals.py`, `improve/analysis.py` or `cli/improve.py`, and not beside `n3b`; run it after `n3b`.
