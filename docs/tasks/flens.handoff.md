# Hand-off: flens

## Problem

The artifact review of the self-improvement loop takes the end of a run's branch only from the commit a recorded pull request holds, so a run that delivered by pushing a branch, or by committing without pushing, is skipped as `no_commit`; the skip record also does not say whether the base or the end was unknown. Discovery states what the end of a run's branch is for every delivery, when a commit counts as unknown and the field of the skip record that says which.

## Gaps closed

- G1: `plugins/tempergraph/docs/specs/artifact-review-view.spec.md` (ALN-B27 reworded, ALN-B30 new: the end of a run's branch, ALN-AC17, ALN-AC20) and `plugins/tempergraph/docs/specs/artifact-lens.spec.md` (ALN-B1 reworded: the review runs when the base and the end of the branch are known). `plugins/tempergraph/docs/specs/finalizer-contract.spec.md` (FIN-B11, FIN-AC5) is not edited: FIN-B11 still records the end commit with a pull request, and ALN-B30 reads that commit first
- G2: `plugins/tempergraph/docs/specs/artifact-lens.spec.md` (ALN-B2 reworded, ALN-B32 new: `unknown` on a `no_commit` record, ALN-B20 and ALN-AC12 list it, ALN-AC1 reworded, ALN-AC22)
- G3: `plugins/tempergraph/docs/specs/artifact-review-view.spec.md` (ALN-B31 new: a commit is known only when it is named and the repository can read it, ALN-AC21); ALN-B2 points at it

## Uncertainties closed

- U1: Assumed: when a run recorded no end commit, the end of its branch is read from the repository when the review starts; the end commit a run records with its pull request (FIN-B11) is read first, so FIN-B11, FIN-AC5 and the read of pull requests (`improve/pr_later.py`, lines 104-111, which takes the pull request's own commit) are unchanged. No file says where the end comes from (`improve/pr_later.py`, lines 93-101, reads only `pull_request.commit`), and the task leaves the choice to discovery (triage A1). The reading changes the least of what exists: no recorded field and no writer, a thread whose earlier exits recorded nothing needs no upgrade (U6), and the review's diff already reads the same repository (`improve/artifact.py`, lines 312-317). If wrong: the owner wants the end recorded at every exit: FIN-B11 and FIN-AC5 gain a behaviour for it, the second clause of ALN-B30 becomes a read of that field, and `run/runner.py` (lines 513-530 and 636-644), `run/finalize.py` (lines 75-90) and `improve/lost.py` (lines 84-89) change besides `improve/pr_later.py` and `improve/artifact.py`
- U2: Answered: the run's own records name the branch and the base commit and no head: the `workspace` record of the run log holds `branch` and `base_commit` (EVT-B15; written by `run/runner.py`, lines 704-723; read the same way for the latest record by `improve/harvest.py`, lines 29-38); the finalizer's result holds outcome, reason, url and manual steps only (`run/finalize.py`, lines 67-72); the head of a branch is read from the repository's refs with no network (`git.py`, lines 130-142; CHK-B22). So the end of the run's branch needs no delivery setting and no finalizer outcome, whether the run pushed, opened a pull request or only committed. A run in place records no branch and no base commit (`workspace.py`, lines 326-330)
- U3: Answered: a gone workspace leaves the end readable, because the engine never deletes a run's branch (WTR-B23 and WTR-B11, `worktree-mode.spec.md` lines 147 and 153; `workspace.py`, lines 632-657); a gone branch gives no commit (`git.py`, lines 130-142 return empty), and a commit the repository cannot read, an id that is not a full commit id and a failing `git` give no diff (`git.py`, lines 299-310 return `None`). Today the last three are `no_commit` with no word on which commit (`improve/artifact.py`, lines 312-317), and the branch is not read at all. Triage A3 holds for a gone workspace. ALN-B31 states the rule and ALN-AC21 holds a fixture for each case; no test covers them today
- U4: Assumed: the reason stays `no_commit` (criterion 2 says `no_commit` is recorded only for an unknown base or end) and the record gains a second field `unknown`, the list of `base` and `end` that are unknown, in that order, with both when both are unknown. No file names a field for it (`improve/artifact.py`, lines 304-306, writes `ts`, `kind` and `reason` only). If wrong: another field name or a new reason word; ALN-B2, ALN-B32, ALN-B20, ALN-AC1, ALN-AC12 and ALN-AC22 are reworded, while the readers of `reason` (`cli/improve_review.py`, lines 55-56; `tests/test_artifact_loop_child.py` line 372) stay as they are
- U5: Assumed: `no_change` stays as ALN-B2 defines it, for a base and an end that are both known and the same commit, which is also what a branch with no commit beyond its base gives; `no_commit` is for a base or an end that is not named or cannot be read (triage A2). The code already does so: an end equal to the base gives an empty diff, which is `no_change` (`improve/artifact.py`, lines 316-319; `tests/test_artifact_loop_child.py`, lines 373-380). If wrong: criterion 2's "no commit beyond the base" is a `no_commit` case: the third scenario of ALN-B2 and ALN-AC1 move that case to `no_commit` with `unknown` `["end"]`, and the test at lines 373-380 changes (see Open questions)

## Changed documents

- `plugins/tempergraph/docs/specs/artifact-review-view.spec.md`: ALN-B27 reworded to name the end of the run's branch (ALN-B30); ALN-B30 and ALN-B31 new; ALN-AC17 reworded; ALN-AC20 and ALN-AC21 new; two `Depends on` rows added (CHK-B22, WTR-B24 and WTR-B11)
- `plugins/tempergraph/docs/specs/artifact-lens.spec.md`: ALN-B1, ALN-B2 and ALN-B20 reworded; ALN-B32 new; ALN-AC1 and ALN-AC12 reworded; ALN-AC22 new; the `Depends on` row of the finalizer contract removed because no behaviour of this spec links FIN-B11 any more, and the row of the view spec names ALN-B31
- `docs/tasks/flens.handoff.md`: this note

## Decisions

- Owner decisions of the triage note: none listed
- The end of a run's branch is the end commit the run recorded, and the commit its branch names when the review starts for a run that recorded none (U1); no decision record is written, because no gap row asks for one and the reasons are in U1
- `no_commit` stays one reason and the record names the unknown commits in `unknown` (U4)
- A branch that holds no commit beyond its base is `no_change` (U5)
- FIN-B11 and FIN-AC5 are not edited; the read of a pull request's later reviews is not touched (criterion 3)

## Inferred behaviours

- ALN-B30, first clause (the end commit the run recorded is read first): read in `improve/pr_later.py` (lines 93-101) and tested in `tests/test_artifact_lens.py` (lines 157-169); the task states only the case with no pull request recorded
- ALN-B31 (each commit is judged on its own and a commit the repository cannot read is unknown; a run in place has neither a base commit nor a branch; a removed worktree leaves the end known): the task names "an unreadable repository"; `git.py` (lines 299-310) is read for the failed read, `workspace.py` (lines 326-330) for the run in place, and WTR-B11 and WTR-B23 of `worktree-mode.spec.md` for the kept branch
- ALN-B20 (the listing shows the unknown commits of a `no_commit` record): not asked; `cli/improve_review.py` (lines 52-56) prints the reason only, and ALN-B20 says the verb lists the skipped record
- ALN-B2, third scenario (a branch with no commit beyond its base gives `no_change`): `improve/artifact.py` (lines 316-319) and `tests/test_artifact_loop_child.py` (lines 373-380) for the same commit; the phrase "no commit beyond its base" is discovery's reading of criterion 2 (see Open questions)

## Open questions

- Q1 (criterion 2): does a run whose branch exists and holds no commit beyond its base get `no_commit`, as the words "no commit beyond the base" can be read, or `no_change`? Options: a) `no_change`: the end is known and equals the base, and `no_commit` is only for a base or end that is not named or cannot be read; b) `no_commit` with `unknown` `["end"]` for that run, and `no_change` only for a run whose commits leave no file different. Until answered: a

