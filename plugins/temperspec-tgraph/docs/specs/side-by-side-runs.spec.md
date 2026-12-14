# Runs side by side

## Purpose

Two runs of the workflow can work on one repository at once, each on its own branch, and both can edit the same spec. A run that edits a spec after the base branch has changed it would, once merged, overwrite or duplicate what the other run wrote. The outcome check guards against this: for each spec the run edited it compares the spec at the run's base commit with the spec at the head of the base branch now. A spec the base branch has changed is a fact no step of the run can change, so the gate pauses the run for a person, who brings the head of the base branch into the run's branch. The owner who merges the pull requests and every run that starts from the same base branch depend on it. The check reads the head of the base branch from the context the engine gives every check (CHK-B22). Once the run has brought that head in, the gates measure what the run itself changed from the run's own base ([WSP-B23](../../../tempergraph/docs/specs/workspace-and-concurrency.spec.md)), so that nothing only the base branch changed counts as the run's work. Part of the [overview](overview.spec.md), where the criteria are `ts-spec-fresh`, `ts-traced` and `ts-collateral`.

## Depends on

- `outcome-gate.spec.md`: a fact no step can change pauses the gate (OGT-B13)
- `../../../tempergraph/docs/specs/gate-and-human.spec.md`: the decision `retry` (HUM-B12)
- `../../../tempergraph/docs/specs/workspace-and-concurrency.spec.md`: the run's own base (WSP-B23)
- `traceability-matrix.spec.md`: which test names a criterion at the head of the run's branch (TRM-B6)

## Does not own

- What the gate does with a failure no step can change, and that the outcome judge starts no session for it: `outcome-gate.spec.md`
- When the code check accepts the mark of a row whose file changed: `kept-marks.spec.md`
- What the reader of the review is handed: `independent-review.spec.md`
- The line of the pull request's description that lists the existing gaps: `pull-request-description.spec.md`

## Behaviours

### SBS-B1 A spec the base branch has changed fails the check

WHEN the base branch's head holds commits that the run's base commit lacks and a spec the run edited reads differently at that head than at the run's base commit (its text differs, or it exists at one and not at the other) THE outcome check SHALL fail `ts-spec-fresh`, naming that spec.

- GIVEN a spec the run edited and a commit on the base branch, made after the run started, that changed the same spec WHEN the outcome check runs THEN it fails `ts-spec-fresh` and its finding names that spec's path
- GIVEN two specs edited by the run and a base branch that has changed only one of them since the run started WHEN the outcome check runs THEN only that spec is named
- GIVEN a spec the run created at a path where the base branch has since added a spec WHEN the outcome check runs THEN it fails naming that path
- GIVEN a spec the run edited that the base branch has since deleted WHEN the outcome check runs THEN it fails naming that path

### SBS-B2 A spec the base branch has not changed passes

WHEN a spec the run edited reads the same at the base branch's head as at the run's base commit, or the base branch's head holds no commit that the run's base commit lacks, or the run's branch already holds every commit of the base branch's head that changed the spec (the run merged the base branch and settled the spec itself), THE outcome check SHALL pass `ts-spec-fresh` for that spec.

- GIVEN a spec the run edited and a base branch that has not moved since the run started WHEN the outcome check runs THEN `ts-spec-fresh` passes
- GIVEN a base branch that has gained commits changing other files only WHEN the outcome check runs THEN `ts-spec-fresh` passes for the spec
- GIVEN a base branch whose head is behind the run's base commit and holds an older text of the spec WHEN the outcome check runs THEN `ts-spec-fresh` passes for the spec
- GIVEN a base branch that changed the spec and later restored its text WHEN the outcome check runs THEN `ts-spec-fresh` passes for the spec
- GIVEN a base branch that changed the spec and a run that then merged it, after which the base branch gained commits that changed other files only, WHEN the outcome check runs THEN `ts-spec-fresh` passes for the spec

### SBS-B3 Nothing to compare is not applicable

WHEN the run has no base branch to compare with, or has edited no spec, THE outcome check SHALL report `ts-spec-fresh` as not applicable and say which of the two it is.

- GIVEN a run in place, which has no base branch WHEN the outcome check runs THEN `ts-spec-fresh` is reported not applicable, saying the run has no base branch, and fails nothing
- GIVEN a run that edited no spec WHEN the outcome check runs THEN `ts-spec-fresh` is reported not applicable, saying the run edited no spec

### SBS-B4 A failure of `ts-spec-fresh` names its cause and what clears it

WHEN the outcome check fails `ts-spec-fresh` THE outcome check SHALL name in its evidence each spec it fails for, the run's base commit and the base branch's head it compared, and state in the finding's fix the one action that clears the failure: to bring that head into the run's branch and answer `retry` ([HUM-B12](../../../tempergraph/docs/specs/gate-and-human.spec.md)).

- GIVEN a spec the run edited and a commit on the base branch, made after the run started, that changed the same spec WHEN the outcome check runs THEN the run pauses at the outcome gate ([OGT-B13](outcome-gate.spec.md)), the evidence names the spec, the run's base commit and the head of the base branch, and the fix says to bring that head into the run's branch and answer `retry`
- GIVEN two edited specs that the base branch has changed since the run started WHEN the outcome check runs THEN the evidence names both
- GIVEN a run paused for a changed spec WHEN an operator brings the head of the base branch into the run's branch and answers `retry` THEN `ts-spec-fresh` passes (SBS-B2)

### SBS-B5 What the run itself changed is measured from its own base

WHEN the code gate or the outcome check counts what the run changed (the files and lines of the quick lane, the file of a row marked completed, the specs the run edited and what it changed in them) THE workflow SHALL measure it from the run's own base ([WSP-B23](../../../tempergraph/docs/specs/workspace-and-concurrency.spec.md)), so that a file or a line that only the base branch changed is not counted once the run has merged the base branch.

- GIVEN a quick-lane run that changed a code file and a base branch that changed a spec, a decision record and other code files and was merged into the run's branch WHEN the code gate runs THEN `ts-code-lane` names none of the files that only the base branch changed and counts the changed lines of the run's own file only
- GIVEN a row marked completed whose file only the base branch changed, and the base branch's head merged into the run's branch WHEN the code check runs THEN it fails the row as not changed in the run
- GIVEN a spec that only the base branch edited, and the base branch's head merged into the run's branch WHEN the outcome check runs THEN `ts-spec-form`, `ts-spec-cap`, `ts-spec-links` and `ts-collateral` name it in no finding

### SBS-B6 `ts-traced` compares an edited spec with its version at the run's own base

WHEN `ts-traced` compares an edited spec with an earlier version to find the criteria the run added or reworded and the old ones that prove a behaviour the run changed THE outcome check SHALL take that version from the run's own base, so that a criterion or behaviour that only the base branch added, reworded or changed is not one the run changed.

- GIVEN a spec that the run and the base branch both edited, the base branch having reworded a criterion that no test names, and a merge of the base branch's head into the run's branch WHEN the outcome check runs THEN no finding of `ts-traced` names that criterion
- GIVEN a behaviour that only the base branch changed, whose old criterion no test names, and the base branch's head merged into the run's branch WHEN the outcome check runs THEN `ts-traced` does not ask for a test of that criterion
- GIVEN the base branch's head merged into the run's branch and a criterion that the run itself added, which no test names WHEN the outcome check runs THEN `ts-traced` fails naming that criterion and no other

### SBS-B7 An existing gap is a warning

WHEN `ts-traced` asks for a test of a criterion on a line the run neither added nor reworded, and no test that is not skipped names that criterion at the run's own base (read from the test files of that commit) or at the head of the run's branch (read as [TRM-B6](traceability-matrix.spec.md) says), THE outcome check SHALL report the criterion as an existing gap, one warning that names its id, its spec and the words `existing gap`, and not as a failure of `ts-traced`.