## Left to the plan

- U6: a thread whose runs delivered before has `run_segment` rows with no recorded end commit; ALN-B30 reads the recorded commit and otherwise the branch, so such a thread is reviewed by the same rule and needs no upgrade; the plan pins it with a fixture ledger row that holds no `pull_request`
- U7: the suite has what a real run with delivery by push needs: a local bare remote and a finalizer that runs `git push` (`tests/test_finalizer_outcomes.py`, lines 32-55 and 98-109), a real run whose step commits (`tests/test_pr_run_files.py`, lines 32-57) and `go` (`tests/test_run.py`, lines 47-49); a push-only finalizer returns no url, a commit-only one pushes nothing, and the loop runs in the test's process (`TEMPERGRAPH_LOOP=inline`); no new helper seems needed, the plan checks
- Which `workspace` record names the branch when a run log holds several (a rerun's branch ends in `-r<n>`, WTR-B20): `improve/harvest.py` (line 37) takes the latest record, `improve/pr_later.py` (lines 88-89) takes the first record for the base commit
- Which commit is unknown when `git` cannot take the diff: `diff_added` returns `None` for an id that is not a full commit id and for a failing `git` without saying which (`git.py`, lines 299-310), so a read of each commit is needed; and what the review records when both commits read and the diff still fails
- `improve review show` prints the reason only (`cli/improve_review.py`, lines 55-56): it must print `unknown` of a `no_commit` record (ALN-B20)
- The `no_ticket` and `watch_only` skip records (`improve/child.py`, lines 186 and 494) keep their shape and carry no `unknown`
- Tests that rest on the old rule: `World(commit=False)` means "no end" in `tests/test_artifact_loop_child.py` (lines 63-108, 368-372) and the `end_commit` assertions of `tests/test_artifact_lens.py` (lines 157-169 and 565); a fixture without a pull request now needs a branch in its fixture repository and a `branch` in the run log's `workspace` record
- `diff_added` drops paths under `.tempergraph/` (`git.py`, lines 299-303), so a run whose only differing files are there gets `no_change`; no spec says so and no criterion asks
- Repeat and two at once: two loop children of one thread each read the branch when their review starts, and a commit made on the branch between the exit and that moment is in the diff when no end commit was recorded; the plan notes it and does not widen the spec
- A run that exits through a person's stop or as lost has no recorded pull request, so its end is read from its branch (`run/runner.py`, lines 636-644; `improve/lost.py`, lines 84-89)
- The guide `plugins/tempergraph/docs/guides/improving-workflows.guide.md` (line 94) says why a review was skipped and stays true; the version files and one change note are generated or assigned at merge

## Reach

- `plugins/tempergraph/engine/src/tempergraph/improve/harvest.py` (lines 29-38): reads the latest `workspace` record's `branch` and `base_commit` of the run log, the same read the loop child needs for the branch
- `plugins/tempergraph/engine/src/tempergraph/git.py` (lines 130-142, 145-169, 299-310): `branch_commit`, `own_base` and `diff_added`, which the end and the diff use; `own_base` is called with the end as head and falls back to the base on any git failure
- `plugins/tempergraph/engine/src/tempergraph/workspace.py` (lines 326-330, 632-657): a run in place records no branch and no base commit; cleanup removes a worktree and keeps every branch
- `plugins/tempergraph/engine/src/tempergraph/run/runner.py` (lines 513-530, 704-723): writes the `run_segment` row, which holds `pull_request` only with a url, and the `workspace` records
- `plugins/tempergraph/engine/src/tempergraph/improve/child.py` (lines 184-202, 493-494): builds the artifact block of the ticket and writes the other skip records
- `plugins/tempergraph/engine/src/tempergraph/improve/lost.py` (lines 84-89): another writer of `run_segment` rows, with no `pull_request`, whose exit also reaches the loop
- `plugins/tempergraph/engine/src/tempergraph/improve/pr_later.py` (lines 104-111): `_wrote` reads the pull request's own commit and not `end_commit`, so the read of a pull request is untouched
- `plugins/tempergraph/engine/src/tempergraph/cli/improve_review.py` (lines 52-56): the listing of the skipped record

## Reading list

- `plugins/tempergraph/docs/specs/artifact-review-view.spec.md` (ALN-B27, ALN-B30, ALN-B31, ALN-AC17, ALN-AC20, ALN-AC21): the end of a run's branch and when a commit is unknown, which the plan implements
- `plugins/tempergraph/docs/specs/artifact-lens.spec.md` (ALN-B1, ALN-B2, ALN-B20, ALN-B32, ALN-AC1, ALN-AC12, ALN-AC22): when the review runs, the skip reasons and the `unknown` field
- `plugins/tempergraph/docs/specs/finalizer-contract.spec.md` (FIN-B11, FIN-AC5): the end commit recorded with a pull request, read first and not changed
- `plugins/tempergraph/docs/specs/check-contract-and-command-runs.spec.md` (CHK-B22): how a branch's head is read from the repository's refs
- `plugins/tempergraph/docs/specs/worktree-mode.spec.md` (WTR-B11, WTR-B20, WTR-B23, WTR-B24): the run's branch and workspace record, and the kept branch after cleanup
- `plugins/tempergraph/docs/specs/run-events.spec.md` (EVT-B15): the `workspace` record's `branch` and `base_commit`, which the loop child reads from the run log
- `plugins/tempergraph/docs/specs/pull-request-read.spec.md` (lines 44 and 52): the readers of the recorded end commit that stay as they are
- `plugins/tempergraph/engine/src/tempergraph/improve/pr_later.py` (lines 78-101): `start_commit` and `end_commit`, where the branch read is added
- `plugins/tempergraph/engine/src/tempergraph/improve/artifact.py` (lines 294-319): the skip record and the base and end decision
- `plugins/tempergraph/engine/src/tempergraph/improve/harvest.py` (lines 29-38): the precedent for reading the branch from the run log
- `plugins/tempergraph/engine/src/tempergraph/git.py` (lines 130-142, 145-178, 299-310): the helpers for the branch's head, the own base and the diff
- `plugins/tempergraph/engine/src/tempergraph/workspace.py` (lines 326-330, 632-657): what a run in place records and what cleanup keeps
- `plugins/tempergraph/engine/src/tempergraph/run/finalize.py` (lines 67-90): what the finalizer returns and when the end commit is recorded
- `plugins/tempergraph/engine/src/tempergraph/run/runner.py` (lines 513-530, 704-723): the ledger row and the workspace records a real run writes
- `plugins/tempergraph/engine/src/tempergraph/cli/improve_review.py` (lines 52-56): where the skipped record is printed
- `plugins/tempergraph/engine/src/tempergraph/improve/child.py` (lines 184-202, 493-494): the artifact block and the other skip records
- `plugins/tempergraph/engine/tests/test_artifact_loop_child.py` (lines 63-108, 359-380): the loop child world and the skip-reason test to update
- `plugins/tempergraph/engine/tests/test_artifact_lens.py` (lines 132-188): the `start_commit` and `end_commit` tests and a real run that records a pull request
- `plugins/tempergraph/engine/tests/test_finalizer_outcomes.py` (lines 32-55, 98-109): a real run that pushes to a local bare remote
- `plugins/tempergraph/engine/tests/test_pr_run_files.py` (lines 32-57): a real run whose step commits
- `plugins/tempergraph/engine/tests/test_pr_later.py` (lines 31-32, 55-83): the pull request finalizer and a state root over a real repository