- GIVEN a criterion on a line the run left alone, which proves a behaviour the run changed and which no test that is not skipped names at the run's own base or at the head WHEN the outcome check runs THEN it reports one warning with the criterion's id, its spec and `existing gap`, `ts-traced` is not failed for it, no step is sent for it and no pause is made for it
- GIVEN a criterion on a line the run left alone that a test that is not skipped names at the run's own base and none names at the head WHEN the outcome check runs THEN `ts-traced` fails naming it
- GIVEN a criterion that the run added or reworded and no test names WHEN the outcome check runs THEN `ts-traced` fails naming it and reports no existing gap for it

## Acceptance criteria

- SBS-AC1 (SBS-B1): In a scratch git repository where the run's base commit is a commit of `main`, the run edits `docs/specs/a.spec.md`, and `main` then gains a commit that changes that spec, the outcome check fails `ts-spec-fresh` and its finding names `docs/specs/a.spec.md`
- SBS-AC2 (SBS-B1): With two specs edited and only one changed on `main`, only that spec is named; a spec the run created at a path where `main` has since added one, and a spec `main` has since deleted, are each named
- SBS-AC3 (SBS-B2): `ts-spec-fresh` passes for an edited spec when `main` has not moved, when `main` has gained commits that changed other files only, when the head of `main` is behind the run's base commit, and when `main` changed the spec and restored it
- SBS-AC4 (SBS-B3): A run with no base branch and a run that edited no spec are each reported not applicable with their reason, and neither fails the outcome check
- SBS-AC5 (SBS-B2): When `main` changed an edited spec and the run's branch then merged `main`, `ts-spec-fresh` passes for that spec, also after `main` gains a later commit that changes other files only; a later commit of `main` that changes the spec again fails it
- SBS-AC6 (SBS-B4): In a scratch git repository where the base branch gains a commit that changed a spec the run edited, the outcome check's evidence names that spec's path, the run's base commit and the head of the base branch, and the failing finding's fix says to bring that head into the run's branch and answer `retry`; after the head is merged into the run's branch the check passes `ts-spec-fresh`
- SBS-AC7 (SBS-B5): In a scratch git repository where a quick-lane run changed a code file, and the base branch then changed a spec, a decision record and other code files that the run did not touch and was merged into the run's branch, `ts-code-lane` names none of the files the base branch changed and counts as changed lines those of the run's own file
- SBS-AC8 (SBS-B5): In the repository of SBS-AC7, a row marked completed whose file only the base branch changed fails `ts-code-changed` at the code gate and `ts-phs-changed` at a phase gate, each naming the row, and a row whose file the run changed passes both
- SBS-AC9 (SBS-B5): In the repository of SBS-AC7, the outcome check's evidence does not list the spec that only the base branch edited among the edited specs, and `ts-spec-form`, `ts-spec-cap`, `ts-spec-links` and `ts-collateral` name it in no finding
- SBS-AC10 (SBS-B5): For a spec that the run and the base branch both edited, after the base branch's head was merged into the run's branch, `ts-collateral` names it when the lines the run changed in it touch no behaviour and no criterion while the base branch's lines did, and does not name it when the run's lines touch a behaviour or a criterion
- SBS-AC11 (SBS-B6): In a scratch git repository where the base branch edited criteria of a spec that the run also edited, and its head was merged into the run's branch, `ts-traced` makes no finding that names one of those criteria, asks for no old criterion whose behaviour only the base branch changed, and fails naming a criterion that the run added and no test names
- SBS-AC12 (SBS-B7): For a criterion on a line the run left alone that proves a behaviour the run changed, `ts-traced` gives one warning naming its id, its spec and `existing gap`, and no failure, when no test that is not skipped names it at the run's own base or at the head, and fails naming it when a test that is not skipped named it at the run's own base and none names it at the head; a criterion the run added or reworded that no test names fails it and is no existing gap
- SBS-AC13 (SBS-B2, SBS-B5, SBS-B6): In a stand-in run through the real route where the base branch edits a criterion of a spec that the run edits, and its head is merged into the run's branch before the outcome gate, the run reaches its final exit with no pause and no trip back
